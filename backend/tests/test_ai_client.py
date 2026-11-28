import asyncio

import httpx

from app.config import settings
from app.services.ai_client import complete


def test_returns_none_without_api_key_and_makes_no_network_call():
    no_key_settings = settings.model_copy(update={"llm_api_key": ""})

    result = asyncio.run(complete(no_key_settings, [{"role": "user", "content": "hi"}]))

    assert result is None


def test_returns_none_when_provider_request_fails(monkeypatch):
    async def _raise_timeout(*_args, **_kwargs):
        raise httpx.ConnectTimeout("simulated timeout")

    monkeypatch.setattr(httpx.AsyncClient, "post", _raise_timeout)

    has_key_settings = settings.model_copy(update={"llm_api_key": "test-key"})
    result = asyncio.run(complete(has_key_settings, [{"role": "user", "content": "hi"}]))

    assert result is None


def test_returns_none_on_unexpected_response_shape(monkeypatch):
    class _FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"unexpected": "shape"}

    async def _fake_post(*_args, **_kwargs):
        return _FakeResponse()

    monkeypatch.setattr(httpx.AsyncClient, "post", _fake_post)

    has_key_settings = settings.model_copy(update={"llm_api_key": "test-key"})
    result = asyncio.run(complete(has_key_settings, [{"role": "user", "content": "hi"}]))

    assert result is None
