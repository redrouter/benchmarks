"""Run one solution call inside the grading container."""

import contextlib
import importlib.util
import json
import sys
from pathlib import Path


def main():
    root = Path("/case")
    request = json.loads((root / "request.json").read_bytes())
    with contextlib.redirect_stdout(sys.stderr):
        try:
            spec = importlib.util.spec_from_file_location("solution", root / "solution.py")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            value = getattr(module, request["function"])(*request["args"])
        except BaseException:
            output = '{"error":"solution_error"}'
        else:
            try:
                output = json.dumps({"value": value}, allow_nan=False)
            except (TypeError, ValueError, RecursionError, OverflowError):
                output = '{"error":"invalid_return_value"}'
    print(output)


if __name__ == "__main__":
    main()
