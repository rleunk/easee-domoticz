from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import aiohttp

from sessy_factuur_web.p1_month import P1MonthTotals


@dataclass
class FactuurFormValues:
    factuur_maand: str
    factuur_periode: str
    grid_rewards: float
    systeembeheer: float
    levering: float
    vermindering_eb: float
    ref_import_excl: float
    ref_export_credit_excl: float
    ref_grid_rewards_excl: float
    ref_vast_excl: float
    ref_totaal_incl_btw: float
    ref_import_kwh: float
    ref_export_kwh: float


def validate_factuur_numbers(form: FactuurFormValues) -> None:
    """Reject PDF-parser mistakes (year captured as €) before HA push."""
    checks: list[tuple[str, float]] = [
        ("Grid Rewards", form.grid_rewards),
        ("Systeembeheer", form.systeembeheer),
        ("Vaste levering", form.levering),
        ("Vermindering EB", form.vermindering_eb),
        ("Ref Grid Rewards excl", form.ref_grid_rewards_excl),
        ("Ref vaste excl", form.ref_vast_excl),
    ]
    for label, val in checks:
        if abs(val) >= 1900:
            raise ValueError(
                f"{label} = {val} lijkt een jaar, geen eurobedrag. "
                "Zet Stap 3 handmatig goed (of upload PDF opnieuw na parser-update)."
            )
    if form.ref_import_kwh > 5000 or form.ref_export_kwh > 5000:
        raise ValueError("Ref kWh onrealistisch hoog — controleer Stap 4.")


