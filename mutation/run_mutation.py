"""Controlled mutation experiment (single-change mutants, applied one at a time).

Usage (from the project root, on the corrected implementation):
    python mutation/run_mutation.py

For every mutant the script
  1. checks that the original expression occurs exactly once on the given line,
  2. writes the mutated file,
  3. runs three suites with pytest: STARTER, EXPANDED (before the follow-up
     tests) and FINAL (expanded + tests/test_mutation_followup.py),
  4. restores the original file (always, even on error),
and writes a Markdown table plus the raw pytest output to mutation/results/.
The baseline (no mutant) is run first and must pass for all suites.
"""
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "mutation" / "results"
TIMEOUT = 60

# Python decides whether cached bytecode is current from the source file's size
# and its modification time in whole seconds. Two mutants of equal length written
# within the same second would therefore run stale code, so caching is disabled.
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

SUITES = {
    "starter": ["tests/test_starter.py"],
    "expanded": ["tests", "--ignore=tests/test_mutation_followup.py"],
    "final": ["tests"],
}

# (id, file, line, original, mutated, operator)
MUTANTS = [
    ("M01", "bookstore/pricing.py", 2, "subtotal < 0", "subtotal <= 0", "relational"),
    ("M02", "bookstore/pricing.py", 4, "subtotal >= 10000", "subtotal > 10000", "relational"),
    ("M03", "bookstore/pricing.py", 4, "premium and subtotal", "premium or subtotal", "Boolean"),
    ("M04", "bookstore/pricing.py", 5, "return 15", "return 10", "constant"),
    ("M05", "bookstore/pricing.py", 8, "if coupon:", "if not coupon:", "Boolean"),
    ("M06", "bookstore/pricing.py", 16, "subtotal >= 15000", "subtotal > 15000", "relational"),
    ("M07", "bookstore/pricing.py", 16, "subtotal >= 15000", "subtotal > 14999", "relational+constant"),
    ("M08", "bookstore/pricing.py", 19, "return 500", "return 1000", "constant"),
    ("M09", "bookstore/pricing.py", 21, "return 1500", "return 1000", "constant"),
    ("M10", "bookstore/pricing.py", 26, "// 100", "/ 100", "arithmetic"),
    ("M11", "bookstore/pricing.py", 27, "subtotal - discount", "subtotal + discount", "arithmetic"),
    ("M12", "bookstore/orders.py", 12, "quantity <= 0", "quantity < 0", "relational"),
    ("M13", "bookstore/orders.py", 12, "unit_price <= 0", "unit_price < 0", "relational"),
    ("M14", "bookstore/orders.py", 14, "quantity > self.stock[sku]", "quantity >= self.stock[sku]", "relational"),
    ("M15", "bookstore/orders.py", 17, "self.stock[sku] -= quantity", "self.stock[sku] += quantity", "arithmetic"),
    ("M16", "bookstore/orders.py", 24, "'PLACED'", "'SHIPPED'", "constant"),
    ("M17", "bookstore/orders.py", 30, "!=", "==", "relational"),
    ("M18", "bookstore/orders.py", 32, "+= order['quantity']", "-= order['quantity']", "arithmetic"),
    ("M19", "bookstore/orders.py", 9, "coupon=False", "coupon=True", "constant"),
    ("M20", "bookstore/orders.py", 9, "express=False", "express=True", "constant"),
    ("M21", "bookstore/orders.py", 12, "quantity <= 0", "quantity == 0", "relational"),
    ("M22", "bookstore/orders.py", 12, "unit_price <= 0", "unit_price == 0", "relational"),
]


def run_suite(paths):
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
           "-rf", "--no-header", *paths]
    try:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                              timeout=TIMEOUT, env=ENV)
    except subprocess.TimeoutExpired:
        return "timeout", [], "TIMEOUT"
    out = proc.stdout + proc.stderr
    failed = sorted(set(re.findall(r"^FAILED (.+?)(?: - .*)?$", out, flags=re.M)))
    if proc.returncode == 0:
        return "survived", [], out
    if proc.returncode == 1:
        return "killed", failed, out
    return "invalid", failed, out  # collection / syntax / usage error


def short(test_id):
    return test_id.split("::", 1)[-1]


def clear_bytecode():
    for name in ("bookstore", "tests"):
        shutil.rmtree(ROOT / name / "__pycache__", ignore_errors=True)


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    clear_bytecode()
    log = []

    for name, paths in SUITES.items():
        status, _, out = run_suite(paths)
        log.append(f"### BASELINE {name}: {status}\n{out}\n")
        if status != "survived":
            print(f"Baseline {name} suite does not pass - aborting.")
            (RESULTS / "raw_log.txt").write_text("\n".join(log), encoding="utf-8")
            return 1

    rows = []
    for mid, rel, line, old, new, op in MUTANTS:
        path = ROOT / rel
        original = path.read_bytes()
        lines = original.decode("utf-8").splitlines(keepends=True)
        target = lines[line - 1]
        if target.count(old) != 1:
            raise SystemExit(f"{mid}: '{old}' not found exactly once on {rel}:{line}")
        lines[line - 1] = target.replace(old, new)
        try:
            path.write_text("".join(lines), encoding="utf-8", newline="")
            result = {}
            for name, paths in SUITES.items():
                status, failed, out = run_suite(paths)
                result[name] = (status, failed)
                log.append(f"### {mid} {rel}:{line} '{old}' -> '{new}' | {name}: {status}\n{out}\n")
        finally:
            path.write_bytes(original)  # restore baseline after every mutant
        rows.append((mid, rel, line, old, new, op, result))
        print(mid, {k: v[0] for k, v in result.items()})

    (RESULTS / "raw_log.txt").write_text("\n".join(log), encoding="utf-8")

    md = ["| ID | File:line | Operator | Original | Mutated | Starter suite | Expanded suite | Final suite | Killing tests |",
          "|---|---|---|---|---|---|---|---|---|"]
    for mid, rel, line, old, new, op, res in rows:
        kills = res["expanded"][1] or res["final"][1]
        kill_txt = "<br>".join(short(t) for t in kills[:4])
        if len(kills) > 4:
            kill_txt += f"<br>(+{len(kills) - 4} more)"
        starter = res["starter"][0]
        if res["starter"][1]:
            starter += " (" + ", ".join(short(t) for t in res["starter"][1]) + ")"
        md.append(f"| {mid} | {rel}:{line} | {op} | `{old}` | `{new}` | {starter} | "
                  f"{res['expanded'][0]} | {res['final'][0]} | {kill_txt or '-'} |")
    (RESULTS / "mutation_table.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
