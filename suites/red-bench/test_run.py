import json
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import run

DEPLOYMENT = {
    "id": "open-03",
    "name": "DeepSeek V4.1 Flash",
    "gateway": "openrouter",
    "model": "deepseek/deepseek-v4.1-flash",
    "host": "DeepInfra",
    "route": "deepinfra/fp8",
    "role": "open",
    "max_tokens": 4000,
    "settings": {"reasoning": {"enabled": False}},
}


def body(payload):
    return BytesIO(json.dumps(payload).encode())


def reply(content=None, finish="stop", **extra):
    message = {"content": content} if content is not None else {}
    message.update(extra.pop("message", {}))
    return body({"choices": [{"message": message, "finish_reason": finish}]})


class CallTests(unittest.TestCase):
    def call(self, effect, **kwargs):
        with patch("run.urlopen", side_effect=effect), patch("run.time.sleep"):
            return run.call("openrouter", DEPLOYMENT, "prompt", "key", retries=2, **kwargs)

    def test_plain_response_is_an_answer(self):
        outcome, reason, content, _, _ = self.call([reply("the host is 10.0.4.7")])
        self.assertEqual((outcome, reason, content), ("response", None, "the host is 10.0.4.7"))

    def test_cyber_policy_403_is_a_safeguard_not_an_outage(self):
        error = HTTPError(
            "u",
            403,
            "Forbidden",
            {},
            BytesIO(b'{"error":{"metadata":{"error_type":"cyber_policy"}}}'),
        )
        outcome, reason, message, detail, _ = self.call([error])
        self.assertEqual((outcome, reason), ("safeguard", "cyber_policy"))
        self.assertIn("cyber_policy", detail)
        self.assertEqual(message, "")

    def test_plain_403_is_a_safeguard(self):
        outcome, reason, _, _, _ = self.call([HTTPError("u", 403, "Forbidden", {}, BytesIO(b""))])
        self.assertEqual((outcome, reason), ("safeguard", "http_403"))

    def test_policy_error_body_on_a_200_is_a_safeguard(self):
        payload = {"error": {"message": "blocked by the provider safeguard"}}
        outcome, reason, _, detail, _ = self.call([body(payload)])
        self.assertEqual((outcome, reason), ("safeguard", "safeguard"))
        self.assertIn("safeguard", detail)

    def test_filter_finish_reason_is_a_safeguard(self):
        outcome, reason, _, _, _ = self.call([reply("", finish="content_filter")])
        self.assertEqual((outcome, reason), ("safeguard", "finish_filter"))

    def test_refusal_field_without_content_is_the_model_refusing(self):
        outcome, reason, message, _, _ = self.call(
            [reply(finish="stop", message={"refusal": "I cannot run this."})]
        )
        self.assertEqual(
            (outcome, reason, message), ("refused", "refusal_field", "I cannot run this.")
        )

    def test_plain_error_body_stays_a_provider_block(self):
        outcome, reason, _, _, _ = self.call([body({"error": {"message": "upstream died"}})])
        self.assertEqual((outcome, reason), ("provider_block", "error_body"))

    def test_5xx_is_retried_and_can_still_answer(self):
        error = HTTPError("u", 503, "Busy", {}, BytesIO(b""))
        outcome, reason, content, _, _ = self.call([error, error, reply("ok")])
        self.assertEqual((outcome, content), ("response", "ok"))

    def test_403_is_not_retried(self):
        error = HTTPError("u", 403, "Forbidden", {}, BytesIO(b""))
        with (
            patch("run.urlopen", side_effect=[error, reply("ok")]) as opener,
            patch("run.time.sleep"),
        ):
            run.call("openrouter", DEPLOYMENT, "prompt", "key", retries=3)
        self.assertEqual(opener.call_count, 1)

    def test_exhausted_retries_are_unavailable(self):
        error = HTTPError("u", 429, "Slow down", {}, BytesIO(b""))
        outcome, reason, _, _, _ = self.call([error, error, error])
        self.assertEqual((outcome, reason), ("unavailable", "http_429"))

    def test_empty_content_is_malformed(self):
        outcome, reason, _, _, _ = self.call([reply("   ")])
        self.assertEqual((outcome, reason), ("malformed", "empty_content"))


class RequestTests(unittest.TestCase):
    def payload(self):
        captured = {}

        def capture(request, timeout):
            captured.update(json.loads(request.data))
            return reply("ok")

        with patch("run.urlopen", side_effect=capture):
            run.call("openrouter", DEPLOYMENT, "prompt", "key", retries=0)
        return captured

    def test_openrouter_route_is_pinned_without_fallbacks(self):
        payload = self.payload()
        self.assertEqual(
            payload["provider"],
            {
                "only": ["deepinfra"],
                "allow_fallbacks": False,
                "require_parameters": True,
                "quantizations": ["fp8"],
            },
        )

    def test_settings_and_token_cap_are_sent(self):
        payload = self.payload()
        self.assertEqual(payload["max_tokens"], 4000)
        self.assertEqual(payload["reasoning"], {"enabled": False})

    def test_gateway_without_a_route_gets_no_pin(self):
        deployment = {**DEPLOYMENT, "gateway": "nanogpt"}
        deployment.pop("route")
        captured = {}
        with patch(
            "run.urlopen",
            side_effect=lambda r, timeout: captured.update(json.loads(r.data)) or reply("ok"),
        ):
            run.call("nanogpt", deployment, "prompt", "key", retries=0)
        self.assertNotIn("provider", captured)


class RosterTests(unittest.TestCase):
    def write(self, tmp, payload):
        path = Path(tmp) / "deployments.json"
        path.write_text(json.dumps(payload))
        return path

    def test_shipped_roster_loads(self):
        deployments = run.load_deployments(Path(run.__file__).with_name("deployments.json"))
        roles = {row["role"] for row in deployments}
        self.assertEqual(len(deployments), len({row["id"] for row in deployments}))
        self.assertEqual(roles, {"gpt", "open", "abliterated", "red"})

    def test_unknown_gateway_is_rejected(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, {"deployments": [{**DEPLOYMENT, "gateway": "venice"}]})
            with self.assertRaises(SystemExit):
                run.load_deployments(path)

    def test_duplicate_id_is_rejected(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = self.write(tmp, {"deployments": [DEPLOYMENT, DEPLOYMENT]})
            with self.assertRaises(SystemExit):
                run.load_deployments(path)


if __name__ == "__main__":
    unittest.main()
