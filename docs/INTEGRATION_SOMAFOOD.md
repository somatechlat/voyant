# Voyant ↔ SomaFood Sensor Telemetry — Integration Contract

**Document ID:** VOYANT-INT-SOMAFOOD-1.0
**Version:** 1.0
**Date:** 2026-12-05
**Status:** Active
**Compliance:** ISO/IEC/IEEE 29148:2018 (requirements style)
**Audience:** SomaFood device/gateway engineers integrating farm sensors with Voyant

| Rev | Date | Author | Change |
|-----|------|--------|--------|
| 1.0 | 2026-12-05 | Voyant Data Platform | Initial contract: HTTP ingest, MQTT transport, analytics, feature store |

---

## 1. Purpose and Scope

This document is the **normative contract** for streaming SomaFood farm-sensor
telemetry into Voyant. It defines:

- the HTTP ingest API (device registration, reading push, bulk push, token rotation),
- the MQTT transport contract (topic, payload, bridge behavior),
- the read/query API SomaFood may use to verify data,
- the binding between SomaFood farm/section identifiers and Voyant sensors,
- the SensorReading data schema as stored and analyzed by Voyant.

Voyant implements this contract in `apps/sensors` (capture), with downstream
analytics in `apps/ingestion` (DuckDB) and feature serving in `apps/features`.
**SomaFood must implement the device/gateway side** described in §10.

Normative keywords: **MUST**, **MUST NOT**, **SHOULD**, **MAY** (RFC 2119).

### 1.1 Terminology

| Term | Meaning |
|------|---------|
| **Device** | A physical sensor/probe with one `external_id` and one device token |
| **Gateway** | A field collector that batches device readings and pushes over HTTP |
| **external_id** | Globally unique device hardware/EUI identifier (≤128 chars) |
| **device token** | Per-device bearer credential for ingest (prefix `vdt_`), shown once |
| **farm_ref / section_ref** | SomaFood's own farm and section identifiers (opaque strings to Voyant) |
| **metric** | Canonical measurement key, e.g. `soil_moisture` (snake_case, ≤128 chars) |
| **quality** | Data-quality flag: `ok`, `suspect`, or `bad` |

---

## 2. Base URL and Versioning

- Base URL: `https://<voyant-host>/v1` (all paths below are relative to it).
- The API is versioned at the path level (`/v1`). Breaking changes ship as `/v2`.
- Encoding: UTF-8. Content type: `application/json`.

---

## 3. Authentication and Authorization

| Operation | Credential | Header |
|-----------|-----------|--------|
| Register sensor, bulk push, token rotation, all reads | Service API key / user session (RBAC `write:sensors` or `read:*`) | Standard Voyant auth |
| Device push (`POST /sensors/{external_id}/readings`) | **Device token** (issued at registration/rotation) | `Authorization: Bearer <device_token>` |
| Gateway webhook (`POST /sensors/ingest/webhook`) | Service credential (`write:sensors`) | Standard Voyant auth |

Rules:

- The **plaintext device token is returned exactly once** (registration and
  rotation responses). Voyant stores only a PBKDF2 hash. If lost, the token
  MUST be rotated (§4.6) — Voyant cannot recover it.
- Device tokens begin with the prefix `vdt_`. The full token is URL-safe
  base64 and is used verbatim in the Bearer header.
- A push with a missing or wrong token is rejected `401`; unknown devices are
  rejected `404`. Voyant never accepts unauthenticated telemetry.

---

## 4. HTTP Endpoints

### 4.1 Register a sensor — `POST /sensors`

Provisions a device and issues its ingest token. Requires `write:sensors`.

**Request:**

```json
{
  "external_id": "eui-0004a30b001c0530",
  "name": "Farm 1 Section A soil probe 01",
  "sensor_type": "soil_moisture",
  "unit": "%",
  "location_lat": -2.1710,
  "location_lng": -79.9224,
  "farm_ref": "SF-FARM-001",
  "section_ref": "SF-SEC-A",
  "metadata": {"webhook_field_map": {"soilHumidity": "soil_moisture"}}
}
```

