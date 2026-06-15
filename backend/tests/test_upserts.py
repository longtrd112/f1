"""Tests for load/upserts.py — idempotency: loading the same rows twice yields
one row, not two. Run against a temporary database.
"""
from __future__ import annotations

import pytest


@pytest.mark.skip(reason="implemented in the load step")
def test_upsert_results_is_idempotent() -> None:
    ...
