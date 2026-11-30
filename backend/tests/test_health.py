from contextlib import contextmanager

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api import health
from app.main import app


def test_health_check_reports_success_when_database_query_succeeds(monkeypatch):
    class Connection:
        def execute(self, _statement):
            return 1

    class Engine:
        @contextmanager
        def connect(self):
            yield Connection()

    monkeypatch.setattr(health, "engine", Engine())
    response = health.health_check()
    assert response.model_dump() == {"status": "ok", "database": "connected"}


def test_health_check_reports_database_failure_without_leaking_details(monkeypatch):
    class Engine:
        @contextmanager
        def connect(self):
            raise SQLAlchemyError("private connection detail")
            yield  # pragma: no cover - makes this a context manager

    monkeypatch.setattr(health, "engine", Engine())
    with pytest.raises(HTTPException) as error:
        health.health_check()
    assert error.value.status_code == 503
    assert error.value.detail == "Database connection unavailable"
    assert "private" not in error.value.detail


def test_health_and_swagger_routes_are_registered():
    paths = app.openapi()["paths"]
    assert "/api/v1/health" in paths
    assert app.docs_url == "/docs"
    assert app.openapi_url == "/openapi.json"
