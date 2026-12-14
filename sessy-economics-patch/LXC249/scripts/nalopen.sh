#!/usr/bin/env bash
# Sessy Economics — snelle health & P1-nalopen op LXC 249 (.249)
# Gebruik: cd /opt/sessy-economics-engine && bash scripts/nalopen.sh

set -euo pipefail

ROOT="${ROOT:-/opt/sessy-economics-engine}"
DB="${SESSY_DB:-}"
MQTT_HOST="${MQTT_HOST:-192.168.1.49}"
MONTH="${NALOPEN_MONTH:-$(TZ=Europe/Amsterdam date +%Y-%m)}"

cd "$ROOT"

if [[ -z "$DB" ]]; then
  if [[ -f docker-compose.yml ]]; then
  DB=$(grep -E 'SESSY_DB|sessy.*\.db' docker-compose.yml 2>/dev/null | head -1 || true)
  fi
  for cand in /data/sessy_economics.db ./data/sessy_economics.db ./sessy_economics.db; do
    if [[ -f "$cand" ]]; then DB="$cand"; break; fi
  done
fi

echo "========== $(date -Iseconds) nalopen (maand=$MONTH) =========="
echo "ROOT=$ROOT"
echo "DB=${DB:-<niet gevonden>}"

echo ""
echo "--- Docker ---"
docker compose ps 2>/dev/null || docker ps --filter name=sessy

echo ""
echo "--- Engine (laatste logregels) ---"
docker compose logs --tail=8 sessy-economics-engine 2>/dev/null | tail -8 || true

echo ""
echo "--- Factuur-web ---"
docker compose logs --tail=5 sessy-factuur-web 2>/dev/null | tail -5 || true

if [[ -n "${DB:-}" && -f "$DB" ]]; then
  echo ""
  echo "--- SQLite meta (poll / P1) ---"
  sqlite3 "$DB" "SELECT key, substr(value,1,80) FROM meta WHERE key LIKE '%poll%' OR key LIKE 'p1%' ORDER BY key LIMIT 20;" 2>/dev/null || true

  echo ""
  echo "--- p1_daily $MONTH (register-kWh + €) ---"
  sqlite3 -header -column "$DB" "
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
  " 2>/dev/null || sqlite3 "$DB" "SELECT direction, SUM(energy_kwh), SUM(total_eur) FROM p1_daily WHERE day LIKE '${MONTH}%' GROUP BY direction;"

  echo ""
  echo "--- winst (profit) $MONTH ---"
  sqlite3 "$DB" "SELECT ROUND(SUM(amount_eur),2) FROM realized_profit WHERE strftime('%Y-%m', recorded_at)='${MONTH}';" 2>/dev/null || true
else
  echo ""
  echo "(Geen DB — zet SESSY_DB=pad/naar/sessy_economics.db)"
fi

echo ""
echo "--- MQTT health (1 bericht, ${MQTT_HOST}) ---"
if command -v mosquitto_sub >/dev/null 2>&1; then
  timeout 12 mosquitto_sub -h "$MQTT_HOST" -t 'sessy/economics/health' -C 1 2>/dev/null || echo "(geen bericht binnen 12s)"
else
  echo "(mosquitto_sub niet geïnstalleerd — optioneel: apt install mosquitto-clients)"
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