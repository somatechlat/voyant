#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Internal PKI for the Voyant standalone Docker stack
# =============================================================================
# Generates the private CA, per-service server certificates and client
# PKCS12 keystores used to encrypt every broker/datastore hop between
# containers (Kafka mTLS, Postgres TLS, Redis TLS, MinIO TLS, etcd mTLS).
#
# Output:  ../secrets/tls/ and ../secrets/tls/passwords/ (the secrets store,
#          which is gitignored — nothing here is ever committed).
# Idempotent: existing key/cert/password files are kept and never rotated,
# so previously issued material keeps working across bootstrap runs.
#
# Nothing generated here is inlined into compose files or .env: compose
# mounts these files as Docker secrets and entrypoints read passwords with
# the `$(cat /run/secrets/...)` *_FILE pattern.
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STANDALONE_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
TLS_DIR="$STANDALONE_DIR/secrets/tls"

if ! command -v openssl >/dev/null 2>&1; then
  echo "openssl is required" >&2
  exit 1
fi

mkdir -p "$TLS_DIR"/ca \
         "$TLS_DIR"/passwords \
         "$TLS_DIR"/kafka \
         "$TLS_DIR"/kafka-admin \
         "$TLS_DIR"/datahub-kafka \
         "$TLS_DIR"/app-kafka \
         "$TLS_DIR"/postgres \
         "$TLS_DIR"/redis \
         "$TLS_DIR"/minio \
         "$TLS_DIR"/etcd \
         "$TLS_DIR"/milvus \
         "$TLS_DIR"/elasticsearch \
         "$TLS_DIR"/spicedb

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

# ---------------------------------------------------------------------------
# write_once <file> <value>: write only if missing/empty (write-once secret
# semantics, same contract as bootstrap-env.sh's write_secret).
# ---------------------------------------------------------------------------
write_once() {
  local file="$1" value="$2"
  if [ ! -s "$file" ]; then
    printf '%s' "$value" > "$file"
    chmod 600 "$file"
  fi
}

rand_b64_urlsafe() {
  openssl rand -base64 48 | tr -d '\n=' | tr '/+' 'ab' | cut -c1-48
}

# password_for <name>: prints the stored password for a keystore/truststore,
# creating it on first use. One password per store (also used as the private
# key password — the store file and its password are both secret material).
password_for() {
  local file="$TLS_DIR/passwords/$1.password"
  if [ ! -s "$file" ]; then
    write_once "$file" "$(rand_b64_urlsafe)"
  fi
  cat "$file"
}

# ---------------------------------------------------------------------------
# Internal CA (10 years). RSA-4096, pathlen 0.
# ---------------------------------------------------------------------------
ensure_ca() {
  if [ -s "$TLS_DIR/ca/ca.crt" ] && [ -s "$TLS_DIR/ca/ca.key" ]; then
    echo "Exists:    tls/ca"
    return
  fi
  cat > "$TMP_DIR/ca.cnf" <<'EOF'
[req]
distinguished_name = dn
prompt = no
x509_extensions = v3_ca
[dn]
CN = Voyant Standalone Internal CA
[v3_ca]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
EOF
  openssl req -x509 -new -newkey rsa:4096 -nodes -sha256 -days 3650 \
    -config "$TMP_DIR/ca.cnf" \
    -keyout "$TLS_DIR/ca/ca.key" \
    -out "$TLS_DIR/ca/ca.crt"
  chmod 600 "$TLS_DIR/ca/ca.key"
  echo "Generated: tls/ca"
}

