# Voyant local cluster — resource budget plan (production-like, local limits)

Status: `applied` · Date: 2026-12-25 · Scope: the local Docker stack
(`infra/standalone`, project `voyant_cluster`, 33 services) on this computer.
Basis: measured host facts + measured container usage + compose `deploy.resources`
limits (VOY-ARCH-LAW-00: limits are real bounds, not decoration).

## 1. Measured facts (2026-12-25, before the change)

| Item | Measured value |
|---|---|
| Host CPU / RAM | Intel i9-9980HK · 16 logical CPUs (8 cores / 16 threads) · 64 GiB RAM |
| Host memory state (with Docker VM at 32 GiB) | ~60 GiB used · ~4 GiB unused (macOS under memory pressure) |
| Docker Desktop VM | 16 CPUs · 32 GiB RAM (`docker info`: `NCPU=16`, `MemTotal=33,914,404,864`) |
| Services | 33 total · 30 with a `deploy.resources.limits.memory` · 3 one-shot init jobs without limits |
| Sum of memory limits | **15.94 GiB** (sum of CPU limits 16.00 == all VM CPUs) |
| Sum of memory reservations | 3.67 GiB |
| Measured steady usage (all running containers) | ~7.6 GiB |

### 1.1 Problems found (services at or near their limit)

A service pinned at its cgroup limit gets OOM-killed or GC-thrashes. Measured
usage against the old limit:

| Service | Old limit | Measured | % of limit | Risk |
|---|---|---|---|---|
| voyant_trino | 768M | 757M | **99%** | JVM query engine — OOM on the next query |
| voyant_datahub_frontend | 512M | 497M | **97%** | Node server — killed under load |
| voyant_minio | 384M | 361M | **94%** | object storage drops |
| voyant_flink_taskmanager | 512M | 464M | **91%** | process pinned at 448m inside a 512m box |
| voyant_flink_jobmanager | 512M | 456M | **89%** | same |
| voyant_temporal | 384M | 330M | **86%** | workflow server restarts |
| voyant_datahub_gms | 1G | 831M | **81%** | heap pinned at Xmx512m + metaspace |
| voyant_searxng | 256M | 197M | 77% | search worker limited |
| voyant_kestra | 2G | 1.50G | 75% | new execution engine; boot peak nearly touched 2G |

Also: host memory was nearly full because the Docker VM held 32 GiB of the
64 GiB host while macOS + apps used the rest.

## 2. Budget rules (the plan)

1. **Limit = steady/burst peak + headroom.** Every limit must be at least
   1.4× the highest observed RSS (and at least the vendor's documented floor
   for that component). No service stays above ~75% of its limit at idle.
2. **Bounded JVM heap inside every limit.** A JVM container must pin its heap
   below the cgroup limit so the kernel never kills it: Kestra
   `MaxRAMPercentage=70` (1.75 GiB heap in 2.5 GiB); Flink process size 640m in
   768M; DataHub GMS `-Xmx768m` in 1536M; Elasticsearch `-Xmx256m` in 1G;
   Kafka `-Xmx512m` in 768M; Trino bounded by its 2G container limit.
3. **Sum of limits fits the Docker VM with reserve.** Total memory limits must
   stay ≤ Docker VM RAM − 15%. The VM is set to **24 GiB**, so the target is
   ≤ 21.4 GiB (actual sum is 21.19 GiB). One-shot init/upgrade jobs add about
   1.25 GiB for seconds at startup; still inside the VM.
4. **Leave the host room to breathe.** On a 64 GiB host, a 24 GiB VM leaves
   ~40 GiB for macOS + browsers + editors. CPUs: 12 vCPUs (leave 4 logical CPUs
   for the host).
5. **Do not lower production floors to fit.** Small idle services may be
   trimmed only where measured use is tiny (MQTT broker and bridge → 128M).
   Core data/identity/audit services keep or gain headroom.
6. **Production mapping.** These limits are the per-container floor for the
   local single-node profile. In a multi-node production cluster the same
   values apply per replica; capacity grows by replicas (api · worker · trino ·
   kafka) and dedicated database hosts, not by inflating one container.

## 3. Applied limits (compose `deploy.resources.limits.memory`)

