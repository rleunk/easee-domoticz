# Release — v1 **1.1.11** ✅

**Language / Taal:** [English](../RELEASE_1.1.11.md) · **Nederlands** (this page)

Branch **`main`**, versie **1.1.11**, tag **`v1.1.11`**. Uitgebracht **2026-12-08**.

De naam in het hardwaremenu bevat het woord Domoticz niet meer, en teksttegels schrijven niet langer bij elke poll een logregel.

---

## Wat is opgelost

| Onderdeel | Details |
|-----------|---------|
| **Instellingenscherm** | Domoticz `Hardware.js` kijkt of de hardwarenaam "Domoticz" bevat vóórdat het Python-plugins (type 94) herkent. Als deze plugin de enige Python-plugin is, opende het instellingenscherm daardoor niet. De menunaam is nu **Easee plugin v1 (1.1.11)**. De plugin-key is hetzelfde, dus bestaande hardware en tegels blijven. |
| **Tekstlog** | Dag overzicht en Beste laden wisselden elke poll van `nValue`. Domoticz schrijft dan een logregel, ook als de tekst gelijk is. `nValue` blijft 0. Een gelijke update ververst nog wel Laatst gezien. |
| **Meterkast-tekst** | Spanning op Status in stappen van 2 V, stroom in stappen van 0,5 A. Vermogen in stappen van 50 W, en de kWh-regels daar op 0,1 kWh. De grafiektegels houden de fijnere waarden. |

---

## Upgrade vanaf 1.1.10

```bash
cd /home/USER/domoticz/plugins/Easee-Domoticz-plugin
git fetch --tags origin
git checkout main && git pull origin main
sudo systemctl restart domoticz
```

Herstart het Easee hardware-item. Log: `Plugin v1.1.11 gestart`. Onder Setup → Hardware heet het type **Easee plugin v1 (1.1.11)**.

---

## Rollback

```bash
git checkout v1.1.10
sudo systemctl restart domoticz
```

Zie [STABLE.nl.md](../../STABLE.nl.md) · [CHANGELOG.md](../../CHANGELOG.md).