# ---------------------------------------------------------------------------
# Shared truststore (PKCS12 with the internal CA certificate). Used by the
# Kafka broker (mTLS client verification), JVM clients and any other consumer
# that wants a truststore instead of the PEM CA file.
#
# Built with the pinned Kafka image's keytool (not OpenSSL): the JDK ignores
# certificate-only PKCS12 bags written by openssl-pkcs12 (verified — keytool
# lists 0 entries and the broker fails with "trustAnchors parameter must be
# non-empty"), while a keytool -importcert store is read correctly. This is
# the only artifact in this script that needs docker; the image is the same
# digest the stack itself runs.
# ---------------------------------------------------------------------------
ensure_truststore() {
  local out="$TLS_DIR/ca/internal.truststore.p12"
  if [ -s "$out" ]; then
    echo "Exists:    tls/ca/internal.truststore.p12"
    return
  fi
  local pass; pass="$(password_for internal-truststore)"
  docker run --rm \
    -v "$TLS_DIR/ca:/ca:rw" \
    --entrypoint keytool \
    apache/kafka:3.7.0@sha256:41c20d65b0a2180b9deca056d47540771752e69fe9225d5748dd65a25a9675d7 \
    -importcert -noprompt -alias internal-ca \
    -file /ca/ca.crt \
    -keystore /ca/internal.truststore.p12 \
    -storetype PKCS12 \
    -storepass "$pass" >/dev/null
  chmod 600 "$out"
  echo "Generated: tls/ca/internal.truststore.p12"
}

# ---------------------------------------------------------------------------
# gen_leaf <dir> <key-name> <cert-name> <CN> <san1,san2,...> <extendedKeyUsage>
#
# Server identities get serverAuth AND clientAuth: Kafka brokers present
# their own certificate as a client certificate to the KRaft quorum
# listener, and etcd/mTLS clients verify it there.
# ---------------------------------------------------------------------------
gen_leaf() {
  local dir="$TLS_DIR/$1" keyname="$2" crtname="$3" cn="$4" sans="$5" eku="$6"
  if [ -s "$dir/$keyname" ] && [ -s "$dir/$crtname" ]; then
    echo "Exists:    tls/$1/$crtname"
    return
  fi
  cat > "$TMP_DIR/leaf.cnf" <<EOF
[req]
distinguished_name = dn
prompt = no
[dn]
CN = $cn
EOF
  local san_csv="" s csr="$TMP_DIR/${crtname//./_}.csr"
  local IFS=','
  for s in $sans; do
    san_csv="${san_csv:+$san_csv,}DNS:$s"
  done
  unset IFS
  {
    echo "basicConstraints = critical, CA:FALSE"
    echo "keyUsage = critical, digitalSignature, keyEncipherment"
    echo "extendedKeyUsage = $eku"
    echo "subjectAltName = $san_csv"
  } > "$TMP_DIR/${crtname//./_}.ext"
  openssl req -new -newkey rsa:2048 -nodes -sha256 \
    -config "$TMP_DIR/leaf.cnf" \
    -keyout "$dir/$keyname" \
    -out "$csr"
  openssl x509 -req -in "$csr" \
    -CA "$TLS_DIR/ca/ca.crt" \
    -CAkey "$TLS_DIR/ca/ca.key" \
    -set_serial "0x$(openssl rand -hex 16)" \
    -days 825 -sha256 \
    -extfile "$TMP_DIR/${crtname//./_}.ext" \
    -out "$dir/$crtname"
  chmod 600 "$dir/$keyname"
  echo "Generated: tls/$1/$crtname"
}

# ---------------------------------------------------------------------------
# gen_p12 <dir> <store-name> <key-name> <cert-name> <friendly-name>
# PKCS12 keystore (certificate + key + issuing CA) for Java/librdkafka
# clients and the Kafka broker.
# ---------------------------------------------------------------------------
gen_p12() {
  local dir="$TLS_DIR/$1" store="$2" keyname="$3" crtname="$4" friendly="$5"
  if [ -s "$dir/$store.p12" ]; then
    echo "Exists:    tls/$1/$store.p12"
    return
  fi
  openssl pkcs12 -export \
    -inkey "$dir/$keyname" \
    -in "$dir/$crtname" \
    -certfile "$TLS_DIR/ca/ca.crt" \
    -name "$friendly" \
    -out "$dir/$store.p12" \
    -passout "pass:$(password_for "$store")"
  chmod 600 "$dir/$store.p12"
  echo "Generated: tls/$1/$store.p12"
}

