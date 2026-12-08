#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_FILE="${1:-$ROOT_DIR/config/production.local.json}"
BUILD_MODE="${BUILD_MODE:-apk}"

if [[ ! -f "$CONFIG_FILE" ]]; then
  echo "Missing config file: $CONFIG_FILE" >&2
  echo "Copy config/production.example.json to config/production.local.json and populate public Supabase values." >&2
  exit 1
fi

python3 - "$CONFIG_FILE" <<'PY'
import ipaddress, json, sys
from urllib.parse import urlparse

with open(sys.argv[1], "r", encoding="utf-8") as f:
    cfg = json.load(f)

env = cfg.get("APP_ENV", "")
api = (cfg.get("API_BASE_URL") or "").strip()
supa_url = (cfg.get("SUPABASE_URL") or "").strip()
supa_key = (cfg.get("SUPABASE_PUBLISHABLE_KEY") or "").strip()

if env != "production":
    raise SystemExit(f"Expected APP_ENV='production', got {env!r}")

parsed = urlparse(api)
host = (parsed.hostname or "").lower()
is_local = host in {"localhost", "127.0.0.1", "0.0.0.0", "::1", "10.0.2.2", "10.0.3.2"} or host.endswith((".local", ".localhost"))
try:
    ip = ipaddress.ip_address(host)
    if ip.is_private or ip.is_loopback or ip.is_link_local:
        is_local = True
except ValueError:
    pass

if parsed.scheme != "https" or not host or is_local:
    raise SystemExit(f"API_BASE_URL must be a public HTTPS origin, got {api!r}")

if not supa_url.startswith("https://") or not supa_key:
    raise SystemExit("SUPABASE_URL (https) and SUPABASE_PUBLISHABLE_KEY must both be set")

if supa_key.startswith("sb_secret_"):
    raise SystemExit("Refusing to bundle secret Supabase credential")

print(f"Validated production config: APP_ENV={env} API_BASE_URL={parsed.scheme}://{parsed.netloc} SUPABASE_URL={urlparse(supa_url).netloc}")
PY

cd "$ROOT_DIR"
export GRADLE_OPTS="${GRADLE_OPTS:--Dorg.gradle.daemon=false}"

flutter analyze --no-pub
flutter test --concurrency=1 test/unit test/widget

case "$BUILD_MODE" in
  apk)
    flutter build apk --release --dart-define-from-file="$CONFIG_FILE"
    echo "Built APK: $ROOT_DIR/build/app/outputs/flutter-apk/app-release.apk"
    ;;
  split-apk)
    flutter build apk --release --split-per-abi --dart-define-from-file="$CONFIG_FILE"
    echo "Built split APKs in: $ROOT_DIR/build/app/outputs/flutter-apk/"
    ;;
  aab)
    flutter build appbundle --release --dart-define-from-file="$CONFIG_FILE"
    echo "Built AAB: $ROOT_DIR/build/app/outputs/bundle/release/app-release.aab"
    ;;
  *)
    echo "Unknown BUILD_MODE: $BUILD_MODE (expected apk, split-apk, or aab)" >&2
    exit 1
    ;;
esac
