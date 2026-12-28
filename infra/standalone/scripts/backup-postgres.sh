#!/usr/bin/env bash
set -euo pipefail

# Enterprise backup: dump all Voyant databases to MinIO staging bucket.
# Run from a container with psql/pg_dump + mc (minio client) available,
# or schedule via cron on the host.

STAMP=$(date -u +%Y%m%dT%H%M%SZ)
BACKUP_DIR="/tmp/voyant-backup-${STAMP}"
mkdir -p "$BACKUP_DIR"

PGHOST="${PGHOST:-voyant_postgres}"
PGPORT="${PGPORT:-5432}"
PGUSER="${PGUSER:-voyant}"
export PGPASSWORD="${PGPASSWORD:-$(cat /run/secrets/postgres_password 2>/dev/null)}"
export PGSSLMODE="${PGSSLMODE:-verify-full}"
export PGSSLROOTCERT="${PGSSLROOTCERT:-/run/secrets/internal_ca}"

for DB in voyant lakehouse keycloak datahub temporal kestra; do
  echo "Dumping $DB..."
  pg_dump -h "$PGHOST" -p "$PGPORT" -U "$PGUSER" -Fc -d "$DB" -f "$BACKUP_DIR/${DB}.dump" || echo "skip $DB (not present)"
done

echo "Backup written to $BACKUP_DIR"
echo "Upload to MinIO with: mc cp $BACKUP_DIR/* minio/staging/backups/$STAMP/"