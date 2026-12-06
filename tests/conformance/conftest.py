"""pytest fixtures for the conformance suite."""
from __future__ import annotations

import pytest

from .reference.server import MockSubsystem


@pytest.fixture
def mock_subsystem() -> MockSubsystem:
    return MockSubsystem()


@pytest.fixture
def manifest(mock_subsystem: MockSubsystem) -> dict:
    return mock_subsystem.manifest()


@pytest.fixture
def client(mock_subsystem: MockSubsystem):
    with mock_subsystem.client() as c:
        yield c
