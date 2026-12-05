"""Integration tests: sensor readings -> FeatureValue points -> point-in-time serving.

Runs against the real test PostgreSQL database (no mocks). The reading values
are TEST-ONLY fabricated telemetry used as input; the assertions verify the
FeatureValue mapping semantics (entity_key_value = sensor external_id,
value = {metric: value}, computed_at = reading ts) and that the existing
point-in-time serving surface returns the right points.

Run: uv run pytest tests/integration/ -q
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from apps.features.models import Feature, FeatureGroup, FeatureValue
from apps.features.services import FeatureServeService, SensorFeatureService

pytestmark = pytest.mark.integration

SENSOR = "sf-farm1-secA-probe-01"
TENANT = "test-tenant-sensor-features"

T1 = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
T2 = datetime(2026, 12, 1, 1, 0, tzinfo=UTC)


@pytest.mark.django_db
class TestSensorFeatureMapping:
    """SensorFeatureService maps readings to real FeatureValue rows."""

    def test_reading_becomes_feature_value_points(self, skip_without_postgres):
        results = SensorFeatureService.record_reading(
            tenant_id=TENANT,
            sensor_external_id=SENSOR,
            ts=T1,
            values={"soil_moisture": 0.31, "soil_temperature": 18.4},
        )
        assert [r["status"] for r in results] == ["created", "created"]

        group = FeatureGroup.objects.get(name=SensorFeatureService.FEATURE_GROUP_NAME)
        assert group.entity_key == SensorFeatureService.ENTITY_KEY

        feature = Feature.objects.get(feature_group=group, name="soil_moisture")
        assert feature.data_type == Feature.DataType.FLOAT

        point = FeatureValue.objects.get(feature=feature, entity_key_value=SENSOR)
        assert point.value == {"soil_moisture": 0.31}
        assert point.computed_at == T1

    def test_mapping_is_idempotent_per_timestamp(self, skip_without_postgres):
        SensorFeatureService.record_reading(
            tenant_id=TENANT, sensor_external_id=SENSOR, ts=T1, values={"soil_moisture": 0.31}
        )
        again = SensorFeatureService.record_reading(
            tenant_id=TENANT, sensor_external_id=SENSOR, ts=T1, values={"soil_moisture": 0.31}
        )
        assert [r["status"] for r in again] == ["unchanged"]
        assert FeatureValue.objects.count() == 1

    def test_value_correction_updates_the_point(self, skip_without_postgres):
        SensorFeatureService.record_reading(
            tenant_id=TENANT, sensor_external_id=SENSOR, ts=T1, values={"soil_moisture": 0.31}
        )
        corrected = SensorFeatureService.record_reading(
            tenant_id=TENANT, sensor_external_id=SENSOR, ts=T1, values={"soil_moisture": 0.29}
        )
        assert [r["status"] for r in corrected] == ["updated"]
        assert FeatureValue.objects.count() == 1
        assert FeatureValue.objects.get().value == {"soil_moisture": 0.29}

    def test_record_readings_reports_real_counts(self, skip_without_postgres):
        result = SensorFeatureService.record_readings(
            [
                {
                    "sensor_external_id": SENSOR,
                    "ts": "2026-12-01T00:00:00Z",
                    "values": {"soil_moisture": 0.31},
                    "quality": "ok",  # carried by the sensors store, not features
                },
                {
                    "sensor_external_id": SENSOR,
                    "ts": "2026-12-01T01:00:00Z",
                    "values": {"soil_moisture": 0.50, "soil_temperature": 18.4},
                },
            ],
            tenant_id=TENANT,
        )
        assert result["readings_processed"] == 2
        assert result["points_created"] == 3
        assert result["points_updated"] == 0
        assert result["points_unchanged"] == 0

    def test_rejects_non_numeric_value(self, skip_without_postgres):
        with pytest.raises(ValueError, match="must be numeric"):
            SensorFeatureService.record_reading(
                tenant_id=TENANT,
                sensor_external_id=SENSOR,
                ts=T1,
                values={"soil_moisture": "wet"},
            )

    def test_rejects_empty_values(self, skip_without_postgres):
        with pytest.raises(ValueError, match="non-empty dict"):
            SensorFeatureService.record_reading(
                tenant_id=TENANT, sensor_external_id=SENSOR, ts=T1, values={}
            )


@pytest.mark.django_db
class TestPointInTimeServingOnSensorData:
    """Existing serving surface must serve sensor points point-in-time correctly."""

    @pytest.fixture(autouse=True)
    def seeded_points(self, skip_without_postgres):
        SensorFeatureService.record_reading(
            tenant_id=TENANT, sensor_external_id=SENSOR, ts=T1, values={"soil_moisture": 0.31}
        )
        SensorFeatureService.record_reading(
            tenant_id=TENANT, sensor_external_id=SENSOR, ts=T2, values={"soil_moisture": 0.50}
        )
        self.group = FeatureGroup.objects.get(
            name=SensorFeatureService.FEATURE_GROUP_NAME
        )

    def test_point_in_time_returns_value_as_of(self):
        at_t1 = FeatureServeService.serve_point_in_time(
            TENANT,
            SENSOR,
            datetime(2026, 12, 1, 0, 30, tzinfo=UTC),
            feature_group=self.group,
        )
        assert at_t1["features"]["soil_moisture"]["value"] == {"soil_moisture": 0.31}

        at_t2 = FeatureServeService.serve_point_in_time(
            TENANT,
            SENSOR,
            datetime(2026, 12, 1, 1, 30, tzinfo=UTC),
            feature_group=self.group,
        )
        assert at_t2["features"]["soil_moisture"]["value"] == {"soil_moisture": 0.50}

    def test_online_serving_returns_latest_point(self):
        result = FeatureServeService.serve_online(TENANT, SENSOR, self.group)
        assert result["entity_key_value"] == SENSOR
        assert result["features"]["soil_moisture"]["value"] == {"soil_moisture": 0.50}
