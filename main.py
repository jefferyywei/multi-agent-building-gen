from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DEFAULT_PROMPT = "3-bed apartment, 2 floors"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from building_layout.pipeline import run_pipeline


def load_prompt() -> str:
    if len(sys.argv) > 1:
        return " ".join(sys.argv[1:]).strip()
    return DEFAULT_PROMPT


if __name__ == "__main__":
    result = run_pipeline(load_prompt())
    print(result.model_dump_json(indent=2))