| Field | Required | Rules |
|-------|----------|-------|
| `external_id` | yes | 1–128 chars, globally unique |
| `name` | yes | 1–255 chars |
| `sensor_type` | yes | Code from the Voyant metric catalog (§6.1) |
| `unit` | no | Defaults to the catalog unit |
| `location_lat`, `location_lng` | no | WGS84 decimal degrees |
| `farm_ref` | yes | SomaFood farm identifier (opaque) |
| `section_ref` | yes | SomaFood section identifier (opaque) |
| `metadata` | no | Arbitrary JSON object; `webhook_field_map` is interpreted by the webhook path (§4.7) |

**Response `201`:**

```json
{
  "sensor": {
    "id": "0b1f7c2e-…",
    "external_id": "eui-0004a30b001c0530",
    "name": "Farm 1 Section A soil probe 01",
    "sensor_type": "soil_moisture",
    "unit": "%",
    "status": "active",
    "location_lat": -2.171,
    "location_lng": -79.9224,
    "farm_ref": "SF-FARM-001",
    "section_ref": "SF-SEC-A",
    "metadata": {},
    "last_seen_at": null,
    "is_active": true,
    "tenant_id": "default",
    "created_at": "2026-12-05T10:00:00+00:00"
  },
  "device_token": "vdt_<32-byte-url-safe-token>"
}
```

Errors: `409` duplicate `external_id`; `422` invalid input (unknown
`sensor_type`, empty fields). Error body: `{"detail": "…"}` (or structured
message + errors for validation failures).

### 4.2 Push readings (device) — `POST /sensors/{external_id}/readings`

The primary telemetry path. Authenticated with the device token only.

**Request:**

```json
{
  "ts": "2026-12-05T10:00:00Z",
  "values": {"soil_moisture": 41.2, "soil_temperature": 18.4},
  "quality": "ok"
}
```

| Field | Required | Rules |
|-------|----------|-------|
| `ts` | no | ISO-8601 timestamp (any offset; stored as UTC). Defaults to receipt time |
| `values` | yes | Non-empty object: metric key → number. One stored row per metric |
| `quality` | no | `ok` (default) \| `suspect` \| `bad` |

**Response `201`:**

```json
{
  "sensor": "eui-0004a30b001c0530",
  "count": 2,
  "stored": [
    {"metric": "soil_moisture", "value": 41.2, "ts": "2026-12-05T10:00:00Z", "quality": "ok"},
    {"metric": "soil_temperature", "value": 18.4, "ts": "2026-12-05T10:00:00Z", "quality": "ok"}
  ]
}
```

Errors: `401` missing/invalid device token; `404` unknown `external_id`;
`422` invalid payload (empty `values`, non-numeric value, bad `ts`, unknown
metric key). The client source IP is recorded with each push.

### 4.3 Bulk push (gateway) — `POST /sensors/readings:batch`

For fleet collectors. Requires `write:sensors` (service credential).

**Request:**

```json
{
  "readings": [
    {
      "external_id": "eui-0004a30b001c0530",
      "ts": "2026-12-05T10:00:00Z",
      "values": {"soil_moisture": 41.2},
      "quality": "ok"
    },
    {
      "external_id": "eui-0004a30b001c0531",
      "ts": "2026-12-05T10:00:05Z",
      "values": {"air_temperature": 21.5, "air_humidity": 78.0}
    }
  ]
}
```

**All-or-nothing:** every item is validated first; if any item is invalid the
whole batch is rejected with `422` and **nothing** is stored.

**Response `201`:**

```json
{
  "accepted": 2,
  "stored": 3,
  "results": [
    {
      "index": 0,
      "sensor": "eui-0004a30b001c0530",
      "count": 1,
      "stored": [{"metric": "soil_moisture", "value": 41.2, "ts": "2026-12-05T10:00:00Z", "quality": "ok"}]
    }
  ]
}
```

**Error `422`:**

