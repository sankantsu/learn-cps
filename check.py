"""Run the lesson tests and print a summary.

Usage:
    python3 check.py                      every lesson, testing exercise.py
    python3 check.py --solution           every lesson, testing solution.py
    python3 check.py lesson07 extra/recap only these lessons

For the details of one lesson, run its test.py directly:
    cd lesson07 && python3 test.py [--solution]
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def lessons(names):
    if names:
        return [ROOT / n for n in names]
    found = sorted(ROOT.glob("lesson*/test.py")) + sorted(ROOT.glob("extra/*/test.py"))
    return [t.parent for t in found]


def main():
    args = sys.argv[1:]
    solution = "--solution" in args
    names = [a for a in args if a != "--solution"]
    failed = 0
    for folder in lessons(names):
        test = folder / "test.py"
        label = str(folder.relative_to(ROOT))
        if not test.exists():
            print(f"{label:16} (no test.py)")
            continue
        cmd = [sys.executable, "test.py"] + (["--solution"] if solution else [])
        out = subprocess.run(
            cmd, cwd=folder, capture_output=True, text=True, timeout=300, check=False
        )
        lines = out.stdout.splitlines()
        passed = sum(line.startswith("PASS") for line in lines)
        fails = sum(line.startswith("FAIL") for line in lines)
        crashed = out.returncode != 0
        status = "ok" if fails == 0 and not crashed else "FAIL"
        note = f"  (crashed: {out.stderr.strip().splitlines()[-1]})" if crashed else ""
        print(f"{label:16} {status:4}  {passed:3} passed, {fails:3} failed{note}")
        failed += status != "ok"
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
