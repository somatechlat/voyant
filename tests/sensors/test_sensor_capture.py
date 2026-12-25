"""Integration tests for the sensor capture module.

Covers the full device lifecycle against the Django test database: type
catalog seeding, registration (token returned once, hash-only storage),
authenticated device pushes (plus 401 on bad tokens), bulk pushes with
all-or-nothing semantics, reading window queries, latest values per metric,
token rotation and the gateway webhook mapping.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
from django.test import Client

from apps.sensors.auth import verify_device_token
from apps.sensors.models import Sensor, SensorIngestEvent, SensorReading, SensorType
from apps.sensors.services import (
    SensorConflictError,
    SensorValidationError,
    register_sensor,
    store_reading,
)


@pytest.mark.django_db
class TestSensorCaptureApi:
    """End-to-end tests through the /v1/sensors HTTP surface."""

    @pytest.fixture(autouse=True)
    def setup_system(self):
        # Auth posture (VOY-ARCH-LAW-00): real RS256 identity through the real
        # validation gate (tests/auth_support.py) — the bare X-Tenant-ID
        # header-trust convention is gone. bind_context=False: the Django test
        # client runs RBACMiddleware and resolves the principal per request.
        from tests.auth_support import TokenSession, jwks_patched

        with jwks_patched():
            self.client = Client()
            self.tenant_id = "test-tenant-sensors"
            self.headers = TokenSession().headers(
                tenant=self.tenant_id, roles=("voyant-admin",), bind_context=False
            )
            yield

    def _register(self, external_id="eui-test-0001", **overrides):
        payload = {
            "external_id": external_id,
            "name": "Field probe 1",
            "sensor_type": "soil_moisture",
            "location_lat": -2.172249,
            "location_lng": -79.922656,
            "farm_ref": "farm-42",
            "section_ref": "section-7",
            "metadata": {"webhook_field_map": {"soilHumidity": "soil_moisture"}},
        }
        payload.update(overrides)
        return self.client.post(
            "/v1/sensors",
            data=json.dumps(payload),
            content_type="application/json",
            headers=self.headers,
        )

    def _push(self, external_id, token, values, ts=None, quality="ok"):
        # Device pushes exercise the DECLARED device-auth seam end-to-end
        # (lane P0-E2): the full Django stack, the real device-hash check
        # (apps/sensors/auth.authenticate_device via require_device_identity)
        # and the authenticated device's own tenant claim. The JWT gate never
        # sees this route (apps/core/security/route_auth.py) and no fallback
        # chain exists — the seam is pinned in
        # tests/security/test_no_dev_bypass.py::TestDeviceTokenHeaderSeam.
        body = {"values": values, "quality": quality}
        if ts is not None:
            body["ts"] = ts
        return self.client.post(
            f"/v1/sensors/{external_id}/readings",
            data=json.dumps(body),
            content_type="application/json",
            headers={"Authorization": f"Bearer {token}"},
        )

    # ── Catalog ─────────────────────────────────────────────────────────────

    def test_sensor_type_catalog_seeded(self):
        assert SensorType.objects.count() == 10
        soil_moisture = SensorType.objects.get(code="soil_moisture")
        assert soil_moisture.metric_key == "soil_moisture"
        assert soil_moisture.unit == "%"
        soil_ph = SensorType.objects.get(code="soil_ph")
        assert soil_ph.metric_key == "soil_pH"
        assert soil_ph.unit == "pH"
        assert SensorType.objects.get(code="rainfall").unit == "mm"
        assert SensorType.objects.get(code="wind_speed").unit == "m/s"

    # ── Registration ────────────────────────────────────────────────────────

    def test_register_sensor_returns_token_once(self):
        resp = self._register()
        assert resp.status_code == 201
        body = resp.json()
        token = body["device_token"]
        assert token.startswith("vdt_")

        sensor_out = body["sensor"]
        assert sensor_out["external_id"] == "eui-test-0001"
        assert sensor_out["sensor_type"] == "soil_moisture"
        assert sensor_out["unit"] == "%"  # defaults to the sensor type unit
        assert sensor_out["status"] == "active"
        assert sensor_out["farm_ref"] == "farm-42"
        assert sensor_out["section_ref"] == "section-7"
        assert sensor_out["tenant_id"] == self.tenant_id

        sensor = Sensor.objects.get(external_id="eui-test-0001")
        assert sensor.auth_token_hash != token  # plaintext is never stored
        assert verify_device_token(token, sensor.auth_token_hash)
        assert not verify_device_token("vdt_wrong", sensor.auth_token_hash)

    def test_register_duplicate_external_id_conflicts(self):
        assert self._register().status_code == 201
        resp = self._register()
        assert resp.status_code == 409

    def test_register_unknown_sensor_type_rejected(self):
        resp = self._register(sensor_type="flux_capacitor")
        assert resp.status_code == 422

    def test_register_invalid_coordinates_rejected(self):
        assert self._register(location_lat=91.0).status_code == 422
        assert self._register(location_lng=-200.0).status_code == 422

    # ── Device push ─────────────────────────────────────────────────────────

    def test_push_readings_stores_rows_and_last_seen(self):
        token = self._register().json()["device_token"]
        resp = self._push(
            "eui-test-0001",
            token,
            {"soil_moisture": 42.1, "air_temperature": 21.5},
            ts="2026-12-05T10:00:00Z",
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["sensor"] == "eui-test-0001"
        assert body["count"] == 2
        metrics = {row["metric"]: row["value"] for row in body["stored"]}
        assert metrics == {"soil_moisture": 42.1, "air_temperature": 21.5}

        assert SensorReading.objects.filter(sensor__external_id="eui-test-0001").count() == 2
        reading = SensorReading.objects.get(metric="soil_moisture")
        assert reading.value == 42.1
        assert reading.quality == "ok"
        assert reading.ts.isoformat() == "2026-12-05T10:00:00+00:00"

        sensor = Sensor.objects.get(external_id="eui-test-0001")
        assert sensor.last_seen_at is not None

        event = SensorIngestEvent.objects.get(sensor=sensor)
        assert event.payload["values"] == {"soil_moisture": 42.1, "air_temperature": 21.5}
        assert event.payload["quality"] == "ok"
        assert event.ip == "127.0.0.1"

    def test_push_readings_bad_token_rejected(self):
        token = self._register().json()["device_token"]
        assert token != "vdt_not-the-token"
        resp = self._push("eui-test-0001", "vdt_not-the-token", {"soil_moisture": 1.0})
        assert resp.status_code == 401
        assert "Device authentication failed" in resp.json()["detail"]
        assert SensorReading.objects.count() == 0

    def test_push_readings_missing_token_rejected(self):
        self._register()
        resp = self.client.post(
            "/v1/sensors/eui-test-0001/readings",
            data=json.dumps({"values": {"soil_moisture": 1.0}}),
            content_type="application/json",
        )
        assert resp.status_code == 401
        assert "Device authentication required" in resp.json()["detail"]

    def test_push_readings_unknown_sensor_rejected(self):
        token = self._register().json()["device_token"]
        resp = self._push("eui-does-not-exist", token, {"soil_moisture": 1.0})
        assert resp.status_code == 404

    def test_push_readings_invalid_payload_rejected(self):
        token = self._register().json()["device_token"]
        assert self._push("eui-test-0001", token, {}).status_code == 422
        assert (
            self._push("eui-test-0001", token, {"soil_moisture": 1.0}, quality="meh").status_code
            == 422
        )
        assert SensorReading.objects.count() == 0

    # ── Bulk push ───────────────────────────────────────────────────────────

    def test_batch_push_stores_all_readings(self):
        self._register()
        self._register(external_id="eui-test-0002", sensor_type="air_temperature")
        resp = self.client.post(
            "/v1/sensors/readings:batch",
            data=json.dumps(
                {
                    "readings": [
                        {
                            "external_id": "eui-test-0001",
                            "ts": "2026-12-05T10:00:00Z",
                            "values": {"soil_moisture": 41.0},
                        },
                        {
                            "external_id": "eui-test-0002",
                            "ts": "2026-12-05T10:01:00Z",
                            "values": {"air_temperature": 21.0, "air_humidity": 60.0},
                            "quality": "suspect",
                        },
                    ]
                }
            ),
            content_type="application/json",
            headers=self.headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["accepted"] == 2
        assert body["stored"] == 3
        assert SensorReading.objects.count() == 3
        assert (
            SensorReading.objects.get(
                sensor__external_id="eui-test-0002", metric="air_humidity"
            ).quality
            == "suspect"
        )

    def test_batch_push_is_all_or_nothing(self):
        self._register()
        resp = self.client.post(
            "/v1/sensors/readings:batch",
            data=json.dumps(
                {
                    "readings": [
                        {
                            "external_id": "eui-test-0001",
                            "values": {"soil_moisture": 41.0},
                        },
                        {
                            "external_id": "eui-unknown-device",
                            "values": {"soil_moisture": 1.0},
                        },
                    ]
                }
            ),
            content_type="application/json",
            headers=self.headers,
        )
        assert resp.status_code == 422
        body = resp.json()
        assert body["errors"] == [
            {
                "index": 1,
                "external_id": "eui-unknown-device",
                "error": "unknown sensor",
            }
        ]
        assert SensorReading.objects.count() == 0  # the valid item was rolled back

    # ── Queries ─────────────────────────────────────────────────────────────

    def _push_three_readings(self, token):
        for ts, values in [
            ("2026-12-01T00:00:00Z", {"soil_moisture": 10.0}),
            ("2026-12-02T00:00:00Z", {"soil_moisture": 20.0, "air_temperature": 19.0}),
            ("2026-12-03T00:00:00Z", {"soil_moisture": 30.0, "air_temperature": 22.0}),
        ]:
            assert self._push("eui-test-0001", token, values, ts=ts).status_code == 201

    def test_query_reading_window(self):
        token = self._register().json()["device_token"]
        self._push_three_readings(token)

        resp = self.client.get(
            "/v1/sensors/eui-test-0001/readings",
            {"from": "2026-12-02T00:00:00Z", "to": "2026-12-03T00:00:00Z"},
            headers=self.headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["sensor"] == "eui-test-0001"
        assert body["count"] == 4  # the 12-02 and 12-03 pushes (two metrics each)
        assert [row["ts"] for row in body["readings"]] == sorted(
            [row["ts"] for row in body["readings"]], reverse=True
        )  # newest first

        resp = self.client.get(
            "/v1/sensors/eui-test-0001/readings",
            {"metric": "soil_moisture", "limit": 2},
            headers=self.headers,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["count"] == 2
        assert [row["value"] for row in body["readings"]] == [30.0, 20.0]

    def test_query_reading_window_validates_limit(self):
        self._register()
        resp = self.client.get(
            "/v1/sensors/eui-test-0001/readings", {"limit": 0}, headers=self.headers
        )
        assert resp.status_code == 422

    def test_latest_readings_per_metric(self):
        token = self._register().json()["device_token"]
        self._push_three_readings(token)
        resp = self.client.get("/v1/sensors/eui-test-0001/readings/latest", headers=self.headers)
        assert resp.status_code == 200
        body = resp.json()
        latest = {row["metric"]: row["value"] for row in body["latest"]}
        assert latest == {"soil_moisture": 30.0, "air_temperature": 22.0}

    def test_sensor_detail_includes_last_seen(self):
        token = self._register().json()["device_token"]
        self._push("eui-test-0001", token, {"soil_moisture": 42.1}, ts="2026-12-05T10:00:00Z")
        resp = self.client.get("/v1/sensors/eui-test-0001", headers=self.headers)
        assert resp.status_code == 200
        body = resp.json()
        assert body["last_seen_at"] is not None
        assert body["metadata"] == {"webhook_field_map": {"soilHumidity": "soil_moisture"}}

    def test_sensor_detail_unknown_sensor_404(self):
        resp = self.client.get("/v1/sensors/eui-nope", headers=self.headers)
        assert resp.status_code == 404

    def test_list_sensors_with_filters(self):
        self._register()
        self._register(
            external_id="eui-test-0002",
            sensor_type="air_temperature",
            farm_ref="farm-77",
            section_ref="section-9",
        )
        assert len(self.client.get("/v1/sensors", headers=self.headers).json()) == 2
        resp = self.client.get("/v1/sensors", {"farm_ref": "farm-77"}, headers=self.headers)
        assert [s["external_id"] for s in resp.json()] == ["eui-test-0002"]
        resp = self.client.get(
            "/v1/sensors", {"sensor_type": "air_temperature"}, headers=self.headers
        )
        assert [s["external_id"] for s in resp.json()] == ["eui-test-0002"]
        resp = self.client.get(
            "/v1/sensors",
            {"section_ref": "section-7", "status": "active"},
            headers=self.headers,
        )
        assert [s["external_id"] for s in resp.json()] == ["eui-test-0001"]
        resp = self.client.get("/v1/sensors", {"status": "decommissioned"}, headers=self.headers)
        assert resp.json() == []

    # ── Token rotation ──────────────────────────────────────────────────────

    def test_rotate_token_invalidates_old_token(self):
        old_token = self._register().json()["device_token"]
        resp = self.client.post("/v1/sensors/eui-test-0001/rotate-token", headers=self.headers)
        assert resp.status_code == 200
        new_token = resp.json()["device_token"]
        assert new_token != old_token
        assert resp.json()["external_id"] == "eui-test-0001"

        assert self._push("eui-test-0001", old_token, {"soil_moisture": 1.0}).status_code == 401
        assert self._push("eui-test-0001", new_token, {"soil_moisture": 1.0}).status_code == 201

        sensor = Sensor.objects.get(external_id="eui-test-0001")
        assert verify_device_token(new_token, sensor.auth_token_hash)
        assert not verify_device_token(old_token, sensor.auth_token_hash)

    # ── Gateway webhook ─────────────────────────────────────────────────────

    def test_webhook_ingest_maps_gateway_fields(self):
        self._register()  # metadata carries webhook_field_map
        resp = self.client.post(
            "/v1/sensors/ingest/webhook",
            data=json.dumps(
                {
                    "device_id": "eui-test-0001",
                    "ts": "2026-12-05T09:00:00Z",
                    "values": {"soilHumidity": 55.5, "windSpeed": 2.2},
                    "quality": "ok",
                }
            ),
            content_type="application/json",
            headers=self.headers,
        )
        assert resp.status_code == 201
        body = resp.json()
        metrics = {row["metric"]: row["value"] for row in body["stored"]}
        # soilHumidity is mapped via metadata; windSpeed passes through unchanged.
        assert metrics == {"soil_moisture": 55.5, "windSpeed": 2.2}

    def test_webhook_ingest_unknown_device_404(self):
        resp = self.client.post(
            "/v1/sensors/ingest/webhook",
            data=json.dumps({"device_id": "eui-ghost", "values": {"x": 1.0}}),
            content_type="application/json",
            headers=self.headers,
        )
        assert resp.status_code == 404


@pytest.mark.django_db
class TestSensorServices:
    """Direct tests of the write path in apps.sensors.services."""

    def _register_service(self, external_id="eui-svc-0001"):
        return register_sensor(
            tenant_id="test-tenant-services",
            external_id=external_id,
            name="Service probe",
            sensor_type="soil_moisture",
            # Stated test data — the identity law (P0-F): the service refuses
            # to register a device into an unclaimed realm; a realm is never
            # invented. Mirrors the lead's test_decision_verdict.py convention.
            realm="default",
        )

    def test_store_reading_updates_last_seen_and_records_event(self):
        sensor, _token = self._register_service()
        assert sensor.last_seen_at is None

        readings = store_reading(
            sensor=sensor,
            ts=datetime(2026, 12, 5, 10, 0, tzinfo=UTC),
            values={"soil_moisture": 42.1, "air_temperature": 21.5},
            quality="suspect",
            source_ip="10.0.0.7",
        )
        assert len(readings) == 2
        assert {reading.metric for reading in readings} == {"soil_moisture", "air_temperature"}

        sensor.refresh_from_db()
        assert sensor.last_seen_at is not None

        event = SensorIngestEvent.objects.get(sensor=sensor)
        assert event.ip == "10.0.0.7"
        assert event.payload["quality"] == "suspect"
        assert event.payload["values"] == {"soil_moisture": 42.1, "air_temperature": 21.5}

    def test_store_reading_treats_naive_ts_as_utc(self):
        sensor, _token = self._register_service()
        readings = store_reading(
            sensor=sensor,
            ts=datetime(2026, 12, 5, 10, 0),
            values={"soil_moisture": 1.0},
        )
        assert readings[0].ts.isoformat() == "2026-12-05T10:00:00+00:00"

    def test_store_reading_rejects_invalid_input(self):
        sensor, _token = self._register_service()
        now = datetime.now(tz=UTC)
        with pytest.raises(SensorValidationError):
            store_reading(sensor=sensor, ts=now, values={})
        with pytest.raises(SensorValidationError):
            store_reading(
                sensor=sensor,
                ts=now,
                values={"soil_moisture": 1.0},
                quality="invalid",
            )
        with pytest.raises(SensorValidationError):
            store_reading(
                sensor=sensor,
                ts=now,
                values={"soil_moisture": float("nan")},
            )
        with pytest.raises(SensorValidationError):
            store_reading(
                sensor=sensor,
                ts=now,
                values={"soil_moisture": "wet"},
            )
        assert SensorReading.objects.count() == 0

    def test_register_sensor_service_validation(self):
        _sensor, token = self._register_service()
        assert token.startswith("vdt_")

        with pytest.raises(SensorConflictError):
            self._register_service()
        with pytest.raises(SensorValidationError):
            register_sensor(
                tenant_id="test-tenant-services",
                external_id="eui-svc-0002",
                name="Unknown type probe",
                sensor_type="not_a_type",
                realm="default",
            )
