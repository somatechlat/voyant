"""VOY-ARCH-LAW-00 identity law — visual scraper WS session scope.

The browser session is scoped by the STATED session key or the connection is
closed with the protocol's reason frame — a session id is never invented
(two unstated connections would otherwise share one browser session).
"""

from __future__ import annotations

from contextlib import suppress

import pytest
from channels.testing import WebsocketCommunicator
from django.conf import settings

from apps.scraper.visual.consumer import ScraperConsumer

SESSION_REFUSAL = (
    "identity required: state the caller's session_key claim; session_key is never invented"
)


@pytest.fixture(autouse=True)
def in_memory_channel_layer(monkeypatch):
    """The test channel layer is in-memory — no external broker is involved."""
    monkeypatch.setattr(
        settings, "CHANNEL_LAYERS", {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
    )


class _StubBrowserManager:
    async def close_session(self, session_id: str) -> None:
        return None


@pytest.fixture()
def stub_browser_manager(monkeypatch):
    monkeypatch.setattr(
        "apps.scraper.visual.consumer.get_browser_manager",
        lambda: _StubBrowserManager(),
    )


@pytest.mark.asyncio
async def test_stated_session_key_proceeds_verbatim(stub_browser_manager):
    communicator = WebsocketCommunicator(ScraperConsumer.as_asgi(), "/ws/visual")
    communicator.scope["session"] = {"session_key": "sk-verbatim-1"}
    accepted, _ = await communicator.connect()
    assert accepted is True
    frame = await communicator.receive_json_from(timeout=2)
    assert frame == {"type": "connected", "session_id": "sk-verbatim-1"}  # VERBATIM
    with suppress(Exception):
        await communicator.disconnect()


@pytest.mark.asyncio
async def test_missing_session_claim_refused_with_reason_frame(stub_browser_manager):
    communicator = WebsocketCommunicator(ScraperConsumer.as_asgi(), "/ws/visual")
    communicator.scope["session"] = {}
    accepted, _ = await communicator.connect()
    assert accepted is True
    frame = await communicator.receive_json_from(timeout=2)
    assert frame == {"type": "error", "message": SESSION_REFUSAL}
    close = await communicator.receive_output(timeout=2)
    assert close["type"] == "websocket.close"
    with suppress(Exception):
        await communicator.wait()


@pytest.mark.asyncio
async def test_blank_session_claim_refused_with_reason_frame(stub_browser_manager):
    communicator = WebsocketCommunicator(ScraperConsumer.as_asgi(), "/ws/visual")
    communicator.scope["session"] = {"session_key": ""}
    accepted, _ = await communicator.connect()
    assert accepted is True
    frame = await communicator.receive_json_from(timeout=2)
    assert frame == {"type": "error", "message": SESSION_REFUSAL}
    with suppress(Exception):
        await communicator.wait()
