"""Analyze one message with the real OpenAI API (costs a little; needs OPENAI_API_KEY).

Usage: uv run python scripts/try_analyze.py "Kenapa tagihan saya bulan ini naik?"
"""

import sys

from telco_agent.analysis import AnalysisError, analyze_message

USAGE = 'Usage: uv run python scripts/try_analyze.py "Kenapa tagihan saya bulan ini naik?"'


def main(argv: list[str]) -> int:
    message = " ".join(argv).strip()
    if not message:
        print(USAGE, file=sys.stderr)
        return 2
    try:
        analysis = analyze_message(message)
    except AnalysisError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    print(analysis.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
