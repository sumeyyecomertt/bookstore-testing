# Online Bookstore testing project
Read the separate student project brief for the authoritative requirements and weekly tasks. Run commands from this directory using Python 3.12.

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing

The supplied tests are only a starting point. Preserve the original implementation in Git before making changes. Do not treat the implementation as the specification.

## Running the final tests (Python 3.12)

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

`pytest.ini` limits the default run to `tests/` (72 tests: the unchanged starter tests plus
`test_pricing.py`, `test_orders.py` and `test_mutation_followup.py`).

Additional experiments:

    python mutation/run_mutation.py                      # 22 mutants, starter vs expanded vs final suite
    python flaky_demo/run_repeats.py flaky_demo/before   # order-dependent test, 10 seeded runs
    python flaky_demo/run_repeats.py flaky_demo/after    # repaired with a fixture, 10 runs

The original starter code is preserved in the first commit, tag `baseline-original`.
Evidence (terminal output, coverage XML, CI screenshots) is in `evidence/`; the report is in `report/`.
