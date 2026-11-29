# Release — v1 **1.1.10** ✅

**Language / Taal:** [English](../RELEASE_1.1.10.md) · **Nederlands** (this page)

Branch **`main`**, versie **1.1.10**, tag **`v1.1.10`**. Uitgebracht **2026-11-29**.

Tijdens laden (meer dan 50 W) toont de Status-tegel van de laadpaal welke uitgangsfase Easee gebruikt.

---

## Wat is toegevoegd

| Onderdeel | Details |
|-----------|---------|
| **Laadpaal Status** | Easee-observatie 110 (`outputPhase`) staat direct na de timer. Voorbeelden: `1-fase L2`, `2-fasen L1+L2`, `3-fasen`. |
| **Rust** | Bij 0 W blijft de fasetekst weg, ook als de sessie op **Voltooid** staat. |
| **IT-net** | Codes 11, 13, 15 en 22 krijgen ook een label (`1-fase L1-L2`, enzovoort). |

---

## Upgrade vanaf 1.1.9

```bash
cd /home/USER/domoticz/plugins/Easee-Domoticz-plugin
git fetch --tags origin
git checkout main && git pull origin main
sudo systemctl restart domoticz
```

Herstart het Easee hardware-item. Log: `Plugin v1.1.10 gestart`. Start een laadsessie boven 50 W. Op de **Status**-tegel van de lader staat dan bijvoorbeeld `⚡ Laden 00:12 · 1-fase L2 · …`.

---

## Rollback

```bash
git checkout v1.1.9
sudo systemctl restart domoticz
```

Zie [STABLE.nl.md](../../STABLE.nl.md) · [CHANGELOG.md](../../CHANGELOG.md).
