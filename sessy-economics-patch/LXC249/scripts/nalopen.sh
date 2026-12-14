#!/usr/bin/env bash
# Sessy Economics — snelle health & P1-nalopen op LXC 249 (.249)
# Gebruik: cd /opt/sessy-economics-engine && bash scripts/nalopen.sh

set -euo pipefail

ROOT="${ROOT:-/opt/sessy-economics-engine}"
DB="${SESSY_DB:-}"
DB_SOURCE="host"
MQTT_HOST="${MQTT_HOST:-192.168.1.49}"
MQTT_PORT="${MQTT_PORT:-1883}"
MONTH="${NALOPEN_MONTH:-$(TZ=Europe/Amsterdam date +%Y-%m)}"

cd "$ROOT"

_resolve_db_path() {
  if [[ -n "${DB:-}" ]]; then
    return 0
  fi
  if docker compose ps --status running sessy-economics-engine 2>/dev/null | grep -q sessy-economics-engine; then
    DB="$(docker compose exec -T sessy-economics-engine python3 -c "
import yaml
from pathlib import Path
with open('/config/config.yaml') as f:
    cfg = yaml.safe_load(f) or {}
p = cfg.get('database_path') or '/data/sessy_economics.db'
print(p)
" 2>/dev/null | tr -d '\r')"
    if [[ -n "$DB" ]]; then
      DB_SOURCE="engine-container"
      return 0
    fi
  fi
  for cand in ./data/sessy_economics.db /data/sessy_economics.db ./sessy_economics.db; do
    if [[ -f "$cand" ]]; then
      DB="$cand"
      DB_SOURCE="host-fallback"
      return 0
    fi
  done
}

_sqlite() {
  if [[ "$DB_SOURCE" == "engine-container" ]]; then
    if docker compose exec -T sessy-economics-engine sh -c 'command -v sqlite3' >/dev/null 2>&1; then
      docker compose exec -T sessy-economics-engine sqlite3 "$DB" "$@"
    else
      local q="$*"
      docker compose exec -T sessy-economics-engine python3 -c "
import sqlite3, sys
conn = sqlite3.connect('$DB')
sql = sys.stdin.read()
try:
    cur = conn.execute(sql)
    if sql.lstrip().lower().startswith('select'):
        cols = [d[0] for d in (cur.description or [])]
        if cols:
            print(' | '.join(cols))
            print('-' * (3 * len(cols)))
        for row in cur:
            print(' | '.join(str(x) for x in row))
    conn.commit()
except Exception as e:
    print(e, file=sys.stderr)
    sys.exit(1)
finally:
    conn.close()
" <<<"$q"
    fi
  else
    sqlite3 "$DB" "$@"
  fi
}

_load_mqtt_from_engine_config() {
  if [[ -n "${MQTT_USER:-}" ]]; then
    return 0
  fi
  if ! docker compose ps --status running sessy-economics-engine 2>/dev/null | grep -q sessy-economics-engine; then
    return 1
  fi
  # Zelfde mqtt:-sectie als de engine (config.yaml in container)
  # shellcheck disable=SC1090
  eval "$(
    docker compose exec -T sessy-economics-engine python3 <<'PY' 2>/dev/null || true
import shlex
import yaml
with open("/config/config.yaml") as f:
    cfg = yaml.safe_load(f) or {}
m = cfg.get("mqtt") or {}
print(f"MQTT_USER={shlex.quote(str(m.get('username') or ''))}")
print(f"MQTT_PASS={shlex.quote(str(m.get('password') or ''))}")
print(f"MQTT_HOST_CFG={shlex.quote(str(m.get('host') or ''))}")
print(f"MQTT_PORT_CFG={shlex.quote(str(m.get('port') or ''))}")
PY
  )"
  if [[ -n "${MQTT_HOST_CFG:-}" ]]; then MQTT_HOST="$MQTT_HOST_CFG"; fi
  if [[ -n "${MQTT_PORT_CFG:-}" ]]; then MQTT_PORT="$MQTT_PORT_CFG"; fi
}

_resolve_db_path

echo "========== $(date -Iseconds) nalopen (maand=$MONTH) =========="
echo "ROOT=$ROOT"
echo "DB=${DB:-<niet gevonden>} (${DB_SOURCE})"

echo ""
echo "--- Docker ---"
docker compose ps 2>/dev/null || docker ps --filter name=sessy

echo ""
echo "--- Engine (laatste logregels) ---"
docker compose logs --tail=8 sessy-economics-engine 2>/dev/null | tail -8 || true

echo ""
echo "--- Factuur-web ---"
docker compose logs --tail=5 sessy-factuur-web 2>/dev/null | tail -5 || true

if [[ -n "${DB:-}" ]]; then
  echo ""
  echo "--- Poll-tijden (meta) ---"
  _sqlite "SELECT key, value FROM meta WHERE key IN ('last_poll_ts','p1_last_poll_ts','p1_day') ORDER BY key;" 2>/dev/null || true
  docker compose exec -T sessy-economics-engine python3 <<'PY' 2>/dev/null || true
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import sqlite3, yaml
with open("/config/config.yaml") as f:
    path = (yaml.safe_load(f) or {}).get("database_path") or "/data/sessy_economics.db"
