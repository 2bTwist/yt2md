"""Shared test fixtures."""

from __future__ import annotations

import os
from collections.abc import Callable

import pytest

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


@pytest.fixture
def make_vtt(tmp_path) -> Callable[[str], str]:
    """Write VTT content to a temp file and return its path."""

    def _make(content: str, name: str = "t.vtt") -> str:
        p = tmp_path / name
        p.write_text(content, encoding="utf-8")
        return str(p)

    return _make
