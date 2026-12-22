"""Database availability must not gate anonymous computation."""

from unittest.mock import Mock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import OperationalError

from app.backend import api


@pytest.fixture
def database(monkeypatch):
    init = Mock(side_effect=OperationalError(None, None, Exception("offline")))
    monkeypatch.setattr(api, "init_db", init)
    api._ensure_database.cache_clear()
    yield init
    api._ensure_database.cache_clear()


def test_anonymous_startup_and_feedback_recovery(database, monkeypatch):
    monkeypatch.setattr(api, "ACCOUNTS_ENABLED", False)
    api.startup()
    database.assert_not_called()

    db = Mock()
    request = Mock(headers={})
    payload = api.FeedbackRequest(rating=5, message="Test feedback")
    with pytest.raises(HTTPException) as failure:
        api.feedback(payload, request, db)
    assert failure.value.status_code == 503
    db.commit.assert_not_called()
    db.rollback.assert_called_once()

    database.side_effect = None
    assert api.feedback(payload, request, db) == {"status": "received"}
    db.commit.assert_called_once()
    assert database.call_count == 2


def test_accounts_still_require_database(database, monkeypatch):
    monkeypatch.setattr(api, "ACCOUNTS_ENABLED", True)
    with pytest.raises(OperationalError):
        api.startup()
