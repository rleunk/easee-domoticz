# Sessy Economics — Tibber-factuur fix (P1-registers + PDF)

## Probleem

1. **P1-maand kWh** in engine/factuur-web kwamen uit **integratie van `power_consumed` / `power_produced` (W)**. Dat wijkt af van **DSMR-tellerstanden** (zelfde bron als Tibber) — bij jou o.a. ~692 vs 581 kWh import en ~194 vs 83 kWh export (okt 2026).
2. **PDF-parser** zocht kWh op de subtotaalregel; bij Tibber staat kWh op **Productie** / **Stroomverbruik** (`82,76 kWh à …`). Daardoor werd **export kWh = 0** in Vergelijk.

## Oplossing

- **kWh**: delta op `power_consumed_tariff1+2` en `power_produced_tariff1+2` (Wh) uit `/api/v2/p1/details`.
- **€**: ongewijzigd Tibber-split per interval, maar over **register-kWh** i.p.v. vermogensintegratie.
- **PDF**: correcte extractie voor factuur 1475464 en vergelijkbare layout.

## Deploy op LXC `.249` (engine + factuur-web)

Kopieer vanuit deze map naar jouw live `ha-sessy-economics/LXC249/` (WinSCP):

| Patch-bestand | Naar |
|---------------|------|
| `LXC249/vendor/sessy_economics/p1_registers.py` | **nieuw** |
| `LXC249/vendor/sessy_economics/api.py` | overschrijven |
| `LXC249/vendor/sessy_economics/p1_accounting.py` | overschrijven |
| `LXC249/sessy_economics_engine/runner.py` | overschrijven |
| `LXC249/sessy_factuur_web/pdf_parser.py` | overschrijven |
| `LXC249/sessy_factuur_web/p1_month.py` | overschrijven |

### Handmatige 2 regels in bestaande bestanden

**`vendor/sessy_economics/pricing.py`** — in `@dataclass class PriceContext`:

```python
    p1_import_register_wh: int | None = None
    p1_export_register_wh: int | None = None
```

**`vendor/sessy_economics/economics.py`**:

1. In `async def process(...)` voeg parameters toe:  
   `p1_import_register_wh: int | None = None`, `p1_export_register_wh: int | None = None`
2. Bij `update_p1_accounting(...)`:

```python
        p1_import_register_wh=p1_import_register_wh,
        p1_export_register_wh=p1_export_register_wh,
```

(Zelfde wijziging in HA `custom_components/sessy_economics/` als je daar nog een kopie draait.)

### Engine herstarten

```bash
cd /opt/sessy-economics-engine   # of jouw LXC249 pad
docker compose up -d --build
docker compose restart sessy-factuur-web
```

### Oktober 2026 in de DB

De **oude** `p1_daily`-regels voor `2026-10` blijven fout tot je ze vervangt. Na deploy:

1. Upload **Factuur_1475464.pdf** opnieuw (Stap 4 moet **82,76** export kWh tonen).
2. Voor **gesloten oktober**: vergelijk kWh eerst via **Tibber-app** vs **HA Energy** (utility meter).  
   Optioneel: wis alleen oktober in `p1_daily` en herbereken niet (historische register-delta ontbreekt tenzij je register-log hebt). **Vanaf deploy** lopen nieuwe maanden wel gelijk met Tibber.

## Verwachting na fix

- **Lopende maand**: P1 kWh in dashboard ≈ Tibber-app (± kleine polling-delay).
- **Vergelijk**: PDF-kant correct (581 / 83 kWh); engine-kant volgt na verloop van tijd; oktober pas na handmatige correctie of nieuwe maand.

## Periodieke nalopen (LXC)

```bash
cd /opt/sessy-economics-engine
bash scripts/nalopen.sh
# optioneel: HA_URL=https://… HA_TOKEN=… bash scripts/nalopen.sh
```

### “Laatste poll” blijft oud in factuur-web / HA

De Economics-tab leest **`sensor.sessy_laatste_poll`** (MQTT), gekoppeld aan meta **`p1_last_poll_ts`**. In register-modus (DSMR Wh) werd die timestamp **niet** ververst — alleen bij W-integratie. Fix in `p1_accounting.py` (dec 2026): na register-delta ook `p1_last_poll_ts` zetten, daarna engine herstarten.

**MQTT `sessy/economics/health`** en topic **`…/last_poll`** zijn **retained**. Zonder verse `publish_health` na elke poll blijft nov 2026 in Mosquitto staan (check: `stored_kwh` in health-json ≪ live dashboard). Fix: `runner.py` zet `_last_poll_ts` en roept `publish_snapshot(..., health=…)` aan; daarna engine herstarten.

Als de entiteit niet elke ~60s ververst, blijft een oude ISO-tijd staan terwijl **engine online** en andere sensoren wél meebewegen.

1. In HA: vergelijk `sensor.sessy_laatste_poll` met **`sensor.sessy_engine_health`** → attribuut `last_poll` (vaak wél actueel).
2. Op LXC (MQTT **met login**, zelfde als `config.yaml` → `mqtt:`):

```bash
cd /opt/sessy-economics-engine
read MQTT_USER MQTT_PASS < <(docker compose exec -T sessy-economics-engine python3 -c \
  "import yaml; m=(yaml.safe_load(open('/config/config.yaml')) or {}).get('mqtt') or {}; print(m.get('username',''), m.get('password',''))")
mosquitto_sub -h 192.168.1.49 -u "$MQTT_USER" -P "$MQTT_PASS" \
  -t 'sessy/economics/health' -C 1 -W 15
```

Of: `bash scripts/nalopen.sh` (laadt credentials automatisch uit de engine).
3. Package `sessy_economics_engine.yaml` op .49 opnieuw laden; daarna engine-container herstarten.

`ha_client.py` (factuur push + grafieken) staat apart in deze patch; deploy via raw GitHub of sync vanaf `easee-domoticz`.

### Engine-container gebruikt `/app` uit de image

`vendor/` staat meestal **wel** als volume (`/app/vendor` ← host `vendor/`).  
`sessy_economics_engine/runner.py` op de host wordt **niet** altijd gemount — die draait uit de **Docker-image**.

- **`ImportError: resolve_price_source`**: patch `vendor/sessy_economics/pricing.py` op de host:

```bash
bash scripts/patch-pricing-resolve.sh
docker compose restart sessy-economics-engine
```

- Nieuwe `runner.py` op de host alleen actief na **`docker compose build --no-cache sessy-economics-engine`** (of compose-volume naar `/app/sessy_economics_engine`).
