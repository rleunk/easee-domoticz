# Versioning

**Language:** **English** · [Nederlands](VERSIONING.nl.md)

## v1 (production)

| Item | Value |
|------|--------|
| **Current version** | **1.1.11** (2026-12-08) |
| **Production branch** | `main` |
| **Development branch** | `v1` |
| **Tag** | `v1.1.11` |

- **1.1.11** — current production (settings screen, quieter text logs)
- **1.1.10** — rollback (charger Status shows the output phase while charging)
- **1.1.9** — rollback (energy hints read any Domoticz device)
- **1.1.8** — rollback (Tibber home with price data)
- **1.1.7** — rollback (Easee charger observations API hotfix)
- **1.1.6** — rollback (English UI + 1.1.5 base; charger state broken after Sep 2026)
- **1.1.5** — rollback baseline
- **1.0.0** — first public stable v1

## Legacy v10 (frozen)

| Item | Value |
|------|--------|
| **Version** | v10.11.6 |
| **Branch** | `legacy/v10` |

New installs: use **`main`** / **`v1.1.11`**.

## Install

```bash
git fetch --tags origin
git checkout main
```

See [STABLE.md](STABLE.md) · [docs/RELEASE_1.1.11.md](docs/RELEASE_1.1.11.md)
