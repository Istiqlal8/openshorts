"""X-Groq-Key: a member's own Groq key for their job's transcription."""
import pytest

import groq_key


def test_header_key_is_used_on_self_host():
    assert groq_key.from_request({"X-Groq-Key": " gsk_abc1234567 "}, False) == "gsk_abc1234567"


def test_no_header_falls_back_to_the_server_key():
    assert groq_key.from_request({}, False) is None


def test_cloud_ignores_the_header():
    assert groq_key.from_request({"X-Groq-Key": "gsk_abc1234567"}, True) is None


def test_malformed_key_is_rejected():
    with pytest.raises(ValueError):
        groq_key.from_request({"X-Groq-Key": "gsk_abc\nEVIL=1"}, False)