conn = sqlite3.connect(path)
for key in ("last_poll_ts", "p1_last_poll_ts"):
    row = conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    if not row:
        print(f"{key}: —")
        continue
    ts = float(row[0])
    utc = datetime.fromtimestamp(ts, tz=timezone.utc)
    ams = utc.astimezone(ZoneInfo("Europe/Amsterdam"))
    print(f"{key}: {ts:.3f} → {ams.isoformat(timespec='seconds')} (Amsterdam)")
PY

  echo ""
  echo "--- SQLite meta (poll / P1, top 20) ---"
  _sqlite "SELECT key, substr(value,1,80) FROM meta WHERE key LIKE '%poll%' OR key LIKE 'p1%' ORDER BY key LIMIT 20;" 2>/dev/null || true

  echo ""
  echo "--- p1_daily $MONTH (register-kWh + €) ---"
  _sqlite -header -column "
    SELECT direction,
           ROUND(SUM(energy_kwh), 3) AS kwh,
           ROUND(SUM(total_eur), 2) AS eur,
           COUNT(DISTINCT day) AS days
    FROM p1_daily
    WHERE day >= '${MONTH}-01'
      AND day < printf('%04d-%02d-01',
          CASE WHEN cast(substr('${MONTH}',6,2) AS INTEGER)=12
               THEN cast(substr('${MONTH}',1,4) AS INTEGER)+1
               ELSE cast(substr('${MONTH}',1,4) AS INTEGER) END,
          CASE WHEN cast(substr('${MONTH}',6,2) AS INTEGER)=12 THEN 1
               ELSE cast(substr('${MONTH}',6,2) AS INTEGER)+1 END)
    GROUP BY direction;
  " 2>/dev/null || _sqlite "SELECT direction, SUM(energy_kwh), SUM(total_eur) FROM p1_daily WHERE day LIKE '${MONTH}%' GROUP BY direction;"

  echo ""
  echo "--- winst (profit) $MONTH ---"
  _sqlite "SELECT ROUND(SUM(amount_eur),2) FROM realized_profit WHERE strftime('%Y-%m', recorded_at)='${MONTH}';" 2>/dev/null || \
  _sqlite "SELECT ROUND(SUM(profit_eur),2) FROM realized_profits WHERE strftime('%Y-%m', created_at)='${MONTH}';" 2>/dev/null || \
  echo "(geen realized_profit-tabel of andere kolomnaam — winst wel in stats_cache / HA MQTT)"
else
  echo ""
  echo "(Geen DB — zet SESSY_DB=pad/naar/sessy_economics.db)"
fi

echo ""
echo "--- Sessy API (power/status vanaf LXC-host) ---"
if curl -fsS --max-time 5 "http://192.168.1.59/api/v1/power/status" >/dev/null 2>&1; then
  echo "192.168.1.59/api/v1/power/status → OK"
else
  echo "192.168.1.59/api/v1/power/status → timeout/fout (engine skipt dan economics-tick, oude snapshot/MQTT)"
fi

echo ""
echo "--- MQTT health (1 bericht, ${MQTT_HOST}:${MQTT_PORT}) ---"
if command -v mosquitto_sub >/dev/null 2>&1; then
  _load_mqtt_from_engine_config || true
  mqtt_args=(-h "$MQTT_HOST" -p "$MQTT_PORT" -t 'sessy/economics/health' -C 1 -W 12)
  if [[ -n "${MQTT_USER:-}" ]]; then
    mqtt_args+=(-u "$MQTT_USER" -P "${MQTT_PASS:-}")
  fi
  errf="$(mktemp)"
  payload="$(mosquitto_sub "${mqtt_args[@]}" 2>"$errf" || true)"
  if [[ -z "$payload" ]]; then
    mqtt_args[5]='sessy/economics/status'
    payload="$(mosquitto_sub "${mqtt_args[@]}" 2>>"$errf" || true)"
  fi
  if [[ -n "$payload" ]]; then
    echo "$payload"
  else
    sed -n '1,3p' "$errf"
    echo "(geen retained/push op health/status — engine publiceert bij succesvolle poll)"
    if grep -qi 'not authorised\|refused' "$errf"; then
      echo "(Mosquitto vereist login — nalopen.sh leest mqtt uit /config/config.yaml in de engine-container)"
    fi
  fi
  rm -f "$errf"
else
  echo "(mosquitto_sub niet geïnstalleerd — apt install mosquitto-clients)"
fi

echo ""
echo "--- HA poll-sensor (optioneel: HA_URL + HA_TOKEN in env) ---"
if [[ -n "${HA_URL:-}" && -n "${HA_TOKEN:-}" ]]; then
  for e in sensor.sessy_laatste_poll sensor.sessy_engine_health sensor.sessy_economics_status; do
    st=$(curl -fsS -H "Authorization: Bearer $HA_TOKEN" "${HA_URL%/}/api/states/$e" 2>/dev/null | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('state'), d.get('last_changed','')[:19])" 2>/dev/null || echo "?")
    echo "  $e → $st"
  done
fi

echo ""
echo "Klaar. Vergelijk p1_daily met Tibber-app (zelfde kalendermaand) en PDF-ref op factuur-tab."