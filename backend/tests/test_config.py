import pytest

from gateway.config import validate_local_ai_url


def test_local_ai_url_cannot_leave_loopback():
    assert validate_local_ai_url("http://127.0.0.1:8000/v1") == "http://127.0.0.1:8000/v1"
    with pytest.raises(RuntimeError):
        validate_local_ai_url("https://example.invalid/v1")
    with pytest.raises(RuntimeError):
        validate_local_ai_url("http://192.168.18.5:8000/v1")