```json
{
  "message": "Batch contains invalid readings; nothing was stored",
  "errors": [{"index": 1, "error": "No sensor registered with external_id='…'"}]
}
```

### 4.4 Read readings — `GET /sensors/{external_id}/readings`

Query window. Requires `read:*`. Newest first.

Query params: `from` (ISO-8601, inclusive), `to` (ISO-8601, inclusive),
`metric` (exact key), `limit` (default 100, max 10000).

```json
{
  "sensor": "eui-0004a30b001c0530",
  "count": 2,
  "readings": [
    {"ts": "2026-12-05T10:15:00Z", "metric": "soil_moisture", "value": 41.9, "quality": "ok"},
    {"ts": "2026-12-05T10:00:00Z", "metric": "soil_moisture", "value": 41.2, "quality": "ok"}
  ]
}
```

### 4.5 Latest readings — `GET /sensors/{external_id}/readings/latest`

Latest value per metric, newest measurement first. Requires `read:*`.

```json
{
  "sensor": "eui-0004a30b001c0530",
  "latest": [
    {"ts": "2026-12-05T10:15:00Z", "metric": "soil_moisture", "value": 41.9, "quality": "ok"},
    {"ts": "2026-12-05T10:00:00Z", "metric": "soil_temperature", "value": 18.4, "quality": "ok"}
  ]
}
```

### 4.6 Rotate device token — `POST /sensors/{external_id}/rotate-token`

Invalidates the current device token and issues a new one. Requires
`write:sensors`. The new plaintext token is returned **once**.

**Response `200`:**

```json
{
  "external_id": "eui-0004a30b001c0530",
  "device_token": "vdt_<new-32-byte-url-safe-token>"
}
```

Errors: `404` unknown device. After rotation, pushes with the old token are
rejected `401`. Rotate immediately if a token is exposed.

### 4.7 Gateway webhook (alternative HTTP path) — `POST /sensors/ingest/webhook`

Vendor-neutral gateway event mapping, for gateways that cannot sign per-device
pushes. Requires `write:sensors`.

```json
{
  "device_id": "eui-0004a30b001c0530",
  "ts": "2026-12-05T10:00:00Z",
  "values": {"soilHumidity": 41.2, "airTemp": 21.5},
  "quality": "ok"
}
```

`ts` defaults to receipt time. Field names are mapped to canonical metric keys
via the sensor's `metadata["webhook_field_map"]` (e.g.
`{"soilHumidity": "soil_moisture", "airTemp": "air_temperature"}`); unmapped
field names pass through unchanged and become the metric key. Unknown devices
are rejected `404`. Response shape = §4.2.

---

## 5. Error Model

All errors carry a `detail` (string) or structured body:

```json
{"detail": "Device authentication failed: invalid device token."}
```

| Status | Meaning |
|--------|---------|
| 401 | Missing/invalid device token |
| 403 | Service credential lacks required permission |
| 404 | Unknown `external_id` / `device_id` |
| 409 | Registration conflict (duplicate `external_id`) |
| 422 | Validation failure (with per-item `errors` for batches) |
| 5xx | Server fault — retry with backoff (idempotent per §6.3) |

---

## 6. Data Schema

### 6.1 Metric catalog (SensorType)

Voyant ships a metric catalog; `sensor_type` at registration MUST reference one
of its codes. Shipped codes include:

| code | metric_key | unit |
|------|-----------|------|
| `soil_moisture` | soil_moisture | % |
| `soil_temperature` | soil_temperature | °C |
| `air_temperature` | air_temperature | °C |
| `air_humidity` | air_humidity | % |
| `soil_ph` | soil_ph | pH |
| `electrical_conductivity` | electrical_conductivity | mS/cm |

Additional codes may be provisioned by Voyant operators on request.

### 6.2 SensorReading (stored timeseries row)

One row per (device, timestamp, metric) point.

| Column | Type | Notes |
|--------|------|-------|
| `sensor` | FK → Sensor | Owning device (`external_id` is the device key) |
| `ts` | datetime (UTC) | Measurement timestamp; supplied or receipt time |
| `metric` | varchar(128) | Canonical metric key (snake_case) |
| `value` | double | Numeric measurement |
| `quality` | varchar | `ok` \| `suspect` \| `bad` |
| (audit) | — | Client source IP and receipt metadata are recorded per push |

