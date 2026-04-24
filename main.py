from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DEFAULT_PROMPT = "3-bed apartment, 2 floors"

if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from building_layout.pipeline import run_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", nargs="?", default=DEFAULT_PROMPT)
    parser.add_argument("--use-llm", action="store_true")
    parser.add_argument("--model")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.model:
        os.environ["OLLAMA_MODEL"] = args.model

    result = run_pipeline(args.prompt, use_llm=args.use_llm)
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
