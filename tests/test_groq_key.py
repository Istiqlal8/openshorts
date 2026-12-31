"""X-Groq-Key: a member's own Groq key for their job's transcription."""
import pytest

import groq_key


def test_header_key_is_used_on_self_host():
    assert groq_key.from_request({"X-Groq-Key": " gsk_abc1234567 "}, False) == "gsk_abc1234567"


def test_no_header_is_no_key():
    assert groq_key.from_request({}, False) is None


def test_cloud_ignores_the_header():
    assert groq_key.from_request({"X-Groq-Key": "gsk_abc1234567"}, True) is None


def test_malformed_key_is_rejected():
    with pytest.raises(ValueError):
        groq_key.from_request({"X-Groq-Key": "gsk_abc\nEVIL=1"}, False)


@pytest.mark.parametrize("backend, billing, needed", [
    ("groq", False, True), ("whisper", False, False), ("groq", True, False)])
def test_required_only_where_groq_transcribes_on_self_host(monkeypatch, backend, billing, needed):
    monkeypatch.setenv("TRANSCRIBE_BACKEND", backend)
    assert groq_key.required(billing) is needed


def test_a_job_without_a_groq_key_is_refused(monkeypatch):
    app = pytest.importorskip("app")
    from fastapi.testclient import TestClient
    monkeypatch.setenv("TRANSCRIBE_BACKEND", "groq")
    monkeypatch.setattr(app, "BILLING_ENABLED", False)
    resp = TestClient(app.app).post("/api/process", headers={"X-Gemini-Key": "k"},
                                    json={"url": "https://youtu.be/x", "acknowledged": True})
    assert (resp.status_code, "Groq" in resp.json()["detail"]) == (400, True)