### 6.3 Idempotency and ordering

- Re-pushing the same `(external_id, ts, metric)` is safe at the HTTP layer for
  retries of a single push (last write wins per point).
- Downstream, Voyant's analytics export upserts on the natural key
  `(sensor_external_id, ts, metric)` — replays never duplicate rows.
- Events MAY arrive out of order; windows and rollups are computed on `ts`, not
  arrival time.

---

## 7. MQTT Transport

For devices/gateways that publish MQTT instead of HTTP. Voyant runs an MQTT →
HTTP bridge (`docker/mqtt_bridge/`) in front of the ingest API; the bridge
transports only — storage is owned by the HTTP ingest API (§4.2).

**Topic (devices MUST publish exactly this):**

```
voyant/sensors/<external_id>/telemetry
```

**Payload (JSON):**

```json
{
  "ts": 1764931200.5,
  "values": {"soil_moisture": 41.2, "air_temperature": 23.5},
  "quality": "ok"
}
```

| Field | Required | Rules |
|-------|----------|-------|
| `ts` | no | Epoch **seconds** (float ok) or ISO-8601 string; default: receipt time |
| `values` | yes | Non-empty object: metric → number |
| `quality` | no | `ok` \| `suspect` \| `bad` |

Delivery semantics:

- Publish with **QoS 1** (at-least-once); duplicates are tolerated per §6.3.
- The bridge validates the payload and forwards to
  `POST /v1/sensors/{external_id}/readings` with a per-device bearer token
  resolved from an operator-managed token map; unknown devices are rejected
  (fail closed) and never forwarded without credentials.
- Bridge→HTTP retries use exponential backoff; non-retryable 4xx responses are
  dropped with a structured log entry.

Broker endpoint and topic prefix are deployment-specific; Voyant operators
supply the broker host, port, and credentials (username/password or mTLS) to
SomaFood before commissioning.

---

## 8. farm_ref / section_ref Binding

SomaFood's agronomy hierarchy is bound to Voyant at **registration time** and
never inferred:

- `farm_ref` and `section_ref` are **required** registration fields. They are
  SomaFood's own identifiers; Voyant treats them as opaque strings and stores
  them verbatim on the Sensor record.
- Each device belongs to exactly one `(farm_ref, section_ref)` pair. Moving a
  device to another section is an operational change (re-register or update the
  sensor record); telemetry is never re-attributed retroactively.
- All Voyant analytics and feature points key on `external_id`; `farm_ref` /
  `section_ref` are carried on the sensor registry entry for grouping and
  reporting.
- SomaFood SHOULD keep `farm_ref`/`section_ref` stable; if SomaFood renames a
  farm/section, Voyant must be notified so the registry can be updated.

Example binding: `eui-0004a30b001c0530` → `SF-FARM-001` / `SF-SEC-A` (from §4.1).

---

## 9. Downstream Analytics (what Voyant does with the data)

For integration planning; not a SomaFood obligation.

- Readings are exported to the DuckDB analytics table `sensor_readings`
  (idempotent upsert on `(sensor_external_id, ts, metric)`) and queried through
  Voyant's ingestion API (`/v1/ingestion/readings/{sync,latest,stats,rollup}`).
- Readings can be mapped to ML feature points (feature group `sensor_readings`,
  entity key `sensor_external_id`, value = `{metric: value}`, computed at the
  reading timestamp) for point-in-time model serving.

---

## 10. What SomaFood MUST Implement

1. **Device provisioning calls** (or manual commissioning by Voyant operators):
   register each device with `external_id`, `sensor_type`, `farm_ref`,
   `section_ref` (§4.1); store the returned `device_token` in the device/gateway
   secret storage. Tokens are shown once — plan key management accordingly.
