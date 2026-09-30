"""
JARVIS Test Runner - Executes the full test suite and generates a report.
Usage:  python tests/run_tests.py
"""

import os
import sys
import subprocess
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)

def main():
    print("=" * 70)
    print("  JARVIS AI SYSTEM - AUTOMATED TEST SUITE")
    print(f"  Run at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # Build pytest args
    args = [
        sys.executable, "-m", "pytest",
        "tests/",
        "-v",                   # Verbose output
        "--tb=short",           # Short tracebacks
        "-x",                   # Stop on first failure (remove to see all)
        "--no-header",          # Skip pytest header
        "-q",                   # Quieter progress dots
    ]

    # Optional: Generate HTML report if pytest-html is installed
    try:
        import pytest_html  # noqa: F401
        report_path = os.path.join(PROJECT_ROOT, "tests", "report.html")
        args.extend(["--html", report_path, "--self-contained-html"])
        print(f"  HTML report will be saved to: {report_path}")
    except ImportError:
        pass

    # Ensure UTF-8 output on Windows consoles
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    print("=" * 70)
    print()

    result = subprocess.run(args, cwd=PROJECT_ROOT)

    print()
    print("=" * 70)
    if result.returncode == 0:
        print("  [SUCCESS] ALL 206+ TESTS PASSED!")
    else:
        print(f"  [FAILURE] TESTS FAILED (exit code: {result.returncode})")
    print("=" * 70)

    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