class HomeAssistantClient:
    def __init__(self, base_url: str, token: str) -> None:
        self._base = base_url.rstrip("/")
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    async def _post_service(self, domain: str, service: str, payload: dict) -> None:
        url = f"{self._base}/api/services/{domain}/{service}"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=self._headers, json=payload) as resp:
                if resp.status >= 400:
                    body = await resp.text()
                    raise RuntimeError(f"{resp.status}: {body}")

    async def set_number(self, entity_id: str, value: float) -> None:
        try:
            await self._post_service(
                "input_number",
                "set_value",
                {"entity_id": entity_id, "value": float(value)},
            )
        except RuntimeError as exc:
            raise RuntimeError(
                f"HA set_value failed for {entity_id}={value}: {exc}"
            ) from exc

    async def set_text(self, entity_id: str, value: str) -> None:
        try:
            await self._post_service(
                "input_text",
                "set_value",
                {"entity_id": entity_id, "value": str(value)},
            )
        except RuntimeError as exc:
            raise RuntimeError(
                f"HA set_value failed for {entity_id}={value!r}: {exc}"
            ) from exc

    async def fetch_states(self, entity_ids: list[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        async with aiohttp.ClientSession() as session:
            for eid in entity_ids:
                url = f"{self._base}/api/states/{eid}"
                async with session.get(url, headers=self._headers) as resp:
                    if resp.status == 200:
                        data = json.loads(await resp.text())
                        out[eid] = str(data.get("state", ""))
                    elif resp.status == 404:
                        out[eid] = "—"
                    else:
                        body = await resp.text()
                        raise RuntimeError(
                            f"HA states {eid} failed ({resp.status}): {body}"
                        )
        return out

    async def fetch_labeled_states(
        self, pairs: list[tuple[str, str]]
    ) -> list[dict[str, str]]:
        states = await self.fetch_states([p[0] for p in pairs])
        return [
            {
                "entity_id": eid,
                "label": label,
                "state": states.get(eid, "—"),
            }
            for eid, label in pairs
        ]

    async def _get_json(self, path: str) -> object | None:
        url = f"{self._base}{path}"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=self._headers) as resp:
                if resp.status != 200:
                    return None
                return json.loads(await resp.text())

    @staticmethod
    def _downsample(
        points: list[dict[str, float]], max_points: int = 360
    ) -> list[dict[str, float]]:
        if len(points) <= max_points:
            return points
        step = max(1, len(points) // max_points)
        return points[::step]

    @staticmethod
    def _parse_history_bucket(bucket: object) -> list[dict[str, float]]:
        points: list[dict[str, float]] = []
        if not isinstance(bucket, list):
            return points
        for item in bucket:
            if not isinstance(item, dict):
                continue
            st = item.get("state")
            if st in (None, "unknown", "unavailable"):
                continue
            try:
                y = float(st)
            except (TypeError, ValueError):
                continue
            ts = item.get("last_changed") or item.get("last_updated")
            if not ts:
                continue
            try:
                dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
                t_ms = dt.timestamp() * 1000
            except ValueError:
                continue
            points.append({"x": t_ms, "y": y})
        return sorted(points, key=lambda p: p["x"])

    @staticmethod
    def _state_at_window_start(
        pre_window_points: list[dict[str, float]],
        window_start_ms: float,
    ) -> float | None:
        before = [p for p in pre_window_points if p["x"] <= window_start_ms + 500]
        return before[-1]["y"] if before else None

    @staticmethod
    def _aggregate_5min(points: list[dict[str, float]]) -> list[dict[str, float]]:
        if not points:
            return points
        slot_ms = 5 * 60 * 1000
        by_slot: dict[int, dict[str, float]] = {}
        for p in points:
            slot = int(p["x"] // slot_ms)
            by_slot[slot] = p
        return sorted(by_slot.values(), key=lambda x: x["x"])

    @staticmethod
    def _expand_ha_step_points(
        points: list[dict[str, float]],
    ) -> list[dict[str, float]]:
        if len(points) < 2:
            return points
        out: list[dict[str, float]] = [points[0]]
        for i in range(1, len(points)):
            prev, cur = points[i - 1], points[i]
            if cur["x"] <= prev["x"]:
                continue
            if prev["y"] == cur["y"]:
                out.append(cur)
                continue
            t_step = cur["x"]
            out.append({"x": t_step - 1, "y": prev["y"]})
            out.append(cur)
        return out

    @staticmethod
    def _build_step_series(
        window_start_ms: float,
        y_at_start: float | None,
        inside: list[dict[str, float]],
    ) -> list[dict[str, float]]:
        inside = [p for p in inside if p["x"] >= window_start_ms - 500]
        out: list[dict[str, float]] = []
        if y_at_start is not None:
            out.append({"x": window_start_ms, "y": y_at_start})
        for p in inside:
            if out and abs(p["x"] - out[-1]["x"]) < 500 and p["y"] == out[-1]["y"]:
                continue
            out.append(p)
        out = HomeAssistantClient._aggregate_5min(out)
        return HomeAssistantClient._expand_ha_step_points(out)

    @staticmethod
    def calendar_day_bounds() -> tuple[datetime, datetime, float, float]:
        tz = ZoneInfo("Europe/Amsterdam")
        now = datetime.now(tz)
        day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        return (
            day_start,
            day_end,
            day_start.timestamp() * 1000,
            day_end.timestamp() * 1000,
        )

    async def fetch_history_series(
        self,
        series: list[tuple[str, str, str]],
        hours: int = 24,
        *,
        for_power_chart: bool = False,
    ) -> tuple[list[dict[str, object]], dict[str, float] | None]:
        tz = ZoneInfo("Europe/Amsterdam")
        now = datetime.now(tz)
        x_axis: dict[str, float] | None = None
        if for_power_chart:
            day_start, _day_end, day_start_ms, day_end_ms = self.calendar_day_bounds()
            window_start = day_start
            window_start_ms = day_start_ms
            x_axis = {"min": day_start_ms, "max": day_end_ms}
        else:
            window_start = now - timedelta(hours=hours)
            window_start_ms = window_start.timestamp() * 1000

        ids = ",".join(s[0] for s in series)

        pre_raw: list | None = None
        if for_power_chart:
            pre_from = window_start - timedelta(days=7)
            end_iso = quote(window_start.isoformat(timespec="seconds"))
            pre_start_iso = quote(pre_from.isoformat(timespec="seconds"))
            pre_path = (
                f"/api/history/period/{pre_start_iso}"
                f"?filter_entity_id={ids}&end_time={end_iso}"
                f"&minimal_response&no_attributes=true"
            )
            pre_raw = await self._get_json(pre_path)
            if not isinstance(pre_raw, list):
                pre_raw = None

        start_iso = quote(window_start.isoformat(timespec="seconds"))
        path = (
            f"/api/history/period/{start_iso}"
            f"?filter_entity_id={ids}&minimal_response&no_attributes=true"
        )
        raw = await self._get_json(path)
        if not isinstance(raw, list):
            return [], x_axis

        out: list[dict[str, object]] = []
        for idx, (eid, label, color) in enumerate(series):
            bucket = raw[idx] if idx < len(raw) else []
            points = self._parse_history_bucket(bucket)
            if for_power_chart:
                pre_bucket = pre_raw[idx] if pre_raw and idx < len(pre_raw) else []
                pre_points = self._parse_history_bucket(pre_bucket)
                y0 = self._state_at_window_start(pre_points, window_start_ms)
                points = self._build_step_series(window_start_ms, y0, points)
            else:
                points = self._downsample(points)
            out.append(
                {
                    "label": label,
                    "entity_id": eid,
                    "borderColor": color,
                    "backgroundColor": color,
                    "data": points,
                }
            )
        return out, x_axis

    async def fetch_price_bars_24h(self) -> list[dict[str, object]]:
        """Day-ahead bars from sensor.sessy_dynamisch_plan (zoals HA apex chart)."""
        raw = await self._get_json("/api/states/sensor.sessy_dynamisch_plan")
        if not isinstance(raw, dict):
            return await self._fetch_price_history_fallback()

        attrs = raw.get("attributes") or {}
        bars = attrs.get("bars")
        rows: list[tuple[float, float, str]] = []
        if isinstance(bars, list) and bars:
            for b in bars:
                if not isinstance(b, (list, tuple)) or len(b) < 2:
                    continue
                t_raw, price = b[0], b[1]
                mode = str(b[2]) if len(b) > 2 else "i"
                t_ms = float(t_raw) * 1000 if float(t_raw) < 1e12 else float(t_raw)
                try:
                    rows.append((t_ms, float(price), mode))
                except (TypeError, ValueError):
                    continue
        else:
            slots = attrs.get("slots")
            if isinstance(slots, list):
                for s in slots:
                    if not isinstance(s, dict):
                        continue
                    iso = s.get("start_iso")
                    if not iso:
                        continue
                    try:
                        dt = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
                        mode = s.get("mode", "idle")
                        m = (
                            "c"
                            if mode == "charge"
                            else "d"
                            if mode == "discharge"
                            else "i"
                        )
                        rows.append(
                            (dt.timestamp() * 1000, float(s.get("price_eur", 0)), m)
                        )
                    except (TypeError, ValueError):
                        continue

        if not rows:
            return await self._fetch_price_history_fallback()

        _, _day_end, day_start_ms, day_end_ms = self.calendar_day_bounds()
        rows = [r for r in rows if day_start_ms <= r[0] < day_end_ms]

        colors = {"c": "#43a047", "d": "#fb8c00", "i": "#5c6bc0"}
        return [
            {
                "x": t,
                "y": p,
                "backgroundColor": colors.get(m, colors["i"]),
            }
            for t, p, m in rows
        ]

    async def _fetch_price_history_fallback(self) -> list[dict[str, object]]:
        series, _x = await self.fetch_history_series(
            [
                ("sensor.sessy_inkoopprijs", "Inkoop (engine)", "#42a5f5"),
            ],
            hours=24,
        )
        if not series:
            return []
        data = series[0].get("data") or []
        return [
            {"x": p["x"], "y": p["y"], "backgroundColor": "#42a5f5"} for p in data
        ]

    async def push_factuur_confirm(
        self,
        form: FactuurFormValues,
        p1: P1MonthTotals,
        sessy_winst_eur: float,
    ) -> None:
        validate_factuur_numbers(form)
        month = form.factuur_maand.strip()
        if month != p1.month:
            raise ValueError(
                f"Factuurmaand {month} komt niet overeen met P1-maand {p1.month}"
            )

        vast_totaal = round(
            form.systeembeheer + form.levering + form.vermindering_eb, 2
        )
        sub_p1 = p1.netto_eur
        sub_excl = round(
            p1.import_eur - p1.export_eur + form.grid_rewards + vast_totaal, 2
        )
        btw = round(sub_excl * 0.21, 2)
        totaal_incl = round(sub_excl + btw, 2)

        await self.set_text("input_text.tibber_factuur_maand", month)
        await self.set_text("input_text.factuur_snap_periode", month)
        if form.factuur_periode.strip():
            await self.set_text(
                "input_text.tibber_factuur_periode", form.factuur_periode.strip()
            )

        await self.set_number(
            "input_number.tibber_grid_rewards_maand", form.grid_rewards
        )
        await self.set_number(
            "input_number.tibber_systeembeheer_maand", form.systeembeheer
        )
        await self.set_number("input_number.tibber_levering_maand", form.levering)
        await self.set_number(
            "input_number.tibber_vermindering_eb_maand", form.vermindering_eb
        )

        await self.set_number(
            "input_number.tibber_ref_import_excl", form.ref_import_excl
        )
        await self.set_number(
            "input_number.tibber_ref_export_credit_excl", form.ref_export_credit_excl
        )
        await self.set_number(
            "input_number.tibber_ref_grid_rewards_excl", form.ref_grid_rewards_excl
        )
        await self.set_number("input_number.tibber_ref_vast_excl", form.ref_vast_excl)
        await self.set_number(
            "input_number.tibber_ref_totaal_incl_btw", form.ref_totaal_incl_btw
        )
        await self.set_number(
            "input_number.tibber_ref_import_kwh", form.ref_import_kwh
        )
        await self.set_number(
            "input_number.tibber_ref_export_kwh", form.ref_export_kwh
        )

        await self.set_number("input_number.factuur_snap_import_excl", p1.import_eur)
        await self.set_number("input_number.factuur_snap_export_excl", p1.export_eur)
        await self.set_number("input_number.factuur_snap_import_kwh", p1.import_kwh)
        await self.set_number("input_number.factuur_snap_export_kwh", p1.export_kwh)
        await self.set_number("input_number.factuur_snap_netto", p1.netto_eur)
        await self.set_number("input_number.factuur_snap_grid", form.grid_rewards)
        await self.set_number("input_number.factuur_snap_vast", vast_totaal)
        await self.set_number("input_number.factuur_snap_subtotaal_excl", sub_p1)
        await self.set_number("input_number.factuur_snap_btw", btw)
        await self.set_number("input_number.factuur_snap_totaal_incl", totaal_incl)

        await self.set_text("input_text.sessy_snap_winst_maand", month)
        await self.set_number("input_number.sessy_snap_winst_eur", sessy_winst_eur)