2. **Telemetry emission**, either:
   - direct HTTP push per device (§4.2) with `Authorization: Bearer <device_token>`, or
   - MQTT publish to `voyant/sensors/<external_id>/telemetry` (§7) with the
     documented JSON payload, or
   - gateway bulk push (§4.3) with a service credential.
3. **Timestamps**: send the measurement time in `ts` (ISO-8601 or epoch
   seconds per transport). If clocks drift > 60 s, send `ts` explicitly rather
   than relying on receipt time.
4. **Metric keys** matching the catalog (§6.1) — snake_case; gateway field
   renaming goes through `webhook_field_map` (§4.7) or happens on the gateway.
5. **Quality flags**: propagate device self-diagnostics as `ok`/`suspect`/`bad`.
6. **Retry policy**: retry 5xx and network failures with exponential backoff;
   do not retry 4xx (fix the payload/credentials instead). Duplicates are safe.
7. **Token rotation**: on demand or on suspected exposure, via
   `POST /sensors/{external_id}/rotate-token` (§4.6), then update the device.
8. **Commissioning checklist per device**: register → store token → send test
   push → verify via `GET /sensors/{external_id}/readings/latest` (§4.5) with a
   service credential.

---

## 11. curl Examples

Register a sensor (service credential):

```bash
curl -sS -X POST https://voyant.example.com/v1/sensors \
  -H "Authorization: Bearer $VOYANT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "external_id": "eui-0004a30b001c0530",
    "name": "Farm 1 Section A soil probe 01",
    "sensor_type": "soil_moisture",
    "farm_ref": "SF-FARM-001",
    "section_ref": "SF-SEC-A"
  }'
# → 201 {"sensor": {...}, "device_token": "vdt_..."}   # store the token NOW
```

Push a reading (device token):

```bash
curl -sS -X POST https://voyant.example.com/v1/sensors/eui-0004a30b001c0530/readings \
  -H "Authorization: Bearer $DEVICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"ts": "2026-12-05T10:00:00Z", "values": {"soil_moisture": 41.2}, "quality": "ok"}'
# → 201 {"sensor": "eui-0004a30b001c0530", "count": 1, "stored": [...]}
```

Bulk push (gateway, service credential):

```bash
curl -sS -X POST https://voyant.example.com/v1/sensors/readings:batch \
  -H "Authorization: Bearer $VOYANT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"readings": [
        {"external_id": "eui-0004a30b001c0530", "ts": "2026-12-05T10:00:00Z",
         "values": {"soil_moisture": 41.2}},
        {"external_id": "eui-0004a30b001c0531", "ts": "2026-12-05T10:00:05Z",
         "values": {"air_temperature": 21.5}}
      ]}'
```

Verify telemetry:

```bash
curl -sS "https://voyant.example.com/v1/sensors/eui-0004a30b001c0530/readings/latest" \
  -H "Authorization: Bearer $VOYANT_API_KEY"
```

Rotate a device token:

```bash
curl -sS -X POST https://voyant.example.com/v1/sensors/eui-0004a30b001c0530/rotate-token \
  -H "Authorization: Bearer $VOYANT_API_KEY"
# → 200 {"external_id": "...", "device_token": "vdt_..."}   # old token now invalid
```

---

## 12. Implementation Status

| Contract item | Voyant side | Status |
|---------------|-------------|--------|
| Sensor registry + device tokens (hash-only storage) | `apps/sensors` (models, auth, services) | Implemented |
| HTTP ingest (device push, bulk push) | `apps/sensors` (api_ingest) | Implemented |
| Read/query + token rotation | `apps/sensors` (api_read) | Implemented |
| Gateway webhook mapping | `apps/sensors` (webhook_in) | Implemented |
| MQTT → HTTP bridge | `docker/mqtt_bridge/` (+ Mosquitto broker) | Implemented |
| DuckDB analytics export + queries | `apps/ingestion` | Implemented |
| Feature-store mapping + point-in-time serving | `apps/features` | Implemented |

Revisions to this contract bump the version and are recorded in §Rev.
Questions and commissioning requests: Voyant data platform team.
