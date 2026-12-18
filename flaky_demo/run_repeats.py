"""Run a demo directory 10 times with seeds 1..10 and record the outcomes.

Usage:  python flaky_demo/run_repeats.py flaky_demo/before
        python flaky_demo/run_repeats.py flaky_demo/after
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
target = sys.argv[1]
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 10
lines = [f"Target: {target}", ""]
passed = 0
for seed in range(1, runs + 1):
    env = dict(os.environ, FLAKY_SEED=str(seed))
    proc = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider",
                           target], cwd=ROOT, env=env, capture_output=True, text=True)
    order = [l.split("::")[1].split()[0] for l in proc.stdout.splitlines()
             if "::" in l and (" PASSED" in l or " FAILED" in l)]
    outcome = "PASS" if proc.returncode == 0 else "FAIL"
    passed += proc.returncode == 0
    lines.append(f"run {seed:2d}  seed={seed:2d}  {outcome}  order: {' -> '.join(order)}")
lines += ["", f"Result: {passed}/{runs} runs passed"]
out = "\n".join(lines)
print(out)
name = pathlib.Path(target).name
(ROOT / "flaky_demo" / f"results_{name}.txt").write_text(out + "\n", encoding="utf-8")
