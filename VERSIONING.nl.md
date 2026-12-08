# Versioning

**Language / Taal:** [English](VERSIONING.md) · **Nederlands** (this page)

Dit project heeft twee versielijnen naast elkaar.

## v1 (productie)

| Item | Waarde |
|------|--------|
| **Huidige versie** | **1.1.11** (released 2026-12-08) |
| **Branch productie** | `main` |
| **Branch ontwikkeling** | `v1` (1.2.x en verder) |
| **Tag** | `v1.1.11` (semver, geen `-stable` suffix) |

### Semver v1

- **0.x.y** — pre-release ontwikkeling op branch `v1` (`v0.1.0` t/m `v0.6.1`)
- **1.1.11** — huidige productie op `main` (instellingenscherm en rustigere tekstlog)
- **1.1.10** — rollback (laadpaal-Status toont de uitgangsfase tijdens laden)
- **1.1.9** — rollback (energie-hints lezen elk Domoticz-apparaat)
- **1.1.8** — rollback (Tibber-woning met prijsdata)
- **1.1.7** — rollback (Easee charger observations API hotfix)
- **1.1.6** — rollback (English UI + 1.1.5 basis; laadpaal `/state` kapot na Sep 2026)
- **1.1.5** — rollback-baseline (LB fase-detail, Tibber fallbacks)
- **1.0.0** — eerste publieke stable v1 op `main`
- **1.x.y** — toekomstige releases; ontwikkeling start op branch `v1`, merge naar `main` bij release

## Legacy v10 (bevroren)

| Item | Waarde |
|------|--------|
| **Laatste versie** | `v10.11.6` |
| **Branch** | `legacy/v10` |
| **Tags** | `v10.11.6`, `v10.11.6-stable` (en oudere `v10.x.y` / `-stable`) |
| **Status** | Bevroren — geen hernummering naar 0.10.x |

Legacy v10 blijft beschikbaar voor bestaande installaties en rollback. Nieuwe installaties: gebruik **`main`** / **`v1.1.11`**.

## Installeren

```bash
git fetch --tags origin
git checkout main
# of: git checkout v1.1.11
```

## Ontwikkeling

```bash
# v1 ontwikkeling (1.2.x)
git checkout v1
```

Zie [STABLE.nl.md](STABLE.nl.md) voor aanbevolen tags en rollback, [CHANGELOG.md](CHANGELOG.md) voor release-notes, [docs/nl/RELEASE_1.1.11.md](docs/nl/RELEASE_1.1.11.md) voor de huidige productie-release.
