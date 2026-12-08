import asyncio
import json
import os
import random
import uuid
from collections import defaultdict
from pathlib import Path

import httpx

from provider_bench import METHODOLOGY_VERSION, __version__
from provider_bench.adapters import get_adapter
from provider_bench.adapters.base import (
    Content,
    Done,
    Error,
    Finish,
    ProtocolError,
    SSEParser,
    Usage,
)
from provider_bench.catalog import Catalog, resource
from provider_bench.clock import Clock, iso

STRATA = ("prose-1000", "code-1000", "prose-8000", "code-8000")
ERRORS = (
    "timeout",
    "rate_limited",
    "server_error",
    "client_error",
    "network",
    "empty_output",
    "protocol",
)
HEADER_ALLOWLIST = {
    "content-type",
    "retry-after",
    "x-ratelimit-limit-requests",
    "x-ratelimit-remaining-requests",
}
TOTAL_TIMEOUT = 180.0
STALL_TIMEOUT = 60.0
GATEWAY_CONCURRENCY = 3


def classify_status(status: int) -> str | None:
    if status == 429:
        return "rate_limited"
    if status >= 500:
        return "server_error"
    if not 200 <= status < 300:
        return "client_error"
    return None


def cost_usd(usage: dict, price: dict) -> float | None:
    prompt, completion, cached = (usage.get(k) for k in ("prompt", "completion", "cached"))
    if prompt is None or completion is None:
        return None
    cached = min(cached or 0, prompt)
    cache_price = price.get("cached_input_usd_per_mtok", price["input_usd_per_mtok"])
    return (
        (prompt - cached) * price["input_usd_per_mtok"]
        + cached * cache_price
        + completion * price["output_usd_per_mtok"]
    ) / 1_000_000


def sample_metrics(record: dict) -> dict:
    t = record["timestamps"]
    first, last, start = (t.get(k) for k in ("first_delta_ns", "last_delta_ns", "sent_ns"))
    result = {"ttft_ms": None, "output_tokens_per_second": None, "end_to_end_500_ms": None}
    if record["error_class"] is not None or first is None:
        return result
    result["ttft_ms"] = (first - start) / 1_000_000
    completion = record["usage"]["completion"]
    first_tokens = record.get("first_chunk_tokens") or 1
    if (
        completion is not None
        and completion > first_tokens
        and record.get("content_delta_count", 0) >= 2
        and last is not None
        and last > first
    ):
        speed = (completion - first_tokens) / ((last - first) / 1_000_000_000)
        result["output_tokens_per_second"] = speed
        result["end_to_end_500_ms"] = result["ttft_ms"] + 500 / speed * 1000
    return result


async def measure(
    client: httpx.AsyncClient,
    provider: dict,
    route: dict,
    stratum: str,
    *,
    clock: Clock,
    run_id: str,
    region: str,
    seed: int,
    nonce: str,
    api_key: str,
    demo: bool = False,
) -> dict:
    adapter = get_adapter(provider["protocol"])
    prompt = (resource("prompts") / "1.0.0" / f"{stratum}.txt").read_text()
    request = adapter.build_request(provider, route, prompt, nonce, api_key)
    request.headers = httpx.Headers({**client.headers, **request.headers})
    start = clock.monotonic_ns()
    record = {
        "run_id": run_id,
        "methodology_version": METHODOLOGY_VERSION,
        "harness_version": __version__,
        "region": region,
        "route_id": route["id"],
        "started_at": iso(clock.now()),
        "completed_at": None,
        "timestamps": {
            "sent_ns": start,
            "headers_ns": None,
            "first_byte_ns": None,
            "last_byte_ns": None,
            "first_delta_ns": None,
            "last_delta_ns": None,
            "completed_ns": None,
        },
        "http_status": None,
        "error_class": None,
        "usage": dict.fromkeys(("prompt", "cached", "completion", "reasoning")),
        "finish_reason": None,
        "stratum": stratum,
        "cost_usd": None,
        "cost_estimated": True,
        "price": route["price"],
        "response_headers": {},
        "first_chunk_tokens": None,
        "content_delta_count": 0,
        "seed": seed,
        "demo": demo,
    }
    stamps = record["timestamps"]
    response = None
    parser = SSEParser()
    done = False

    def consume(event: str, timestamp: int):
        nonlocal done
        if done:
            raise ProtocolError
        for item in adapter.parse_event(event):
            match item:
                case Done():
                    done = True
                case Error(status):
                    record["error_class"] = (
                        classify_status(status) if status is not None else "protocol"
                    )
                    raise ProtocolError
                case Usage(counts):
                    record["usage"].update({k: v for k, v in counts.items() if v is not None})
                case Content(tokens):
                    if stamps["first_delta_ns"] is None:
                        stamps["first_delta_ns"] = timestamp
                        record["first_chunk_tokens"] = tokens
                    stamps["last_delta_ns"] = timestamp
                    record["content_delta_count"] += 1
                case Finish(reason):
                    if reason not in {"stop", "length", "tool_calls", "function_call"}:
                        raise ProtocolError
                    record["finish_reason"] = reason
                case _:
                    raise ProtocolError

    try:
        response = await clock.wait_for(client.send(request, stream=True), STALL_TIMEOUT)
        stamps["headers_ns"] = clock.monotonic_ns()
        record["http_status"] = response.status_code
        record["response_headers"] = {
            key: value for key, value in response.headers.items() if key in HEADER_ALLOWLIST
        }
        record["error_class"] = classify_status(response.status_code)
        if record["error_class"] is None:
            if "text/event-stream" not in response.headers.get("content-type", ""):
                raise ProtocolError
            iterator = response.aiter_bytes().__aiter__()
            while not done:
                now = clock.monotonic_ns()
                remaining = TOTAL_TIMEOUT - (now - start) / 1_000_000_000
                stall = STALL_TIMEOUT
                if stamps["first_byte_ns"] is None:
                    stall -= (now - start) / 1_000_000_000
                if min(remaining, stall) <= 0:
                    raise TimeoutError
                try:
                    chunk = await clock.wait_for(anext(iterator), min(remaining, stall))
                except StopAsyncIteration:
                    for event in parser.feed(b"", final=True):
                        consume(event, clock.monotonic_ns())
                    break
                if not chunk:
                    continue
                timestamp = clock.monotonic_ns()
                if stamps["first_byte_ns"] is None:
                    stamps["first_byte_ns"] = timestamp
                stamps["last_byte_ns"] = timestamp
                for event in parser.feed(chunk):
                    consume(event, timestamp)
            if stamps["first_delta_ns"] is None:
                record["error_class"] = "empty_output"
            elif record["finish_reason"] not in {"stop", "length", "tool_calls", "function_call"}:
                raise ProtocolError
    except (TimeoutError, httpx.TimeoutException):
        record["error_class"] = "timeout"
    except httpx.TransportError:
        record["error_class"] = "network"
    except (ProtocolError, ValueError, TypeError, AttributeError, KeyError):
        record["error_class"] = record["error_class"] or "protocol"
    finally:
        if response is not None:
            try:
                await response.aclose()
            except httpx.TransportError:
                record["error_class"] = record["error_class"] or "network"
        stamps["completed_ns"] = clock.monotonic_ns()
        record["completed_at"] = iso(clock.now())
    record["cost_usd"] = cost_usd(record["usage"], route["price"])
    record["cost_estimated"] = record["usage"]["cached"] is None or (
        record["usage"]["cached"] > 0 and "cached_input_usd_per_mtok" not in route["price"]
    )
    return record


