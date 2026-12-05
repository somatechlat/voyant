"""Seed the shared sensor metric catalog.

Standard sensor metrics only (metric names and units); no application rates
or agronomy values are invented here.
"""

from django.db import migrations

CATALOG = [
    {
        "code": "soil_moisture",
        "name": "Soil Moisture",
        "metric_key": "soil_moisture",
        "unit": "%",
        "description": "Soil moisture content (volumetric or relative).",
    },
    {
        "code": "air_temperature",
        "name": "Air Temperature",
        "metric_key": "air_temperature",
        "unit": "degC",
        "description": "Air temperature.",
    },
    {
        "code": "air_humidity",
        "name": "Air Humidity",
        "metric_key": "air_humidity",
        "unit": "%",
        "description": "Relative air humidity.",
    },
    {
        "code": "soil_temperature",
        "name": "Soil Temperature",
        "metric_key": "soil_temperature",
        "unit": "degC",
        "description": "Soil temperature.",
    },
    {
        "code": "soil_ph",
        "name": "Soil pH",
        "metric_key": "soil_pH",
        "unit": "pH",
        "description": "Soil pH (acidity/alkalinity).",
    },
    {
        "code": "electrical_conductivity",
        "name": "Electrical Conductivity",
        "metric_key": "electrical_conductivity",
        "unit": "dS/m",
        "description": "Soil electrical conductivity.",
    },
    {
        "code": "rainfall",
        "name": "Rainfall",
        "metric_key": "rainfall",
        "unit": "mm",
        "description": "Rainfall accumulation.",
    },
    {
        "code": "wind_speed",
        "name": "Wind Speed",
        "metric_key": "wind_speed",
        "unit": "m/s",
        "description": "Wind speed.",
    },
    {
        "code": "light_intensity",
        "name": "Light Intensity",
        "metric_key": "light_intensity",
        "unit": "umol",
        "description": "Light intensity (photosynthetic photon flux).",
    },
    {
        "code": "leaf_wetness",
        "name": "Leaf Wetness",
        "metric_key": "leaf_wetness",
        "unit": "%",
        "description": "Leaf wetness.",
    },
]


def seed_sensor_types(apps, schema_editor):
    """Create the catalog entries (idempotent: existing codes are left as-is)."""
    SensorType = apps.get_model("sensors", "SensorType")
    for entry in CATALOG:
        SensorType.objects.get_or_create(code=entry["code"], defaults=entry)


def unseed_sensor_types(apps, schema_editor):
    """Remove the seeded catalog entries on rollback."""
    SensorType = apps.get_model("sensors", "SensorType")
    SensorType.objects.filter(code__in=[entry["code"] for entry in CATALOG]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("sensors", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_sensor_types, unseed_sensor_types),
    ]
