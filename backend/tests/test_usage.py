from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from gateway import config, db, usage


def _setup(tmp_path, monkeypatch, *, five_hour=1_000, weekly=2_000):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "usage.db")
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.setattr(config, "FREE_PLAN_FIVE_HOUR_TOKEN_LIMIT", five_hour)
    monkeypatch.setattr(config, "FREE_PLAN_WEEKLY_TOKEN_LIMIT", weekly)
    db.init_db()
    db.create_user(
        user_id="usr_usage",
        email="usage@example.com",
        display_name="Usage",
        password_hash="not-used-by-this-test",
    )


def test_reservation_is_settled_to_provider_usage_and_is_per_account(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    reservation = usage.reserve("usr_usage", 600)
    assert usage.snapshot("usr_usage")["windows"]["five_hour"]["pending_tokens"] == 600

    assert usage.settle(reservation, 320) is True
    snapshot = usage.snapshot("usr_usage")
    assert snapshot["plan"] == {"id": "free", "name": "Grátis"}
    assert snapshot["windows"]["five_hour"]["used_tokens"] == 320
    assert snapshot["windows"]["five_hour"]["remaining_tokens"] == 680
    assert usage.snapshot("someone_else")["windows"]["five_hour"]["used_tokens"] == 0


def test_five_hour_limit_denies_an_over_budget_request(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, five_hour=1_000)
    reservation = usage.reserve("usr_usage", 600)
    usage.settle(reservation, 600)

    with pytest.raises(usage.QuotaExceeded) as error:
        usage.reserve("usr_usage", 401)
    detail = error.value.as_detail()
    assert detail["window"] == "five_hour"
    assert detail["used_tokens"] == 600
    assert detail["limit_tokens"] == 1_000


def test_weekly_limit_is_enforced_independently(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, five_hour=1_000, weekly=500)
    first = usage.reserve("usr_usage", 300)
    usage.settle(first, 300)

    with pytest.raises(usage.QuotaExceeded) as error:
        usage.reserve("usr_usage", 201)
    assert error.value.window_kind == "weekly"


def test_expired_window_resets_from_the_first_reserved_request(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    start = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)
    reservation = usage.reserve("usr_usage", 700, now=start)
    usage.settle(reservation, 700)

    before_reset = usage.snapshot("usr_usage", now=start + timedelta(hours=4, minutes=59))
    after_reset = usage.snapshot("usr_usage", now=start + timedelta(hours=5))
    assert before_reset["windows"]["five_hour"]["used_tokens"] == 700
    assert after_reset["windows"]["five_hour"]["used_tokens"] == 0
    assert after_reset["windows"]["five_hour"]["reset_at"] is None


def test_parallel_reservations_cannot_cross_the_limit(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, five_hour=1_000, weekly=2_000)

    def attempt() -> str:
        try:
            return usage.reserve("usr_usage", 600)
        except usage.QuotaExceeded:
            return "denied"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: attempt(), range(2)))
    assert sum(outcome != "denied" for outcome in outcomes) == 1
    assert usage.snapshot("usr_usage")["windows"]["five_hour"]["pending_tokens"] == 600

