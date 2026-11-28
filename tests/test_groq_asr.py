import pytest
import requests

import groq_asr


class _Resp:
    status_code = 200

    def json(self):
        return {"segments": []}


@pytest.fixture
def chunk(tmp_path, monkeypatch):
    monkeypatch.setattr(groq_asr.time, "sleep", lambda s: None)
    path = tmp_path / "chunk.mp3"
    path.write_bytes(b"x")
    return str(path)


def _flaky_post(failures):
    calls = []

    def post(*args, **kwargs):
        calls.append(1)
        if len(calls) <= failures:
            raise requests.ConnectionError("Network is unreachable")
        return _Resp()
    return post, calls


def test_dropped_connection_is_retried_until_it_succeeds(chunk, monkeypatch):
    post, calls = _flaky_post(failures=2)
    monkeypatch.setattr(groq_asr.requests, "post", post)
    assert groq_asr._request_chunk(chunk, "k") == {"segments": []}


def test_connection_error_surfaces_after_the_last_retry(chunk, monkeypatch):
    post, calls = _flaky_post(failures=99)
    monkeypatch.setattr(groq_asr.requests, "post", post)
    with pytest.raises(requests.ConnectionError):
        groq_asr._request_chunk(chunk, "k")
    assert len(calls) == 3


def test_http_errors_are_not_retried(chunk, monkeypatch):
    calls = []

    def post(*args, **kwargs):
        calls.append(1)
        resp = _Resp()
        resp.status_code, resp.text = 401, "bad key"
        return resp
    monkeypatch.setattr(groq_asr.requests, "post", post)
    with pytest.raises(RuntimeError):
        groq_asr._request_chunk(chunk, "k")
    assert len(calls) == 1
