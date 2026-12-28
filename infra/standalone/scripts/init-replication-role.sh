#!/bin/sh
# Create the replication role used by streaming replicas.
# Password is sourced from the REPLICATION_PASSWORD env var (exported by the
# postgres container entrypoint from /run/secrets/replication_password).
set -e
if [ -n "${REPLICATION_PASSWORD:-}" ]; then
  PW=$(printf "%s" "${REPLICATION_PASSWORD}" | sed "s/'/''/g")
  psql -v ON_ERROR_STOP=1 \
       --username "${POSTGRES_USER}" \
       --dbname "${POSTGRES_DB}" \
       -c "DO \$\$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'replicator') THEN CREATE ROLE replicator WITH REPLICATION LOGIN PASSWORD '${PW}'; ELSE ALTER ROLE replicator WITH REPLICATION LOGIN PASSWORD '${PW}'; END IF; END \$\$;"
fi
