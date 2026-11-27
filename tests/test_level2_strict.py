import os
import pytest
from pipeline.common import strict_fallback


def test_strict_fallback_raises_when_real_media_required(monkeypatch):
    monkeypatch.setenv('REQUIRE_REAL_MEDIA','1')
    with pytest.raises(RuntimeError, match='fallback is prohibited'):
        strict_fallback('test-stage', RuntimeError('provider down'))


def test_demo_mode_allows_fallback(monkeypatch):
    monkeypatch.setenv('REQUIRE_REAL_MEDIA','0')
    assert strict_fallback('test-stage', RuntimeError('provider down')) is None
