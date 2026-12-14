#!/usr/bin/env bash
# Voeg resolve_price_source toe aan vendor/sessy_economics/pricing.py (gemount in container).
# De engine-image importeert die naam in runner.py; zonder deze functie crash-loop.

set -euo pipefail

ROOT="${ROOT:-/opt/sessy-economics-engine}"
TARGET="${1:-$ROOT/vendor/sessy_economics/pricing.py}"

if [[ ! -f "$TARGET" ]]; then
  echo "Ontbreekt: $TARGET" >&2
  exit 1
fi

if grep -q 'def resolve_price_source' "$TARGET"; then
  echo "pricing.py heeft al resolve_price_source — niets te doen."
  exit 0
fi

cat >>"$TARGET" <<'EOF'


# --- easee-domoticz: MQTT health / prijsbron (sessy/economics/health) ---
import time as _time

PRICE_STALE_SECONDS = 900


def resolve_price_source(cache, now: float | None = None) -> str:
    """Return mqtt | stale | static | derived for health/diagnostics."""
    now = now or _time.time()
    mqtt_times = (
        getattr(cache, "import_mqtt_at", None),
        getattr(cache, "spot_mqtt_at", None),
        getattr(cache, "tax_mqtt_at", None),
        getattr(cache, "export_mqtt_at", None),
    )
    if any(
        ts is not None and now - float(ts) < PRICE_STALE_SECONDS for ts in mqtt_times
    ):
        return "mqtt"
    if any(ts is not None for ts in mqtt_times):
        return "stale"
    if getattr(cache, "static_import_eur_kwh", None) is not None or getattr(
        cache, "static_spot_eur_kwh", None
    ) is not None:
        return "static"
    return "derived"
EOF

echo "resolve_price_source toegevoegd aan $TARGET"
echo "Herstart: cd $ROOT && docker compose restart sessy-economics-engine"