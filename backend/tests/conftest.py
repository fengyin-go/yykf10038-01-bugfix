"""Pytest conftest：提供测试客户端和 fixture。"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 将 backend 目录加入路径以便 import
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def store():
    from app.store import store as _store
    return _store