def schedule(routes: list[dict], rng: random.Random) -> list[list[tuple[dict, str, float, str]]]:
    lanes = defaultdict(list)
    for route in routes:
        lanes[route["provider_id"]].extend((route, stratum) for stratum in STRATA)
    result = []
    for _, tasks in sorted(lanes.items()):
        rng.shuffle(tasks)
        result.append(tasks)
    rng.shuffle(result)
    return [
        [
            (route, stratum, rng.uniform(0, 2), f"{rng.getrandbits(128):032x}")
            for route, stratum in lane
        ]
        for lane in result
    ]


async def run_suite(
    catalog: Catalog,
    *,
    region: str,
    output: Path,
    routes: list[dict] | None = None,
    seed: int | None = None,
    clock: Clock | None = None,
    transport: httpx.AsyncBaseTransport | None = None,
    run_id: str | None = None,
    demo: bool = False,
) -> Path:
    clock = clock or Clock()
    seed = seed if seed is not None else random.SystemRandom().getrandbits(64)
    rng = random.Random(seed)
    routes = routes if routes is not None else [r for r in catalog.routes.values() if r["enabled"]]
    if not routes:
        raise ValueError("No routes selected")
    keys = {}
    for route in routes:
        p = catalog.providers[route["provider_id"]]
        key = "demo" if demo else os.environ.get(p["api_key_env"])
        if not key:
            raise ValueError(f"Missing environment variable: {p['api_key_env']}")
        keys[p["id"]] = key
    run_id = run_id or f"{clock.now():%Y%m%dT%H%M%S}-{region}-{uuid.uuid4().hex[:12]}"
    output.mkdir(parents=True, exist_ok=True)
    destination = output / f"{run_id}.jsonl"
    async with httpx.AsyncClient(
        transport=transport or httpx.AsyncHTTPTransport(retries=0),
        timeout=httpx.Timeout(STALL_TIMEOUT),
        follow_redirects=False,
        trust_env=False,
    ) as client:
        with destination.open("x") as handle:
            gateways = defaultdict(lambda: asyncio.Semaphore(GATEWAY_CONCURRENCY))

            async def lane(tasks):
                for route, stratum, jitter, nonce in tasks:
                    provider = catalog.providers[route["provider_id"]]
                    await clock.sleep(jitter)
                    async with gateways[(provider["base_url"], provider["api_key_env"])]:
                        record = await measure(
                            client,
                            provider,
                            route,
                            stratum,
                            clock=clock,
                            run_id=run_id,
                            region=region,
                            seed=seed,
                            nonce=nonce,
                            api_key=keys[route["provider_id"]],
                            demo=demo,
                        )
                    handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                    handle.flush()

            async with asyncio.TaskGroup() as group:
                for tasks in schedule(routes, rng):
                    group.create_task(lane(tasks))
    return destination
