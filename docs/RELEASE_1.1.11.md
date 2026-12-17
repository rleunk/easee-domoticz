# Release — v1 **1.1.11** ✅

**Language:** **English** · [Nederlands](nl/RELEASE_1.1.11.md)

Branch **`main`**, version **1.1.11**, tag **`v1.1.11`**. Released **2026-12-08**.

The hardware menu name no longer contains the word Domoticz, and text tiles no longer write a database log row on every poll.

---

## What's fixed

| Item | Details |
|------|---------|
| **Settings screen** | Domoticz `Hardware.js` checks whether the hardware type name contains "Domoticz" before it checks Python plugins (type 94). With this plugin as the only Python plugin, the settings form never opened. The menu name is now **Easee plugin v1 (1.1.11)**. The plugin key is unchanged, so existing hardware and devices stay. |
| **Text log** | Daily overview and Best charging flipped `nValue` every poll. Domoticz then inserts a LightingLog row even when the text is identical. `nValue` stays 0. An unchanged update still refreshes Last seen. |
| **Equalizer text** | Status voltage is shown in 2 V steps, current in 0.5 A steps. Power is shown in 50 W steps, and the kWh lines on Power use 0.1 kWh. Charging graphs keep the finer values. |

---

## Upgrade from 1.1.10

```bash
cd /home/USER/domoticz/plugins/Easee-Domoticz-plugin
git fetch --tags origin
git checkout main && git pull origin main
sudo systemctl restart domoticz
```

Restart the Easee hardware item. Log: `Plugin v1.1.11 gestart`. In Setup → Hardware the type is **Easee plugin v1 (1.1.11)**.

---

## Rollback

```bash
git checkout v1.1.10
sudo systemctl restart domoticz
```

See [STABLE.md](../STABLE.md) · [CHANGELOG.md](../CHANGELOG.md).
