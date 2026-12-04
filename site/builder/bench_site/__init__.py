from pathlib import Path

_here = Path(__file__).resolve().parent
# Templates, assets and data: the checkout's site/ folder, or the copy packaged in the wheel.
SITE = _here.parents[1] if (_here.parents[1] / "templates").is_dir() else _here / "_site"