# ---------------------------------------------------------------------------
# Kafka admin client properties (derived; rewritten on every run so it always
# matches the stored passwords). Mounted at /run/secrets/kafka-admin-client.
# properties and used by the broker healthcheck via --command-config. The
# passwords it contains make it secret material, so it lives in the store.
# ---------------------------------------------------------------------------
write_kafka_admin_client_properties() {
  local out="$TLS_DIR/kafka-admin/client.properties"
  {
    echo "security.protocol=SSL"
    echo "ssl.truststore.location=/run/secrets/internal_truststore"
    echo "ssl.truststore.type=PKCS12"
    echo "ssl.truststore.password=$(password_for internal-truststore)"
    echo "ssl.keystore.location=/run/secrets/kafka_admin_keystore"
    echo "ssl.keystore.type=PKCS12"
    echo "ssl.keystore.password=$(password_for kafka-admin.keystore)"
    echo "ssl.key.password=$(password_for kafka-admin.keystore)"
  } > "$out"
  chmod 600 "$out"
  echo "Refresh:   tls/kafka-admin/client.properties"
}

# =============================================================================
# Generate
# =============================================================================

ensure_ca
ensure_truststore

# --- Kafka broker + clients (mTLS on all listeners, incl. KRaft quorum) ---
gen_leaf kafka server.key server.crt voyant_kafka \
  "voyant_kafka,voyant-kafka,localhost" "serverAuth,clientAuth"
gen_p12 kafka kafka.keystore server.key server.crt kafka-broker
gen_leaf kafka-admin client.key client.crt kafka-admin \
  "localhost,voyant_kafka" "clientAuth"
gen_p12 kafka-admin kafka-admin.keystore client.key client.crt kafka-admin
gen_leaf datahub-kafka client.key client.crt datahub-kafka \
  "localhost,voyant_kafka" "clientAuth"
gen_p12 datahub-kafka datahub-kafka.keystore client.key client.crt datahub-kafka
gen_leaf app-kafka client.key client.crt voyant-app-kafka \
  "localhost,voyant_kafka" "clientAuth"
gen_p12 app-kafka app-kafka.keystore client.key client.crt voyant-app-kafka

# --- Postgres (server TLS; clients verify with sslmode=verify-full) ---
gen_leaf postgres server.key server.crt voyant_postgres \
  "voyant_postgres,voyant-postgres,voyant_postgres_replica,voyant-postgres-replica,localhost" "serverAuth"

# --- Redis (TLS-only listener) ---
gen_leaf redis server.key server.crt voyant_redis \
  "voyant_redis,voyant-redis,localhost" "serverAuth"

# --- MinIO S3 API (TLS; cert dir convention: public.crt + private.key) ---
gen_leaf minio private.key public.crt minio \
  "minio,voyant_minio,voyant-minio,localhost" "serverAuth"

# --- etcd (server TLS + client cert for Milvus -> etcd mTLS) ---
gen_leaf etcd server.key server.crt voyant_etcd \
  "voyant_etcd,voyant-etcd,localhost" "serverAuth"
gen_leaf etcd client.key client.crt milvus-etcd-client \
  "localhost,voyant_etcd" "clientAuth"

# --- Milvus gRPC (server TLS for app clients) ---
gen_leaf milvus server.key server.crt voyant_milvus \
  "voyant_milvus,voyant-milvus,localhost" "serverAuth"

# --- Elasticsearch HTTP (TLS for DataHub) ---
gen_leaf elasticsearch server.key server.crt voyant_elasticsearch \
  "voyant_elasticsearch,voyant-elasticsearch,localhost" "serverAuth"

# --- Spicedb gRPC + HTTP gateway + dispatch cluster (server TLS) ---
gen_leaf spicedb server.key server.crt voyant_spicedb \
  "voyant_spicedb,voyant-spicedb,localhost" "serverAuth"

write_kafka_admin_client_properties

echo ""
echo "Internal TLS material in $TLS_DIR"
echo "Mount material comes only from the secrets store; no secret is written to .env or compose files."
