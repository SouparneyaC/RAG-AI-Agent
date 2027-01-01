"""Run all repository-owned offline application and parsing benchmark tests."""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--original-archives",
        type=Path,
        help="Also run tests from the original, locally supplied PARSE-001-V ZIPs",
    )
    args = parser.parse_args()
    commands = [["-m", "unittest", "-v"]]
    for folder in ("parse002", "parse003_b1", "parse003_b2"):
        commands.append(
            ["-m", "unittest", "discover", "-s", f"benchmarks/{folder}", "-v"]
        )
    if args.original_archives:
        commands.append(
            ["benchmarks/parse001/validate_original.py", "--tests-only",
             "--archives", str(args.original_archives.resolve())]
        )
    for command in commands:
        subprocess.run([sys.executable, *command], cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
