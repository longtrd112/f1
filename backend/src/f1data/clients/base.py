"""Shared HTTP GET with retry + exponential backoff on HTTP 429.

Both Jolpica and OpenF1 are rate-limited, so the backoff lives once here and
both clients inherit it.
"""
from __future__ import annotations
# class BaseClient: GET with retries, honoring Retry-After / exponential backoff.
