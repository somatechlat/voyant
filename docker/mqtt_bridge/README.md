# Voyant MQTT → HTTP Sensor Ingest Bridge

Real MQTT→HTTP transport for farm-sensor telemetry. Sensors publish MQTT
messages; this service validates them and forwards them to the Voyant HTTP
sensor ingest API. The bridge TRANSPORTS data only — storage is owned by the
ingest API (`apps/sensors`), it does not write to any database itself.

Services involved (see `infra/standalone/docker-compose.yml`):

| Service              | Role                                             |
| -------------------- | ------------------------------------------------ |
| `voyant_mqtt`        | Eclipse Mosquitto 2 broker (port 1883)           |
| `voyant_mqtt_bridge` | This bridge: MQTT subscribe → HTTP POST forward  |

## 1. Topic + payload contract (devices must publish this)

**Topic:**

```
voyant/sensors/<external_id>/telemetry
```

`external_id` is the sensor's registered external identifier (it appears in the
ingest URL). The pattern is configurable via `VOYANT_MQTT_TOPIC_REGEX`; the
default regex captures the `external_id` group.

**Payload (JSON):**

```json
{
  "ts": 1764931200.5,
  "values": {"soil_moisture": 41.2, "air_temp": 23.5},
  "quality": "ok"
}
```

| Field      | Required | Rules                                                                      |
| ---------- | -------- | -------------------------------------------------------------------------- |
| `ts`       | yes      | Epoch **seconds** (fractional allowed) or ISO-8601 string.                  |
| `values`   | yes      | Non-empty object of `metric_name -> number`. Strings/booleans are rejected. |
| `quality`  | no       | Free-form string (e.g. `"ok"`, `"degraded"`). Forwarded untouched.          |

Validation is intentionally strict: messages that do not satisfy the contract
are **not** forwarded (structured `message_rejected` log with the reason).
Unknown top-level fields are preserved and forwarded as-is.

MQTT QoS 1 with a persistent session (`clean_session=false`) is used, so the
broker queues telemetry while the bridge is down.

## 2. How the bridge forwards (endpoint + auth)

For each accepted message the bridge sends:

```
POST {VOYANT_INGEST_BASE_URL}/v1/sensors/{external_id}/readings
Authorization: Bearer <device token for external_id>
Content-Type: application/json

{"ts": ..., "values": {...}, "quality": ...}   # the validated payload, unchanged
```

Device bearer tokens are **not** embedded in code or images. They are loaded
from a JSON mapping `{"<external_id>": "<token>"}`:

- `VOYANT_DEVICE_TOKENS_FILE` — path to the JSON file
  (default `/run/secrets/mqtt_bridge_device_tokens`, a Docker secret),
  or inline `VOYANT_DEVICE_TOKENS` for development.
- `VOYANT_DEFAULT_DEVICE_TOKEN` — optional fallback token.

**Fail-closed:** a message from a device without a configured token is rejected
(`no_device_token_configured`), never forwarded unauthenticated.

Delivery: transport errors / `429` / `5xx` are retried with exponential
backoff (`VOYANT_INGEST_MAX_ATTEMPTS`, base `VOYANT_INGEST_BACKOFF_BASE_SECONDS`,
capped at `VOYANT_INGEST_BACKOFF_MAX_SECONDS`). Other `4xx` responses are
permanent failures and dropped with a structured log. Messages that exhaust
retries are logged as `dead_letter` events including the full payload.

Optional Kafka mirror (feeds windowed aggregation /
`python -m apps.streaming.windowed_job`): when
`VOYANT_BRIDGE_KAFKA_BOOTSTRAP_SERVERS` is set, every accepted reading is also
produced to `VOYANT_BRIDGE_KAFKA_TOPIC` (default `voyant.sensor.readings`) as
`{"external_id": ..., "ts": ..., "values": {...}, "quality": ...}`.

## 3. Environment reference

| Variable                                | Default                                    |
| --------------------------------------- | ------------------------------------------ |
| `VOYANT_MQTT_HOST`                      | `voyant_mqtt`                              |
| `VOYANT_MQTT_PORT`                      | `1883`                                     |
| `VOYANT_MQTT_USERNAME`                  | `voyant-device`                            |
| `VOYANT_MQTT_PASSWORD_FILE`             | `/run/secrets/mqtt_password`               |
| `VOYANT_MQTT_CLIENT_ID`                 | `voyant-mqtt-bridge`                       |
| `VOYANT_MQTT_SUBSCRIBE_TOPICS`          | `voyant/sensors/+/telemetry` (CSV)         |
| `VOYANT_MQTT_TOPIC_REGEX`               | `^voyant/sensors/(?P<external_id>[^/]+)/telemetry$` |
| `VOYANT_MQTT_QOS`                       | `1`                                        |
| `VOYANT_INGEST_BASE_URL`                | `http://voyant_api:8000`                   |
| `VOYANT_INGEST_ENDPOINT_TEMPLATE`       | `/v1/sensors/{external_id}/readings`       |
| `VOYANT_INGEST_TIMEOUT_SECONDS`         | `10`                                       |
| `VOYANT_INGEST_MAX_ATTEMPTS`            | `5`                                        |
| `VOYANT_INGEST_BACKOFF_BASE_SECONDS`    | `0.5`                                      |
| `VOYANT_INGEST_BACKOFF_MAX_SECONDS`     | `30`                                       |
| `VOYANT_DEVICE_TOKENS_FILE`             | `/run/secrets/mqtt_bridge_device_tokens`   |
| `VOYANT_DEFAULT_DEVICE_TOKEN`           | *(empty — none)*                           |
| `VOYANT_BRIDGE_MAX_PAYLOAD_BYTES`       | `65536`                                    |
| `VOYANT_BRIDGE_QUEUE_SIZE`              | `1000`                                     |
| `VOYANT_BRIDGE_HEALTH_FILE`             | `/tmp/voyant_mqtt_bridge_health`           |
| `VOYANT_BRIDGE_HEALTH_MAX_AGE_SECONDS`  | `30`                                       |
| `VOYANT_BRIDGE_KAFKA_BOOTSTRAP_SERVERS` | *(empty — mirror disabled)*                |
| `VOYANT_BRIDGE_KAFKA_TOPIC`             | `voyant.sensor.readings`                   |
| `LOG_LEVEL`                             | `INFO`                                     |

## 4. Running

```bash
cd infra/standalone
./scripts/bootstrap-env.sh      # generates the mqtt_password + token file secrets
docker compose up -d voyant_mqtt voyant_mqtt_bridge
```

Provision device tokens into `infra/standalone/secrets/mqtt_bridge_device_tokens`
(JSON mapping) before devices publish. Publish a test reading:

```bash
mosquitto_pub -h localhost -p 45183 -u voyant-device -P "<mqtt_password>" \
  -t voyant/sensors/greenhouse-01/telemetry \
  -m '{"ts": 1764931200.5, "values": {"soil_moisture": 41.2}, "quality": "ok"}'
```

Health: `python /app/bridge.py --healthcheck` (used by Docker HEALTHCHECK).
Logs are structured (`<event> {json}`) with events: `mqtt_connected`,
`message_rejected`, `forward_retry`, `forward_rejected`, `dead_letter`,
`bridge_stopped`.
