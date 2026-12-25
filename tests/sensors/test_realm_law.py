"""VOY-ARCH-LAW-00 §7 — no invented realms on sensor registration (gate class
``[tenant-fallback]``).

``register_sensor`` stamps the device's realm; the device and its readings are
read under :class:`~apps.core.models.RBACManager` realm scoping. A blank realm
would register a device invisible to every realm-scoped read and is REFUSED
with a named reason (``SensorValidationError``, the surface's own named
refusal type); a stated realm proceeds verbatim.
"""

from __future__ import annotations

import pytest

from apps.sensors.models import Sensor, SensorType
from apps.sensors.services import SensorValidationError, register_sensor

pytestmark = pytest.mark.django_db


@pytest.fixture()
def sensor_type(db) -> SensorType:
    return SensorType.objects.create(
        code="voy-realm-law",
        name="Realm law test",
        metric_key="voy_realm_law",
        unit="unit",
    )


def test_register_sensor_refuses_blank_realm_with_a_named_reason(sensor_type):
    with pytest.raises(SensorValidationError, match="realm identity required"):
        register_sensor(
            tenant_id="tenant-law",
            external_id="law-device-1",
            name="Law device",
            sensor_type=sensor_type.code,
        )
    assert Sensor.objects.count() == 0


def test_register_sensor_stated_realm_proceeds_verbatim(sensor_type):
    sensor, token = register_sensor(
        tenant_id="tenant-law",
        external_id="law-device-2",
        name="Law device",
        sensor_type=sensor_type.code,
        realm="realm-stated",
    )
    assert token
    assert sensor.realm == "realm-stated"
    assert Sensor.objects.get(pk=sensor.pk).realm == "realm-stated"
