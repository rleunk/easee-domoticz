# Release — v1 **1.1.10** ✅

**Language:** **English** · [Nederlands](nl/RELEASE_1.1.10.md)

Branch **`main`**, version **1.1.10**, tag **`v1.1.10`**. Released **2026-11-29**.

While a charger draws more than 50 W, its Status tile shows which output phase Easee is using.

---

## What's added

| Item | Details |
|------|---------|
| **Charger Status** | Easee observation 110 (`outputPhase`) is shown after the timer. Examples: `1-phase L2`, `2-phase L1+L2`, `3-phase`. |
| **Idle** | The phase text stays off at 0 W, including after a session shows **Completed**. |
| **IT grids** | Codes 11, 13, 15 and 22 get a label too (`1-phase L1-L2`, and so on). |

---

## Upgrade from 1.1.9

```bash
cd /home/USER/domoticz/plugins/Easee-Domoticz-plugin
git fetch --tags origin
git checkout main && git pull origin main
sudo systemctl restart domoticz
```

Restart the Easee hardware item. Log: `Plugin v1.1.10 gestart`. Start a charge above 50 W. The charger **Status** tile then reads, for example, `⚡ Charging 00:12 · 1-phase L2 · …`.

---

## Rollback

```bash
git checkout v1.1.9
sudo systemctl restart domoticz
```

See [STABLE.md](../STABLE.md) · [CHANGELOG.md](../CHANGELOG.md).
