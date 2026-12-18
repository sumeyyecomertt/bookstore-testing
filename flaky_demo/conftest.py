"""Simulates randomised test ordering (as pytest-randomly or parallel runners do).

The order is controlled by the FLAKY_SEED environment variable so that every
run of the experiment is reproducible.
"""
import os
import random


def pytest_collection_modifyitems(session, config, items):
    seed = int(os.environ.get("FLAKY_SEED", "0"))
    random.Random(seed).shuffle(items)
    config._flaky_order = [item.name for item in items]


def pytest_report_header(config):
    return f"FLAKY_SEED={os.environ.get('FLAKY_SEED', '0')}"
