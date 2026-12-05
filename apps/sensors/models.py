"""Sensor capture models: device registry, timeseries readings, ingest audit."""

from __future__ import annotations

from django.db import models

from apps.core.models import TenantModel, TimeStampedModel, UUIDModel


class SensorType(TimeStampedModel, UUIDModel):
    """
    Catalog entry describing a class of sensor measurement.

    Global reference data (not tenant-scoped): the metric catalog is shared
    across tenants and seeded by a data migration.
    """

    code = models.SlugField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Stable catalog code (e.g. 'soil_moisture')",
    )
    name = models.CharField(
        max_length=255,
        help_text="Human-readable name of the measurement",
    )
    metric_key = models.CharField(
        max_length=128,
        db_index=True,
        help_text="Canonical metric key used in reading values (e.g. 'soil_moisture')",
    )
    unit = models.CharField(
        max_length=32,
        help_text="Unit of measure (e.g. '%', 'degC', 'mm')",
    )
    description = models.TextField(
        blank=True,
        default="",
        help_text="Description of the measurement",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_sensor_type"
        verbose_name = "Sensor Type"
        verbose_name_plural = "Sensor Types"
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} ({self.unit})"


class Sensor(TenantModel, UUIDModel):
    """
    A physical device that reports one or more measurements.

    ``external_id`` is the device's hardware/EUI identifier and is the key
    used by the ingest endpoints. The device token is stored only as a hash
    (``auth_token_hash``); the plaintext token is returned exactly once at
    registration or rotation.
    """

    class Status(models.TextChoices):
        """Lifecycle status of the device."""

        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        CALIBRATING = "calibrating", "Calibrating"
        DECOMMISSIONED = "decommissioned", "Decommissioned"

    external_id = models.CharField(
        max_length=128,
        unique=True,
        db_index=True,
        help_text="Device hardware/EUI identifier",
    )
    name = models.CharField(
        max_length=255,
        help_text="Human-readable device name",
    )
    sensor_type = models.ForeignKey(
        SensorType,
        on_delete=models.PROTECT,
        related_name="sensors",
        help_text="Primary measurement type of the device",
    )
    unit = models.CharField(
        max_length=32,
        blank=True,
        default="",
        help_text="Unit of measure; defaults to the sensor type unit",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
        help_text="Lifecycle status of the device",
    )
    location_lat = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text="Latitude of the device (WGS84)",
    )
    location_lng = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
        help_text="Longitude of the device (WGS84)",
    )
    farm_ref = models.CharField(
        max_length=128,
        blank=True,
        default="",
        db_index=True,
        help_text="External SomaFood farm identifier (decoupled reference)",
    )
    section_ref = models.CharField(
        max_length=128,
        blank=True,
        default="",
        db_index=True,
        help_text="External SomaFood farm section identifier (decoupled reference)",
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Arbitrary device metadata (e.g. gateway webhook field mapping)",
    )
    auth_token_hash = models.CharField(
        max_length=255,
        help_text="Hash of the device ingest token; the plaintext token is never stored",
    )
    last_seen_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp of the last accepted reading push",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether the device is enabled for ingest",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_sensor"
        verbose_name = "Sensor"
        verbose_name_plural = "Sensors"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant_id", "farm_ref"]),
            models.Index(fields=["tenant_id", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.external_id} ({self.name})"


class SensorReading(TenantModel, UUIDModel):
    """
    A single metric measurement reported by a device (timeseries row).

    One row per metric: a device push carrying ``n`` metrics produces ``n``
    readings sharing the same ``ts``.
    """

    class Quality(models.TextChoices):
        """Data quality flag carried by the device or assigned at ingest."""

        OK = "ok", "Ok"
        SUSPECT = "suspect", "Suspect"
        BAD = "bad", "Bad"

    sensor = models.ForeignKey(
        Sensor,
        on_delete=models.CASCADE,
        related_name="readings",
        help_text="Device that reported the measurement",
    )
    ts = models.DateTimeField(
        db_index=True,
        help_text="Measurement timestamp (ISO 8601, UTC)",
    )
    metric = models.CharField(
        max_length=128,
        db_index=True,
        help_text="Metric key of the measurement (e.g. 'soil_moisture')",
    )
    value = models.FloatField(
        help_text="Measured value",
    )
    quality = models.CharField(
        max_length=16,
        choices=Quality.choices,
        default=Quality.OK,
        help_text="Data quality flag",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_sensor_reading"
        verbose_name = "Sensor Reading"
        verbose_name_plural = "Sensor Readings"
        ordering = ["-ts"]
        indexes = [
            models.Index(fields=["sensor", "ts"]),
            models.Index(fields=["ts"]),
        ]

    def __str__(self) -> str:
        return f"{self.sensor.external_id} {self.metric}={self.value} @ {self.ts.isoformat()}"


class SensorIngestEvent(TenantModel, UUIDModel):
    """
    Audit record of a reading push received from a device or gateway.
    """

    sensor = models.ForeignKey(
        Sensor,
        on_delete=models.CASCADE,
        related_name="ingest_events",
        help_text="Device the push was attributed to",
    )
    received_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Timestamp when the push was received",
    )
    payload = models.JSONField(
        default=dict,
        help_text="Normalized payload of the push (ts, values, quality)",
    )
    ip = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="Source IP address of the push",
    )

    class Meta:  # type: ignore[reportIncompatibleVariableOverride]
        db_table = "voyant_sensor_ingest_event"
        verbose_name = "Sensor Ingest Event"
        verbose_name_plural = "Sensor Ingest Events"
        ordering = ["-received_at"]
        indexes = [
            models.Index(fields=["sensor", "-received_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.sensor.external_id} @ {self.received_at.isoformat()}"
