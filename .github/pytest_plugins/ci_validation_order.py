"""Prioritize small unit and contract tests in pull request CI."""

import pytest

PRIORITY_MODULES = {
    "test_constants.py",
    "test_foundations.py",
    "test_models.py",
    "test_primitives.py",
    "test_unit_metadata.py",
}


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Use stable sorting to keep collection order within both groups."""
    items.sort(key=lambda item: item.path.name not in PRIORITY_MODULES)