| Service | Measured | Old limit | New limit | Reason |
|---|---|---|---|---|
| voyant_kestra | 1.50G | 2G | **2560M** | execution engine; 70% heap = 1.75G max, room for schedules |
| voyant_trino | 757M | 768M | **2G** | JVM query engine was at 99% — OOM on next query |
| voyant_datahub_gms | 831M | 1G | **1536M** | heap raised Xmx512m → 768m + metaspace headroom |
| voyant_datahub_frontend | 1017M | 512M | **1536M** | Node server stayed at 99% of 1G at idle even after the first raise |
| voyant_elasticsearch | 716M | 1G | 1G | 70% used; heap fixed at 256m |
| voyant_keycloak | 418M | 1G | 1G | identity provider floor kept |
| voyant_milvus | 389M | 1G | 1G | vector DB floor kept |
| voyant_api | — (crash loop: Vault keys) | 768M | **1G** | production-like headroom for Django + 510 routes |
| voyant_worker | — (crash loop: Vault keys) | 512M | **768M** | Temporal worker + activities |
| voyant_kafka | 517M | 768M | 768M | 67% used; heap 512m |
| voyant_browserless | 231M | 512M | **768M** | Chrome spikes above idle RSS |
| voyant_flink_jobmanager | 489M | 512M | **768M** | Flink process size 448m → 640m, metaspace 96m → 128m |
| voyant_flink_taskmanager | 485M | 512M | **768M** | Flink process size 448m → 640m |
| voyant_postgres | 181–229M | 512M | **1G** | hosts voyant · keycloak · temporal · datahub · kestra |
| voyant_minio | 233–361M | 384M | **512M** | was at 94% |
| voyant_temporal | 330M | 384M | **512M** | was at 86% |
| voyant_searxng | 111–197M | 256M | **384M** | search worker headroom |
| voyant_mqtt | 9M | 256M | **128M** | idle broker, trimmed |
| voyant_mqtt_bridge | 19M | 256M | **128M** | idle bridge, trimmed |
| voyant_redis | 39M | 256M | 256M | keep |
| voyant_vault | 276M | 256M | **384M** | measured 210–276 MiB (82% of 256M); raised under rule 1 |
| voyant_etcd | 84M | 256M | 256M | keep |
| voyant_flaresolverr | 94M | 256M | 256M | keep |
| voyant_cdc_capture | — (restart loop, pre-existing) | 256M | 256M | keep |
| voyant_windowed_aggregation | — (restart loop, pre-existing) | 256M | 256M | keep |
| voyant_spicedb | 101M | 192M | 192M | keep |
| voyant_dashboard | 19M | 128M | 128M | keep |
| voyant_temporal_ui | 46M | 128M | 128M | keep |
| voyant_datahub_elasticsearch_setup | one-shot | 256M | 256M | keep |
| voyant_datahub_upgrade | one-shot | 1G | 1G | keep |
| one-shot init jobs (minio · datahub postgres · kestra storage) | one-shot | no limit | no limit | short-lived; covered by VM reserve |

Totals after the change: **sum of memory limits 21.19 GiB** (was 15.94 GiB) ·
sum of CPU limits 16.00 (upper bounds, not reservations) · reservations 3.67 GiB.

## 4. Docker Desktop VM settings (manual step)

Docker Desktop settings are not editable from a repo script. Set them by hand:

1. Docker Desktop → Settings → Resources:
   - **Memory limit: 24 GB** (was 32 GB).
   - **CPUs: 12** (was 16).
   - **Swap: 2 GB**.
2. Apply & restart. Verify: `docker info --format 'CPUs={{.NCPU}} MemTotal={{.MemTotal}}'`
   should show `CPUs=12` and about `25,769,803,776` bytes (24 GiB).
3. The current limits (21.19 GiB) already fit both the old 32 GiB VM and the
   new 24 GiB VM, so the compose change is safe with or without step 1.

Why 24 GiB: the host has 64 GiB. With the VM at 32 GiB the host showed ~60 GiB
used and ~4 GiB free. At 24 GiB the host keeps ~40 GiB for macOS and desktop
apps, and the stack still has ~3 GiB of free VM memory at steady state.

## 5. Verification after applying

- `cd infra/standalone && docker compose config --quiet` — valid.
- `docker stats --no-stream` — no running service above ~75% of its limit at
  idle.
- Health: every service that was healthy before stays healthy. Known
  pre-existing restart loops are unchanged and not caused by limits:
  `voyant_api` / `voyant_worker` (Vault lacks declared secret keys),
  `voyant_cdc_capture`, `voyant_windowed_aggregation`.
- Measured after the change (idle): total container usage ≈ 8.5–9.5 GiB.
  Kestra 1.21 GiB / 2.5 GiB (48%) · Trino 749 MiB / 2 GiB (37%) ·
  DataHub GMS 754 MiB / 1.5 GiB (49%) · Flink JM/TM ~487 MiB / 768 MiB (63%) ·
  Postgres 181 MiB / 1 GiB (18%) · MinIO 233 MiB / 512 MiB (45%).
- `tests/kestra_adapter` 21 passed after Kestra was recreated with the 2.5 GiB
  limit.

## 6. Rollback

`git revert` the compose commit restores the old limits; then
`docker compose --profile datahub up -d` recreates the affected containers.
Docker Desktop memory/CPU changes are reverted in the same settings panel.

## 7. Risks and follow-ups

- DataHub frontend grew to ~1 GiB at idle; the new 1536M limit covers it, but if
  it climbs further the next step is capping the Node heap
  (`NODE_OPTIONS=--max-old-space-size=768`) rather than raising the limit again.
- The pre-existing api/worker crash loop (missing Vault secret keys) must be
  fixed separately; their new limits (1G / 768M) apply when they boot.
- These numbers are for this 64 GiB machine. On a smaller laptop lower the VM
  to 16 GiB and move the two DataHub services and Flink to an opt-in profile;
  on a multi-node cluster keep the per-service floors and scale by replicas.
