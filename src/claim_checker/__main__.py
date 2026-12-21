import argparse
from pathlib import Path
import sys

from .checker import check


def main() -> int:
    parser = argparse.ArgumentParser(description="Check simple factual claims against a reference, offline.")
    parser.add_argument("--reference", required=True, type=Path, help="UTF-8 reference text file")
    parser.add_argument("--answer", required=True, type=Path, help="UTF-8 answer text file")
    args = parser.parse_args()
    try:
        # Decode bytes directly: universal-newline translation would break offsets.
        reference = args.reference.read_bytes().decode("utf-8")
        answer = args.answer.read_bytes().decode("utf-8")
        output = check(reference, answer).model_dump_json(indent=2)
    except Exception as exc:
        print(f"claim-checker: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
