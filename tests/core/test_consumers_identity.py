"""VOY-ARCH-LAW-00 identity law — WebSocket scoping (apps/core/consumers.py).

A WS connection scopes by the STATED tenant claim or is refused with the
protocol's named reason frame; the channel-layer group is never shared under
an invented ``global``/``default`` scope.
"""

from __future__ import annotations

from contextlib import suppress

import pytest
from channels.testing import WebsocketCommunicator
from django.conf import settings

from apps.core.consumers import VoyantConsumer

TENANT_REFUSAL = "identity required: state the caller's tenant claim; tenant_id is never invented"


@pytest.fixture(autouse=True)
def in_memory_channel_layer(monkeypatch):
    """The test channel layer is in-memory — no external broker is involved."""
    monkeypatch.setattr(
        settings, "CHANNEL_LAYERS", {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
    )


def _consumer() -> VoyantConsumer:
    consumer = VoyantConsumer()
    consumer.scope = {}  # the ASGI call normally populates this
    return consumer


class TestSetUserContext:
    """The validated principal's stated claim, or a named refusal (ValueError)."""

    def test_blank_tenant_claim_is_refused_with_named_reason(self):
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            _consumer()._set_user_context({"user_id": "u-1", "tenant_id": ""})

    def test_missing_tenant_claim_is_refused_with_named_reason(self):
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            _consumer()._set_user_context({"user_id": "u-1"})

    def test_stated_tenant_proceeds_verbatim(self):
        consumer = _consumer()
        consumer._set_user_context({"user_id": "u-1", "tenant_id": "tenant-alpha"})
        assert consumer.tenant_id == "tenant-alpha"  # VERBATIM


class TestGroupName:
    """The group is an isolation boundary — its identity is never invented."""

    def test_stated_tenant_scopes_group_verbatim(self):
        consumer = _consumer()
        consumer._set_user_context({"user_id": "u-1", "tenant_id": "tenant-alpha"})
        assert consumer._group_name("job_status") == "voyant_tenant-alpha_job_status"

    def test_blank_tenant_never_falls_back_to_a_shared_global_group(self):
        consumer = _consumer()
        consumer.tenant_id = ""
        with pytest.raises(ValueError, match=TENANT_REFUSAL):
            consumer._group_name("job_status")


class TestConnectionRefusal:
    """Close with the protocol's reason frame — never an invented scope."""

    @pytest.mark.asyncio
    async def test_query_token_with_blank_tenant_gets_reason_frame_and_close(self, monkeypatch):
        async def fake_auth(self, token: str):
            return {"user_id": "u-1", "tenant_id": ""}

        monkeypatch.setattr(VoyantConsumer, "_authenticate", fake_auth)
        communicator = WebsocketCommunicator(VoyantConsumer.as_asgi(), "/ws/events")
        communicator.scope["query_string"] = b"token=tok"
        accepted, _ = await communicator.connect()
        assert accepted is True
        frame = await communicator.receive_json_from(timeout=2)
        assert frame["type"] == "error"
        assert frame["message"] == TENANT_REFUSAL
        close = await communicator.receive_output(timeout=2)
        assert close["type"] == "websocket.close"
        assert close["code"] == 4001
        with suppress(Exception):
            await communicator.wait()

    @pytest.mark.asyncio
    async def test_message_auth_with_blank_tenant_gets_reason_frame_and_close(self, monkeypatch):
        async def fake_auth(self, token: str):
            return {"user_id": "u-1", "tenant_id": ""}

        monkeypatch.setattr(VoyantConsumer, "_authenticate", fake_auth)
        communicator = WebsocketCommunicator(VoyantConsumer.as_asgi(), "/ws/events")
        accepted, _ = await communicator.connect()
        assert accepted is True
        assert (await communicator.receive_json_from(timeout=2))["type"] == "auth_required"
        await communicator.send_json_to({"action": "auth", "token": "tok"})
        frame = await communicator.receive_json_from(timeout=2)
        assert frame == {"type": "error", "message": TENANT_REFUSAL}
        close = await communicator.receive_output(timeout=2)
        assert close["type"] == "websocket.close"
        assert close["code"] == 4001
        with suppress(Exception):
            await communicator.wait()

    @pytest.mark.asyncio
    async def test_stated_tenant_authenticates_verbatim(self, monkeypatch):
        async def fake_auth(self, token: str):
            return {"user_id": "u-1", "tenant_id": "tenant-alpha"}

        monkeypatch.setattr(VoyantConsumer, "_authenticate", fake_auth)
        communicator = WebsocketCommunicator(VoyantConsumer.as_asgi(), "/ws/events")
        accepted, _ = await communicator.connect()
        assert accepted is True
        assert (await communicator.receive_json_from(timeout=2))["type"] == "auth_required"
        await communicator.send_json_to({"action": "auth", "token": "tok"})
        frame = await communicator.receive_json_from(timeout=2)
        assert frame == {
            "type": "authenticated",
            "user_id": "u-1",
            "tenant_id": "tenant-alpha",  # VERBATIM
        }
        with suppress(Exception):
            await communicator.disconnect()
