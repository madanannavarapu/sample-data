"""
Unified report orchestration (SPEC 8 Phase 3 P2).
===============================================
Coordinator only: builds one ReportContext, feeds the existing engines,
and assembles JSON-safe sections with per-section status. No astrology
rules, remedy logic, or provenance mappings live here.

Presentation mappings that mirror route serializers (dasha effects
normalization, dasha classification, remedy entry assembly, priority and
BPHS-chapter labels) are intentionally duplicated in miniature rather than
extracted: the P2 file-change limit forbids touching existing routes, so
extraction is deferred. Each such spot is marked ADAPTER. Engine calls are
never duplicated: shared values come from ReportContext exactly once.
"""

from dataclasses import fields, is_dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from .astronomical import Location, Status
from .birth_facts import build_birth_facts
from .birth_rule_projection import evaluate_birth_facts
from .constants import DASHA_MEANINGS, PLANET_MEANINGS, PLANET_NAMES, RASHI_NAMES, SIGN_LORDS, TRANSIT_EFFECTS, House, Planet
from .context_filter import ContextFilter, FilteringContext, FilteringSummary
from .dasha import VimshottariDasha
from .derived_logic import derived_remedy_resolution
from .muhurta_engine import MuhurtaEngine
from .panchanga_engine import PanchangaEngine
from .procedure_engine import ProcedureResolver, _DEFERRED_FIELDS, _RESOLVABLE_FIELDS, merge_procedures
from .remedies import RemediesDatabase
from .remedy_intelligence import RemedyIntelligence
from .remedy_router import RemedyRouter
from .report_context import ReportContext, build_report_context
from .scripture_grounding import claim_metadata
from .source_evidence import BPHS_87_4_13_PROCEDURE_CLAIM

REPORT_VERSION = "1"

# ADAPTER (mirrors /api/dasha): DASHA_MEANINGS stores comma-separated
# strings; API consumers need arrays.
def _effect_list(meaning: Dict[str, Any]) -> List[str]:
    eff = meaning.get("effects", [])
    if isinstance(eff, str):
        return [e.strip() for e in eff.split(",") if e.strip()]
    return list(eff)


# ADAPTER (mirrors /api/dasha classify_dasha): presentation labels only.
_BENEFICIAL = {"JUPITER", "VENUS", "MERCURY", "MOON"}
_MALEFIC = {"SATURN", "MARS", "RAHU", "KETU"}


def _classify_dasha(planet_enum) -> Tuple[str, str]:
    key = planet_enum.name if hasattr(planet_enum, "name") else str(planet_enum)
    if key in _BENEFICIAL:
        return "Good Period (Manchi Dasha)", "Shubha Dasha"
    if key in _MALEFIC:
        return "Challenging Period (Kashtamaina Dasha)", "Ashubha Dasha"
    return "Neutral Period (Madhyastha Dasha)", "Tatastha Dasha"


def _planet_nature(planet: Planet) -> str:
    if planet in _BENEFICIAL:
        return "Benefic"
    if planet in _MALEFIC:
        return "Malefic"
    return "Mixed"


def _build_dasha_timeline(mahadashas: List[Any], current_md_planet: Any, now: datetime) -> Dict[str, Dict]:
    """Build dasha status for all 9 planets."""
    lookup = {d.planet: d for d in mahadashas}
    timeline: Dict[str, Dict] = {}
    for planet in Planet:
        dp = lookup.get(planet)
        if dp is None:
            timeline[planet.name] = {"status": "future", "start": None, "end": None, "years": None}
        elif dp.planet == current_md_planet:
            timeline[planet.name] = {"status": "current", "start": str(dp.start_date), "end": str(dp.end_date), "years": dp.years}
        elif dp.start_date > now:
            timeline[planet.name] = {"status": "upcoming", "start": str(dp.start_date), "end": str(dp.end_date), "years": dp.years}
        elif dp.end_date < now:
            timeline[planet.name] = {"status": "past", "start": str(dp.start_date), "end": str(dp.end_date), "years": dp.years}
        else:
            timeline[planet.name] = {"status": "active", "start": str(dp.start_date), "end": str(dp.end_date), "years": dp.years}
    return timeline


# ADAPTER (mirrors /api/remedies + /api/procedures presentation labels).
_PRIORITY_SANSKRIT = {"high": "Pradhana", "medium": "Madhyama", "low": "Hina",
                      "primary": "Pradhana", "supporting": "Madhyama", "contextual": "Madhyama"}
_BPHS_CH = {"Sun": "5", "Moon": "35", "Mars": "36", "Mercury": "5",
            "Jupiter": "5", "Venus": "37", "Saturn": "45",
            "Rahu": "38", "Ketu": "38"}


def _names():
    # Local import: app helpers are the single source of display names;
    # imported at call time so report.py never creates an import cycle.
    from vedic_astrology.web.app import (
        hindi_planet,
        hindi_rashi,
        planet_name,
        rashi_name,
        serialize_planet_position,
    )
    return planet_name, hindi_planet, rashi_name, hindi_rashi, serialize_planet_position


def _json_safe(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.name
    if is_dataclass(value):
        return {f.name: _json_safe(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if hasattr(value, "__dict__"):
        return {k: _json_safe(v) for k, v in vars(value).items() if not k.startswith("_")}
    return str(value)


def _age_years(birth_dt: datetime) -> int:
    """Completed years between a naive birth datetime and now."""
    now = datetime.now()
    return now.year - birth_dt.year - ((now.month, now.day) < (birth_dt.month, birth_dt.day))


def _functional_sets(chart) -> Tuple[set, set]:
    """Functional benefics/malefics from whole-sign house lords.

    benefic = lord of 1/5/9; malefic = lord of 3/6/11 that is not also a
    benefic lord (a planet ruling both a trikona and a dusthana is not a pure
    functional malefic, so it is left neutral).
    """
    benefics, malefics = set(), set()
    for house, bucket in (
        (House.FIRST, benefics), (House.FIFTH, benefics), (House.NINTH, benefics),
        (House.THIRD, malefics), (House.SIXTH, malefics), (House.ELEVENTH, malefics),
    ):
        hd = chart.houses.get(house.value) if hasattr(chart, "houses") else None
        if hd is not None and hd.sign_lord is not None:
            bucket.add(hd.sign_lord)
    return benefics, malefics - benefics


def _event_time(evt) -> Optional[str]:
    if evt is not None and evt.status is Status.AVAILABLE and evt.datetime_local:
        return evt.datetime_local.strftime("%H:%M")
    return None


def _window_span(w) -> Optional[str]:
    if w.status is not Status.AVAILABLE or not w.start_local or not w.end_local:
        return None
    return "{} - {}".format(w.start_local.strftime("%H:%M"), w.end_local.strftime("%H:%M"))


def _window_dict(w) -> Dict[str, Any]:
    return {
        "status": w.status.value if hasattr(w.status, "value") else str(w.status),
        "start_time": w.start_local.strftime("%H:%M") if w.start_local else None,
        "end_time": w.end_local.strftime("%H:%M") if w.end_local else None,
        "convention": w.convention,
    }


class ReportBuildError(Exception):
    """ReportContext itself failed (engine failure, not invalid input)."""


# ---------------------------------------------------------------------------
# Section builders (each: existing engine outputs -> JSON-safe dicts)
# ---------------------------------------------------------------------------

def _chart_section(ctx: ReportContext) -> Dict[str, Any]:
    planet_name, hindi_planet, rashi_name, hindi_rashi, serialize_planet_position = _names()
    chart = ctx.chart
    order = ["SUN", "MOON", "MARS", "MERCURY", "JUPITER", "VENUS", "SATURN", "RAHU", "KETU"]
    by_name = {}
    for enum_member, pos in chart.planet_positions.items():
        by_name[enum_member.name] = pos
    planets = [serialize_planet_position(by_name[n]) for n in order if n in by_name]
    moon_pos = chart.planet_positions.get(Planet.MOON, None)
    asc = chart.ascendant
    houses = {
        str(num): {"sign": rashi_name(h.sign), "sign_lord": planet_name(h.sign_lord)}
        for num, h in chart.houses.items()
    }
    return {
        "planets": planets,
        "ascendant": {
            "sign": rashi_name(asc.sign),
            "sign_sanskrit": hindi_rashi(asc.sign),
            "degree": asc.degree,
            "minute": asc.minute,
            "nakshatra": asc.nakshatra.name if asc.nakshatra else None,
            "nakshatra_pada": asc.nakshatra_pada,
        },
        "houses": houses,
        "moon_sign": rashi_name(moon_pos.sign) if moon_pos else None,
        "moon_sign_lord": planet_name(SIGN_LORDS[moon_pos.sign]) if moon_pos else None,
        "moon_nakshatra": {
            "name": ctx.moon_nakshatra.name,
            "pada": ctx.moon_nakshatra.pada,
            "lord": planet_name(ctx.moon_nakshatra.lord),
        },
        "conjunctions": [
            {"planet1": planet_name(a), "planet2": planet_name(b), "strength": round(s, 4)}
            for a, b, s in chart.conjunctions
        ],
        "oppositions": [
            {"planet1": planet_name(a), "planet2": planet_name(b), "strength": round(s, 4)}
            for a, b, s in chart.oppositions
        ],
    }


def _dasha_section(ctx: ReportContext) -> Dict[str, Any]:
    planet_name, hindi_planet, _, _, _ = _names()
    dasha_calc = VimshottariDasha()
    out_md = []
    for md in ctx.mahadashas:
        meaning = DASHA_MEANINGS.get(md.planet, {})
        cl, cl_sk = _classify_dasha(md.planet)
        status = "good" if "Good" in cl else "challenging" if "Challenging" in cl else "neutral"
        entry = {
            "planet": planet_name(md.planet),
            "planet_sanskrit": hindi_planet(md.planet),
            "start_date": md.start_date.strftime("%Y-%m-%d"),
            "end_date": md.end_date.strftime("%Y-%m-%d"),
            "years": md.years,
            "meaning": meaning.get("meaning", ""),
            "nature": meaning.get("nature", ""),
            "effects": _effect_list(meaning),
            "classification": cl,
            "classification_sanskrit": cl_sk,
            "status": status,
            "is_current": ctx.current_mahadasha is not None and md is ctx.current_mahadasha,
        }
        if entry["is_current"]:
            ads = []
            for ad in dasha_calc.calculate_antardashas(md):
                ad_meaning = DASHA_MEANINGS.get(ad.antardasha_lord, {})
                ad_cl, ad_cl_sk = _classify_dasha(ad.antardasha_lord)
                ads.append({
                    "planet": planet_name(ad.antardasha_lord),
                    "planet_sanskrit": hindi_planet(ad.antardasha_lord),
                    "start_date": ad.start_date.strftime("%Y-%m-%d"),
                    "end_date": ad.end_date.strftime("%Y-%m-%d"),
                    "years": round(ad.years, 2),
                    "meaning": ad_meaning.get("meaning", ""),
                    "nature": ad_meaning.get("nature", ""),
                    "classification": ad_cl,
                    "classification_sanskrit": ad_cl_sk,
                    "status": "good" if "Good" in ad_cl else "challenging" if "Challenging" in ad_cl else "neutral",
                    "is_current": (
                        ctx.current_antardasha is not None
                        and ad.antardasha_lord == ctx.current_antardasha.antardasha_lord
                        and ad.start_date == ctx.current_antardasha.start_date
                    ),
                })
            entry["antardashas"] = ads
        out_md.append(entry)

    current = None
    if ctx.current_mahadasha is not None:
        md = ctx.current_mahadasha
        meaning = DASHA_MEANINGS.get(md.planet, {})
        current = {
            "mahadasha": planet_name(md.planet),
            "mahadasha_sanskrit": hindi_planet(md.planet),
            "start_date": md.start_date.strftime("%Y-%m-%d"),
            "end_date": md.end_date.strftime("%Y-%m-%d"),
            "meaning": meaning.get("meaning", ""),
            "nature": meaning.get("nature", ""),
            "effects": _effect_list(meaning),
        }
        if ctx.current_antardasha is not None:
            ad = ctx.current_antardasha
            ad_meaning = DASHA_MEANINGS.get(ad.antardasha_lord, {})
            current.update({
                "antardasha": planet_name(ad.antardasha_lord),
                "antardasha_sanskrit": hindi_planet(ad.antardasha_lord),
                "ad_start": ad.start_date.strftime("%Y-%m-%d"),
                "ad_end": ad.end_date.strftime("%Y-%m-%d"),
                "ad_meaning": ad_meaning.get("meaning", ""),
                "ad_effects": _effect_list(ad_meaning),
            })

    dashalu_current = None
    if ctx.current_mahadasha is not None:
        cl, cl_sk = _classify_dasha(ctx.current_mahadasha.planet)
        dashalu_current = {
            "mahadasha": planet_name(ctx.current_mahadasha.planet),
            "classification": cl,
            "classification_sanskrit": cl_sk,
            "reasons": _effect_list(DASHA_MEANINGS.get(ctx.current_mahadasha.planet, {})),
        }
        if ctx.current_antardasha is not None:
            ad_cl, ad_cl_sk = _classify_dasha(ctx.current_antardasha.antardasha_lord)
            dashalu_current.update({
                "antardasha": planet_name(ctx.current_antardasha.antardasha_lord),
                "ad_classification": ad_cl,
                "ad_classification_sanskrit": ad_cl_sk,
                "ad_reasons": _effect_list(DASHA_MEANINGS.get(ctx.current_antardasha.antardasha_lord, {})),
            })

    return {"mahadashas": out_md, "current_dasha": current, "dashalu": {"current": dashalu_current}}


def _yoga_section(ctx: ReportContext) -> Dict[str, Any]:
    planet_name, _, _, _, _ = _names()
    return {
        "yogas": [
            {
                "name": y.name,
                "yoga_type": y.yoga_type.name if hasattr(y.yoga_type, "name") else str(y.yoga_type),
                "description": y.description,
                "planets": [planet_name(p) for p in y.planets_involved],
                "houses": [h.value if hasattr(h, "value") else h for h in y.houses_involved],
                "strength": y.strength,
                "effects": list(y.effects),
                "is_beneficial": y.is_beneficial,
            }
            for y in ctx.yogas
        ]
    }


def _dosha_section(ctx: ReportContext) -> Dict[str, Any]:
    planet_name, _, _, _, _ = _names()
    return {
        "doshas": [
            {
                "name": d.name,
                "severity": d.severity,
                "description": d.description,
                "planets": [planet_name(p) for p in d.planets_involved],
                "houses": [h.value if hasattr(h, "value") else h for h in d.houses_involved],
                "effects": list(d.effects),
                "remedies": list(d.remedies),
                "is_present": d.is_present,
            }
            for d in ctx.doshas
        ]
    }


def _birth_facts_section(aware_dt, location: Location) -> Dict[str, Any]:
    facts = build_birth_facts(aware_dt, location)
    result = evaluate_birth_facts(facts)
    rule = result.to_dict()
    if rule.get("claim_id"):
        rule["claim_metadata"] = claim_metadata(rule["claim_id"])
    return {"facts": _json_safe(facts), "rules": [rule]}


def _panchanga_data(aware_dt, location: Location) -> Dict[str, Any]:
    r = PanchangaEngine().calculate(aware_dt, location)
    tithi_number = r.tithi.number - 15 if r.tithi.number > 15 else r.tithi.number
    tithi_base = r.tithi.name
    if tithi_base.startswith(r.tithi.paksha + " "):
        tithi_base = tithi_base[len(r.tithi.paksha) + 1:]
    return {
        "vara": r.vara.name,
        "tithi": "{} ({})".format(tithi_base, r.tithi.paksha),
        "tithi_number": tithi_number,
        "tithi_phase": r.tithi.paksha,
        "tithi_start_utc": r.tithi.start_utc.isoformat(),
        "tithi_end_utc": r.tithi.end_utc.isoformat(),
        "nakshatra": r.nakshatra.name,
        "nakshatra_pada": r.nakshatra.pada,
        "nakshatra_start_utc": r.nakshatra.start_utc.isoformat(),
        "nakshatra_end_utc": r.nakshatra.end_utc.isoformat(),
        "yoga": r.yoga.name,
        "yoga_start_utc": r.yoga.start_utc.isoformat(),
        "yoga_end_utc": r.yoga.end_utc.isoformat(),
        "karana": r.karana.name,
        "karana_start_utc": r.karana.start_utc.isoformat(),
        "karana_end_utc": r.karana.end_utc.isoformat(),
        "sunrise": _event_time(r.sunrise),
        "sunset": _event_time(r.sunset),
        "moonrise": _event_time(r.moonrise),
        "moonset": _event_time(r.moonset),
        "references": {
            "primary": "SPEC 8 PanchangaEngine — deterministic Vara, Tithi, Nakshatra, Yoga, Karana",
        },
    }


def _panchanga_section(aware_dt, location: Location) -> Dict[str, Any]:
    data = _panchanga_data(aware_dt, location)
    data["context"] = "birth"
    data["datetime"] = aware_dt.isoformat()
    try:
        now = datetime.now(ZoneInfo(location.timezone))
        today = _panchanga_data(now, location)
        today["datetime"] = now.isoformat()
        data["today"] = today
    except Exception as exc:
        data["today"] = {"error": str(exc) or exc.__class__.__name__}
    return data


def _muhurta_data(aware_dt, location: Location) -> Dict[str, Any]:
    m = MuhurtaEngine().calculate(aware_dt, location)
    return {
        "windows": [
            dict({"window": "brahma_muhurta"}, **_window_dict(m.brahma_muhurta)),
            dict({"window": "abhijit"}, **_window_dict(m.abhijit)),
        ],
        "factors": {
            "rahu_kala": _window_span(m.rahu_kalam),
            "yamaghanda": _window_span(m.yamaganda),
            "gulika_kala": _window_span(m.gulika),
        },
        "references": {
            "primary": "SPEC 8 MuhurtaEngine — Rahu Kalam, Yamaganda, Gulika, Abhijit, Brahma Muhurta",
        },
    }


def _in_window(dt, w) -> bool:
    if w.status is not Status.AVAILABLE or not w.start_local or not w.end_local:
        return False
    return w.start_local <= dt <= w.end_local


def _birth_muhurta_verdict(aware_dt, m) -> Dict[str, Any]:
    """Where the birth instant falls among the day's classical windows."""
    bad = [name for name, w in (
        ("rahu_kala", m.rahu_kalam),
        ("yamaghanda", m.yamaganda),
        ("gulika", m.gulika),
    ) if _in_window(aware_dt, w)]
    good = [name for name, w in (
        ("abhijit", m.abhijit),
        ("brahma_muhurta", m.brahma_muhurta),
    ) if _in_window(aware_dt, w)]
    if bad:
        verdict, reason = "inauspicious", "Birth falls in " + ", ".join(bad)
    elif good:
        verdict, reason = "auspicious", "Birth falls in " + ", ".join(good)
    else:
        verdict = "neutral"
        reason = "Birth is outside listed auspicious and inauspicious windows"
    return {
        "verdict": verdict,
        "reason": reason,
        "at": aware_dt.strftime("%H:%M"),
        "auspicious_windows": good,
        "inauspicious_windows": bad,
    }


def _muhurta_section(aware_dt, location: Location) -> Dict[str, Any]:
    m = MuhurtaEngine().calculate(aware_dt, location)
    data = _muhurta_data(aware_dt, location)
    data["context"] = "birth"
    data["datetime"] = aware_dt.isoformat()
    data["birth_muhurta"] = _birth_muhurta_verdict(aware_dt, m)
    try:
        now = datetime.now(ZoneInfo(location.timezone))
        today = _muhurta_data(now, location)
        today["datetime"] = now.isoformat()
        data["today"] = today
    except Exception as exc:
        data["today"] = {"error": str(exc) or exc.__class__.__name__}
    return data


_AVOID_TITHI = {4, 6, 8, 9, 12, 14, 30}
_GOOD_TITHI = {2, 3, 5, 7, 10, 11, 13}
_AVOID_YOGA = {"Shula", "Ganda", "Vyaghata", "Vajra", "Vyatipata"}
_AVOID_KARANA = {"Vishti"}
_AVOID_NAKSHATRA = {"Ardra", "Ashlesha", "Jyeshtha", "Mula",
                    "Purva Ashadha", "Purva Bhadrapada"}


def _abs_tithi(number: int, phase: str) -> int:
    if phase == "Krishna":
        return 30 if number >= 15 else number + 15
    return number


def _daily_activities(p: Dict[str, Any]) -> Dict[str, Any]:
    avoid: List[str] = []
    good: List[str] = []
    n = _abs_tithi(int(p.get("tithi_number") or 0), p.get("tithi_phase") or "Shukla")
    if n in _AVOID_TITHI:
        avoid.append("New beginnings, marriage, registrations (Tithi {})".format(p.get("tithi", "")))
    if n in _GOOD_TITHI and (p.get("tithi_phase") == "Shukla"):
        good.append("Important work, purchases (auspicious Shukla Tithi)")
    yoga = p.get("yoga") or ""
    if yoga in _AVOID_YOGA:
        avoid.append("Starting ventures (Ashubha Yoga {})".format(yoga))
    if p.get("karana") in _AVOID_KARANA:
        avoid.append("Important work (Karana Vishti / Bhadra)")
    nak = p.get("nakshatra") or ""
    if nak in _AVOID_NAKSHATRA:
        avoid.append("New beginnings (inauspicious Nakshatra {})".format(nak))
    if not good:
        good.append("Puja, japa, charity, study")
    if not avoid:
        avoid.append("Rahu Kalam / Yamaganda / Gulika windows only (see Muhurta)")
    return {"good": good, "avoid": avoid}


def _hm_add(hhmm: Optional[str], hours: int) -> Optional[str]:
    if not hhmm or ":" not in str(hhmm):
        return None
    h, m = map(int, str(hhmm).split(":")[:2])
    return "{:02d}:{:02d}".format((h + hours) % 24, m)


def _hm_mid(a: Optional[str], b: Optional[str]) -> Optional[str]:
    if not a or not b or ":" not in str(a) or ":" not in str(b):
        return None
    ah, am = map(int, str(a).split(":")[:2])
    bh, bm = map(int, str(b).split(":")[:2])
    mid = ((ah * 60 + am) + (bh * 60 + bm)) // 2
    return "{:02d}:{:02d}".format((mid // 60) % 24, mid % 60)


_FASTING_DETAIL = {
    "Ekadashi": {
        "scope": "full_day",
        "practice": "Fast till next-day sunrise or sunset; chant Vishnu/Venkateswara names; evening katha",
        "deity": "Vishnu",
    },
    "Pradosh": {
        "scope": "twilight",
        "practice": "Light fruit/milk fast till sunset; Shiva puja during pradosh kaal (sunset to sunset+1h); 108x Om Namah Shivaya",
        "deity": "Shiva",
    },
    "Amavasya": {
        "scope": "full_day",
        "practice": "Tarpana/ancestor rites; avoid new beginnings; simple sattvic food",
        "deity": "ancestors",
    },
    "Purnima": {
        "scope": "full_day",
        "practice": "Satyanarayana puja or charity; moonrise viewing; sweet offering",
        "deity": "Satyanarayana",
    },
}


def _fasting_flag(p: Dict[str, Any]) -> Optional[Dict[str, str]]:
    num = int(p.get("tithi_number") or 0)
    phase = p.get("tithi_phase") or ""
    ftype = None
    basis = None
    if num == 11:
        ftype, basis = "Ekadashi", "11th tithi — fasting day"
    elif num == 13:
        ftype, basis = "Pradosh", "13th tithi — Pradosh vrat"
    elif num == 15 and phase == "Krishna":
        ftype, basis = "Amavasya", "New Moon — no-moon day"
    elif num == 15 and phase == "Shukla":
        ftype, basis = "Purnima", "Full Moon day"
    if not ftype:
        return None
    d = _FASTING_DETAIL[ftype]
    return {"type": ftype, "basis": basis, "scope": d["scope"], "practice": d["practice"], "deity": d["deity"]}


_WEEKDAY_VRAT = {
    "Monday": "Somvar — Shiva",
    "Tuesday": "Mangalvar — Hanuman",
    "Wednesday": "Budhvar — Ganesha",
    "Thursday": "Guruvar — Vishnu",
    "Friday": "Shukravar — Lakshmi",
    "Saturday": "Shanivar — Shani",
    "Sunday": "Ravivar — Surya",
}

_WEEKDAY_PRACTICE = {
    "Monday": "Shiva abhishek or white-clad fast; chant Om Namah Shivaya",
    "Tuesday": "Hanuman Chalisa; red-clad; avoid conflicts",
    "Wednesday": "Ganesha puja; green offerings; feed cows",
    "Thursday": "Vishnu/Tulsi puja; yellow attire; Vishnu Sahasranama; Jupiter (Guru) worship for wisdom",
    "Friday": "Lakshmi puja; white/sweet offerings; gold/metal charity",
    "Saturday": "Shani puja; sesame oil lamp; serve the elderly; black/blue cloth",
    "Sunday": "Surya puja at sunrise; wheat/jaggery charity; red cloth",
}


def _day_summary(p: Dict[str, Any], fasting: Optional[Dict[str, str]], vrat: Optional[str]) -> List[str]:
    day = p.get("vara") or ""
    lines: List[str] = []
    if fasting and vrat:
        day_short = vrat.split("—")[0].strip()
        weekday_deity = vrat.split("—")[-1].strip()
        combined = f"{day_short} {fasting['type']} Vrat"
        lines.append(
            f"Combined observance: {combined} — {fasting['basis']} falls on {day}, so primary rituals honour "
            f"{fasting['deity']} while the weekday also allows {weekday_deity} worship."
        )
    elif fasting:
        lines.append(f"Fasting: {fasting['type']} — {fasting['basis']}")
    if fasting:
        scope_label = "Full-day fast" if fasting["scope"] == "full_day" else "Twilight/fast-until-sunset observance"
        lines.append(f"{scope_label}: {fasting['practice']}")
    if vrat:
        lines.append(f"Weekday vrat ({day}): {vrat} — {_WEEKDAY_PRACTICE.get(day, '')}")
    if not lines:
        lines.append("General day: keep dinacharya schedule; worship the weekday deity.")
    return lines[:3]


_HORA_SEQUENCE = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]
_HORA_QUALITY = {"Sun": "mixed", "Moon": "good", "Mars": "bad", "Mercury": "good",
                 "Jupiter": "good", "Venus": "good", "Saturn": "bad"}
_WEEKDAY_HORA_LORD = {
    "Sunday": "Sun", "Monday": "Moon", "Tuesday": "Mars", "Wednesday": "Mercury",
    "Thursday": "Jupiter", "Friday": "Venus", "Saturday": "Saturn",
}


def _hm_to_min(hhmm: Optional[str]) -> Optional[int]:
    if not hhmm or ":" not in str(hhmm):
        return None
    h, m = map(int, str(hhmm).split(":")[:2])
    return h * 60 + m


def _min_to_hm(mins: float) -> str:
    total = int(round(mins)) % (24 * 60)
    return "{:02d}:{:02d}".format(total // 60, total % 60)


def _hora_windows(sunrise: Optional[str], sunset: Optional[str], vara: str) -> List[Dict[str, str]]:
    s, e = _hm_to_min(sunrise), _hm_to_min(sunset)
    if s is None or e is None or e <= s:
        return []
    first_lord = _WEEKDAY_HORA_LORD.get(vara, "Sun")
    start_idx = _HORA_SEQUENCE.index(first_lord)
    step = (e - s) / 12.0
    out = []
    for i in range(12):
        lord = _HORA_SEQUENCE[(start_idx + i) % 7]
        quality = _HORA_QUALITY.get(lord, "mixed")
        out.append({
            "lord": lord,
            "start": _min_to_hm(s + i * step),
            "end": _min_to_hm(s + (i + 1) * step),
            "quality": quality,
            "action": _HORA_ACTION[quality],
        })
    return out


_CHOGHADIYA_LABELS = ["Udveg", "Char", "Labh", "Amrit", "Kaal", "Shubh", "Rog"]
_CHOGHADIYA_START = {
    "Sunday": "Udveg", "Monday": "Amrit", "Tuesday": "Rog", "Wednesday": "Kaal",
    "Thursday": "Shubh", "Friday": "Char", "Saturday": "Labh",
}
_CHOGHADIYA_GOOD = {"Labh", "Amrit", "Shubh"}
_CHOGHADIYA_BAD = {"Udveg", "Rog", "Kaal"}


def _choghadiya(sunrise: Optional[str], sunset: Optional[str], vara: str) -> List[Dict[str, str]]:
    s, e = _hm_to_min(sunrise), _hm_to_min(sunset)
    if s is None or e is None or e <= s:
        return []
    start_label = _CHOGHADIYA_START.get(vara, "Udveg")
    start_idx = _CHOGHADIYA_LABELS.index(start_label)
    step = (e - s) / 8.0
    out = []
    for i in range(8):
        label = _CHOGHADIYA_LABELS[(start_idx + i) % 7]
        quality = "good" if label in _CHOGHADIYA_GOOD else ("bad" if label in _CHOGHADIYA_BAD else "neutral")
        out.append({
            "label": label,
            "start": _min_to_hm(s + i * step),
            "end": _min_to_hm(s + (i + 1) * step),
            "quality": quality,
            "action": _CHOGHADIYA_ACTION[quality],
        })
    return out


def _transit_note(now, lat: float, lon: float, moon_sign) -> Optional[Dict[str, Any]]:
    from .transits import TransitPredictor
    t = TransitPredictor().get_current_transits(now, lat, lon)
    notes = []
    actions = []
    # ponytail: pos.house is None from calculate_all_planets — gochar house from natal Moon
    moon_idx = int(moon_sign.value) if moon_sign is not None else None
    db = RemediesDatabase()
    for pl in (Planet.JUPITER, Planet.SATURN):
        pos = t.positions.get(pl)
        if not pos or moon_idx is None:
            continue
        house = ((int(pos.sign.value) - moon_idx) % 12) + 1
        eff = TRANSIT_EFFECTS.get(pl, {}).get(house)
        if not eff:
            continue
        sign_name = RASHI_NAMES.get(pos.sign, ("", "?"))[1]
        pname = PLANET_NAMES.get(pl, ("", str(pl)))[1]
        notes.append(f"{pname} in {sign_name} (house {house} from Moon): {eff}")
        remedy = db.get_remedy(pl)
        if remedy:
            parts = []
            if remedy.mantras:
                parts.append("chant " + remedy.mantras[0])
            if remedy.donations:
                parts.append("donate " + remedy.donations[0])
            if remedy.seva.get("items"):
                parts.append("seva: " + remedy.seva["items"])
            if parts:
                actions.append(f"{pname}: " + " · ".join(parts))
    if not notes:
        return None
    return {"notes": notes, "actions": actions,
            "basis": "BPHS gochar effects of Jupiter/Saturn from natal Moon; remedies from RemediesDatabase"}


def _daily_schedule(p: Dict[str, Any], m: Dict[str, Any]) -> Dict[str, Any]:
    windows = {w.get("window"): w for w in (m.get("windows") or [])}
    brahma = (windows.get("brahma_muhurta") or {})
    abhijit = (windows.get("abhijit") or {}).get("start_time")
    sunrise = p.get("sunrise")
    sunset = p.get("sunset")
    return {
        "wake": brahma.get("start_time"),
        "puja": sunrise,
        "meditation": abhijit,
        "sleep": _hm_add(sunset, 4),
        "sandhya": {
            "pratah": {"start": brahma.get("end_time"), "end": sunrise},
            "madhyahna": {"start": _hm_mid(sunrise, sunset), "end": _hm_mid(sunrise, sunset)},
            "sayam": {"start": sunset, "end": _hm_add(sunset, 1)},
        },
        "surya_namaskar": {"start": sunrise, "end": _hm_add(sunrise, 1)},
        "sunset_puja": {"start": sunset, "end": _hm_add(sunset, 1)},
        "basis": "Wake at Brahma Muhurta, puja at sunrise, meditation at Abhijit, sleep ~4h after sunset; Sandhya from classical dinacharya windows",
    }


_WEEKDAY_PLANET = {
    "Sunday": Planet.SUN, "Monday": Planet.MOON, "Tuesday": Planet.MARS,
    "Wednesday": Planet.MERCURY, "Thursday": Planet.JUPITER,
    "Friday": Planet.VENUS, "Saturday": Planet.SATURN,
}

_HORA_ACTION = {
    "good": "Start new work, purchases, meetings, travel, sign documents, puja",
    "mixed": "Routine tasks only; avoid major commitments",
    "bad": "No new beginnings; maintenance and ordinary work only",
}

_CHOGHADIYA_ACTION = {
    "good": "Auspicious for beginnings, travel, deals, celebrations",
    "neutral": "Ordinary tasks; mixed results for new work",
    "bad": "Inauspicious — postpone new work and travel",
}


def _daily_mantras(md_planet, vara: str = "") -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    db = RemediesDatabase()
    if md_planet:
        mantras = db.get_mantras(md_planet)
        if mantras:
            key = md_planet.name if hasattr(md_planet, "name") else str(md_planet)
            challenging = key in _MALEFIC
            count = 324 if challenging else 108
            name = PLANET_NAMES.get(md_planet, ("", key))[1]
            out.append({
                "planet": name,
                "mantra": mantras[0],
                "count": count,
                "malas": count // 108,
                "scope": "mahadasha",
                "basis": "Current Mahadasha lord {} — {} (same daily for the whole Mahadasha)".format(
                    name, "challenging period, 3 malas" if challenging else "1 mala"),
            })
    wp = _WEEKDAY_PLANET.get(vara)
    if wp:
        wmantras = db.get_mantras(wp)
        if wmantras:
            wname = PLANET_NAMES.get(wp, ("", str(wp)))[1]
            out.append({
                "planet": wname,
                "mantra": wmantras[0],
                "count": 108,
                "malas": 1,
                "scope": "daily",
                "basis": "Weekday lord for {} — 1 mala today only".format(vara),
            })
    return out


def _behavioral_remedies() -> List[Dict[str, Any]]:
    """Behavioral remedies (Karmic Realignment) for all 9 planets.

    Vedic astrology teaches that a planet strengthens when daily lifestyle
    matches its highest positive function. These are documented tradition,
    not personalization — every entry is self-contained and planet-specific.
    """
    return [
        {
            "planet": "Sun",
            "deity": "Lord Shiva / Agni",
            "karmic": "The Sun strengthens when you take leadership with integrity, "
            "speak truth, and act with authority. Avoid arrogance and "
            "unnecessary confrontation — unchecked ego burns the same way "
            "excess Sun energy does.",
            "ritual": "Sunday is the Sun's day. Offer water to the rising sun "
            "at dawn. Recite Om Hram Hreem Hraum Sah Suryaya Namaha (1 mala). "
            "Walking in early sunlight is itself the remedy.",
        },
        {
            "planet": "Moon",
            "deity": "Goddess Parvati / Gauri",
            "karmic": "The Moon strengthens through emotional balance, nurturing, "
            "and calm response to feelings. Hold onto resentment and the Moon "
            "turns turbulent — keep a gratitude practice and respond before reacting.",
            "ritual": "Monday is the Moon's day. Visit a temple or sit quietly. "
            "Recite Om Shram Shreem Shraum Sah Chandramase Namaha (1 mala). "
            "Cool foods and milk on Mondays help pacify excess lunar heat.",
        },
        {
            "planet": "Mars",
            "deity": "Lord Kartikeya",
            "karmic": "Mars strengthens through disciplined action and righteous "
            "physical effort. Unexpressed Mars energy turns to mental anxiety and "
            "arguments — consciously burn it through intense physical activity. "
            "Mars governs siblings: avoid fighting brothers and close male friends.",
            "ritual": "Tuesday is Mars's day. Visit a Hanuman temple. Light a "
            "jasmine oil lamp (Chameli ka tel). Avoid non-vegetarian food and "
            "alcohol. Donate red lentils (Masoor Dal) or jaggery. Recite Om Kling "
            "Kling Kling Sauh Mangalaya Namaha (1 mala).",
        },
        {
            "planet": "Mercury",
            "deity": "Lord Vishnu",
            "karmic": "Mercury strengthens through clear communication, steady "
            "learning, and mental agility. Lying, gossip, or scattered thinking "
            "feeds its shadow side — speak only what is true and helpful.",
            "ritual": "Wednesday is Mercury's day. Study something new. Recite Om "
            "Bram Breem Broum Sah Budhaya Namaha (1 mala). Writing and reading "
            "are the planet's natural remedies.",
        },
        {
            "planet": "Jupiter",
            "deity": "Lord Brahma / Indra",
            "karmic": "Jupiter strengthens through generosity, teaching, and "
            "spiritual practice. Hoarding knowledge or acting with greed blocks "
            "its flow — share freely, respect elders, and seek wisdom openly.",
            "ritual": "Thursday is Jupiter's day. Visit a temple or a guru. "
            "Recite Om Gram Greem Graum Sah Gurave Namaha (1 mala). "
            "Feed bananas or sweets to the needy as charity.",
        },
        {
            "planet": "Venus",
            "deity": "Goddess Lakshmi",
            "karmic": "Venus strengthens through beauty, harmony, and creative "
            "expression. Excess desire and comparison starve it — cultivate "
            "gratitude for what you have and surround yourself with beauty.",
            "ritual": "Friday is Venus's day. Light a diya with ghee. Recite Om "
            "Dram Dreem Droum Sah Shukraya Namaha (1 mala). Avoid luxury excess "
            "and practice generosity.",
        },
        {
            "planet": "Saturn",
            "deity": "Lord Yama / Lord Hanuman",
            "karmic": "Saturn strengthens through discipline, service, and patience "
            "through hardship. Resisting responsibility feeds its hardship — accept "
            "duty willingly, serve the elderly, and practice humility.",
            "ritual": "Saturday is Saturn's day. Visit a Hanuman temple. Recite Om "
            "Pram Preem Proum Sah Shanaishcharaya Namaha (1 mala). Feeding the "
            "poor or serving elders is the most powerful Saturn remedy.",
        },
        {
            "planet": "Rahu",
            "deity": "Goddess Durga",
            "karmic": "Rahu strengthens through detachment, spiritual seeking, and "
            "embracing the unconventional. Attachments, intoxicants, and obsessions "
            "feed its shadow side — practice letting go and seek hidden knowledge.",
            "ritual": "Recite Om Raam Rahave Namaha during Rahu hora. Avoid "
            "intoxicants and unnecessary screen time. Charity of black items "
            "(black sesame, black cloth) helps.",
        },
        {
            "planet": "Ketu",
            "deity": "Lord Ganesha",
            "karmic": "Ketu strengthens through spiritual detachment, selfless "
            "service, and surrender to a higher purpose. Clinging to the past or "
            "ego blocks its liberating energy — practice silence and release.",
            "ritual": "Recite Om Kem Ketave Namaha during Ketu hora. Meditate "
            "daily. Serve silently without expecting recognition. Charity of "
            "bronze or copper items is traditional.",
        },
    ]


def _chakra_connection(md_planet=None, ad_planet=None) -> List[Dict[str, Any]]:
    """The 7-chakra model: bija mantras, sense organs, action organs,
    physical glands, symptoms, commonly cited planets, and Mars grounding.

    The mars_note (Mars-specific grounding) is only included when Mars
    is the active Mahadasha or Antardasha lord, so the Daily Guide
    reflects the person's birth chart rather than showing every detail
    for every day.

    Caveat: the chakra-planet mapping is school-dependent (Tantric, Sahaja Yoga,
    and various Jyotish teachers assign different grahas to the same chakra).
    The table below uses a widely-cited Vedic/Jyotish correspondence, not a
    single fixed law. See the guide text for the full context.
    """
    active_planets = set()
    if md_planet:
        active_planets.add(md_planet)
    if ad_planet:
        active_planets.add(ad_planet)
    mars_active = Planet.MARS in active_planets
    return [
        {
            "name": "Muladhara (Root)",
            "location": "Base of spine; perineum (anus/cervix)",
            "element": "Earth (Prithvi)",
            "color": "Crimson / Deep Red",
            "bija": "LAM",
            "planet": "Mars (some: Saturn)",
            "function": "Grounding, survival, stability, courage",
            "symptoms": (
                "Lower-back/leg/foot pain, fear, insecurity, "
                "money/survival anxiety, chronic fatigue"
            ),
            "sense_organ": "Smell (Ghrana) — Nose",
            "action_organ": "Excretion (Payu) — Anus",
            "glands_organs": (
                "Adrenal glands, bones, teeth, feet, legs, "
                "immune system, colon"
            ),
            "metal_gemstone": "Iron/Panchdhatu (Saturn) or Copper (Mars); "
            "Red Coral (Moonga) or Blue Sapphire (Neelam)",
        },
        {
            "name": "Svadhisthana (Sacral)",
            "location": "Below navel; reproductive area",
            "element": "Water (Jala)",
            "color": "Orange",
            "bija": "VAM",
            "planet": "Venus (some: Moon)",
            "function": "Creativity, emotion, sexuality, pleasure",
            "symptoms": (
                "Lower-abdominal/reproductive issues, emotional numbness "
                "or mood swings, creative block"
            ),
            "sense_organ": "Taste (Rasa) — Tongue",
            "action_organ": "Elimination (Payu) — Genitals/Reproduction",
            "glands_organs": (
                "Gonads, reproductive organs, kidneys, bladder, "
                "uterus/prostate"
            ),
            "metal_gemstone": "Silver; Pearl (Moti)",
        },
        {
            "name": "Manipura (Solar Plexus)",
            "location": "Navel/upper abdomen",
            "element": "Fire (Agni)",
            "color": "Yellow",
            "bija": "RAM",
            "planet": "Sun (some: Mars)",
            "function": "Will, power, confidence, personal fire",
            "symptoms": (
                "Digestive problems, low self-esteem, indecision, "
                "weak core; when overactive: restlessness, heat, "
                "clenched jaw"
            ),
            "sense_organ": "Sight (Chakshu) — Eyes",
            "action_organ": "Movement (Pani) — Feet/legs",
            "glands_organs": (
                "Pancreas, liver, stomach, small intestine, "
                "adrenal medulla, solar plexus nerve plexus"
            ),
            "metal_gemstone": "Gold; Ruby (Manik)",
            "mars_note": (
                "How to handle active Mars/Solar-Plexus energy: "
                "1) Physical grounding — intense exercise or martial arts to burn "
                "the heat. 2) Breath grounding — 4-7-8 breathing (inhale 4s, hold "
                "7s, exhale 8s) to cool pitta. 3) Emotional re-routing — direct "
                "the anger into a task, not a person; channel it into cleaning, "
                "lifting, or building. 4) Mars governs siblings — avoid fighting "
                "brothers or close male friends today. The double-activation "
                "technique: chant the planet's bija (Om Mangalaya Namaha) "
                "together with the chakra's bija (RAM), visualizing Mars's red "
                "light at the navel."
            ) if mars_active else None,
        },
        {
            "name": "Anahata (Heart)",
            "location": "Center of chest",
            "element": "Air (Vayu)",
            "color": "Green",
            "bija": "YAM",
            "planet": "Moon (some: Sun/Jupiter)",
            "function": "Love, compassion, balance, harmony",
            "symptoms": (
                "Chest tightness, difficulty giving/receiving love, "
                "grudges, isolation"
            ),
            "sense_organ": "Touch (Sparsha) — Skin",
            "action_organ": "Grasping (Pani) — Hands",
            "glands_organs": (
                "Thymus, heart, lungs, circulatory system, "
                "upper back and shoulders"
            ),
            "metal_gemstone": "Silver/Platinum; Pearl (Moti) or Diamond",
        },
        {
            "name": "Vishuddha (Throat)",
            "location": "Throat",
            "element": "Ether/Sound (Akasha)",
            "color": "Blue",
            "bija": "HAM",
            "planet": "Mercury",
            "function": "Communication, truth, self-expression",
            "symptoms": (
                "Sore/thick throat, fear of speaking, social anxiety"
            ),
            "sense_organ": "Hearing (Shrotra) — Ears",
            "action_organ": "Speech (Vak) — Mouth/Tongue",
            "glands_organs": (
                "Thyroid, parathyroid, throat, neck, "
                "pharynx, larynx"
            ),
            "metal_gemstone": "Brass; Emerald (Panna)",
        },
        {
            "name": "Ajna (Third Eye)",
            "location": "Between eyebrows",
            "element": "Light (Tejas)",
            "color": "Indigo",
            "bija": "OM / AUM",
            "planet": "Jupiter (some: Sun/Moon)",
            "function": "Intuition, insight, wisdom, command",
            "symptoms": (
                "Brow headaches, sinus issues, brain fog, "
                "distrust of intuition"
            ),
            "sense_organ": "Mind/Thought (Manas) — Brain",
            "action_organ": "Command (Vakya) — Thought/Intention",
            "glands_organs": (
                "Pituitary gland, pineal gland, hypothalamus, "
                "brain, eyes"
            ),
            "metal_gemstone": "Gold; Yellow Sapphire (Pukhraj)",
        },
        {
            "name": "Sahasrara (Crown)",
            "location": "Top of head",
            "element": "Cosmic (Brahman)",
            "color": "Violet/white",
            "bija": "SO-HAM",
            "planet": "Ketu/Saturn (some: Sun)",
            "function": "Divine connection, enlightenment, unity",
            "symptoms": (
                "Migraines, sleep issues, feeling disconnected "
                "from purpose"
            ),
            "sense_organ": "Consciousness (Buddhi) — Pure awareness",
            "action_organ": "Surrender (Iccha) — Willlessness",
            "glands_organs": (
                "Pineal gland, cerebral cortex, "
                "entire nervous system"
            ),
            "metal_gemstone": "Platinum/White Gold; Cat's Eye (Lehsuniya)",
        },
    ]


def _chakra_gemstones(md_planet=None, ad_planet=None) -> List[Dict[str, Any]]:
    """Gemstone/metal/finger/day table per planet (the standard ratna table).

    The belief: a gemstone/metal of the matching planet captures and
    continuously channels that graha's radiation into the corresponding
    chakra. Wear on the traditional finger, ideally consecrated and on
    the planetary day. Blue Sapphire and Diamond are 'fast-acting' —
    traditionally worn only after a trial period under a qualified
    Jyotish guide, as an ill-suited stone is believed to over-stimulate.
    For physical or mental health, consult a doctor.
    """
    active = set()
    if md_planet:
        active.add(str(md_planet))
    if ad_planet:
        active.add(str(ad_planet))
    return [
        {
            "planet": "Sun",
            "gemstone": "Ruby (Manik)",
            "metal": "Gold",
            "finger": "Ring",
            "day": "Sunday",
            "mantra": "Om Hram Hreem Hraum Sah Suryaya Namaha",
            "active": "Sun" in active,
        },
        {
            "planet": "Moon",
            "gemstone": "Pearl (Moti)",
            "metal": "Silver",
            "finger": "Little",
            "day": "Monday",
            "mantra": "Om Shram Shreem Shraum Sah Chandramase Namaha",
            "active": "Moon" in active,
        },
        {
            "planet": "Mars",
            "gemstone": "Red Coral (Moonga)",
            "metal": "Copper",
            "finger": "Ring",
            "day": "Tuesday",
            "mantra": "Om Kling Kling Kling Sauh Mangalaya Namaha",
            "active": "Mars" in active,
        },
        {
            "planet": "Mercury",
            "gemstone": "Emerald (Panna)",
            "metal": "Brass",
            "finger": "Little",
            "day": "Wednesday",
            "mantra": "Om Bram Breem Broum Sah Budhaya Namaha",
        },
        {
            "planet": "Jupiter",
            "gemstone": "Yellow Sapphire (Pukhraj)",
            "metal": "Gold",
            "finger": "Index",
            "day": "Thursday",
            "mantra": "Om Gram Greem Graum Sah Gurave Namaha",
        },
        {
            "planet": "Venus",
            "gemstone": "Diamond / White Sapphire",
            "metal": "Silver/Platinum",
            "finger": "Ring/Middle",
            "day": "Friday",
            "mantra": "Om Dram Dreem Droum Sah Shukraya Namaha",
            "active": "Venus" in active,
        },
        {
            "planet": "Saturn",
            "gemstone": "Blue Sapphire (Neelam)",
            "metal": "Iron/Panchdhatu",
            "finger": "Middle",
            "day": "Saturday",
            "mantra": "Om Pram Preem Proum Sah Shanaishcharaya Namaha",
            "active": "Saturn" in active,
        },
        {
            "planet": "Rahu",
            "gemstone": "Hessonite (Gomed)",
            "metal": "Silver",
            "finger": "Middle",
            "day": "Saturday",
            "mantra": "Om Raam Rahave Namaha",
            "active": "Rahu" in active,
        },
        {
            "planet": "Ketu",
            "gemstone": "Cat's Eye (Lehsuniya)",
            "metal": "Silver/Panchdhatu",
            "finger": "Ring/Little",
            "day": "Thursday",
            "mantra": "Om Kem Ketave Namaha",
            "active": "Ketu" in active,
        },
    ]


def _chakra_compatibility() -> Dict[str, Any]:
    """Chakra compatibility: triads, vertical polarities, and interpersonal resonance.

    Chakras work in complementary pairs and vertical polarities.
    The mapping here reflects the widely-cited Vedic/Jyotish
    correspondence — treat exact pairings as school-dependent.
    """
    return {
        "lower_triad": {
            "name": "Lower Triad (Earthly, Physical, Material Foundation)",
            "chakras": ["Muladhara (Root)", "Svadhisthana (Sacral)", "Manipura (Solar Plexus)"],
            "note": "Grounding, survival, creativity, and personal power.",
        },
        "upper_triad": {
            "name": "Upper Triad (Spiritual, Mental, Ethereal Realization)",
            "chakras": ["Vishuddha (Throat)", "Ajna (Third Eye)", "Sahasrara (Crown)"],
            "note": "Communication, intuition, and divine connection.",
        },
        "bridge": {
            "name": "Anahata (Heart) — The Bridge",
            "chakra": "Anahata",
            "note": "Balances physical existence with spiritual awareness; the hinge between the two triads.",
        },
        "interpersonal": [
            {
                "pair": "Heart-to-Heart (Anahata–Anahata)",
                "description": "Deep emotional and spiritual harmony between two people.",
            },
            {
                "pair": "Navel-to-Navel (Manipura–Manipura)",
                "description": "Dynamic power, ambition, or competition — mutual activation of personal will.",
            },
            {
                "pair": "Throat-to-Third Eye (Vishuddha–Ajna)",
                "description": "Strong intellectual and communicative resonance — truth-speaking meets insight.",
            },
        ],
        "vertical_polarity": {
            "note": (
                "Each chakra also has a vertical polarity: the lower chakras "
                "(Muladhara, Svadhisthana, Manipura) pull energy downward "
                "(grounding, material), while the upper chakras "
                "(Vishuddha, Ajna, Sahasrara) pull energy upward "
                "(spiritual, ethereal). Anahata sits at the center and "
                "integrates both directions. In a birth chart, a strong "
                "planet ruling a lower chakra creates an earthy disposition; "
                "a strong planet ruling an upper chakra creates a spiritual "
                "disposition. The ideal is integration — grounded spirit."
            ),
        },
    }


def _chakra_techniques() -> Dict[str, Any]:
    """Step-by-step method to attract, hold, and harness planetary energy.

    Energy is qualitative, not measured in quantitative metrics.
    Prana is directed through intent, frequency, and resonance.
    Consistency — not quantity — is the practical rule.
    """
    return {
        "method": [
            {
                "step": "1. Purification (Shatkarma & Pranayama)",
                "detail": (
                    "Clear physical toxins and quiet the mind through simple "
                    "breathwork — Anulom Vilom (alternate nostril breathing) "
                    "is the traditional method. A polluted body cannot hold "
                    "refined energy."
                ),
            },
            {
                "step": "2. Visualization (Dharana)",
                "detail": (
                    "Direct your awareness to the chakra's position. Energy "
                    "follows attention — Yatha Drishti Tatha Srishti "
                    "(as you look, so the world manifests). Focus on the "
                    "chakra's color and location."
                ),
            },
            {
                "step": "3. Sound Resonance (Bija Mantras)",
                "detail": (
                    "Chant the core seed sounds to vibrate the specific center. "
                    "Each bija activates its chakra: Muladhara: LAM · Svadhisthana: "
                    "VAM · Manipura: RAM · Anahata: YAM · Vishuddha: HAM · "
                    "Ajna: OM · Sahasrara: SO-HAM."
                ),
            },
            {
                "step": "4. Planetary Mantras (Double Activation)",
                "detail": (
                    "To draw planetary energy into its corresponding chakra, "
                    "chant that planet's deity mantra during its planetary "
                    "day/hour (e.g., chanting Om Suryaya Namah while "
                    "focusing on Manipura/Sun). This double-activation — "
                    "chakra bija + planet mantra — is the core technique "
                    "for holding planetary energy in a center."
                ),
            },
            {
                "step": "5. Consistency (The Practical Rule)",
                "detail": (
                    "A weak chakra is 'fed' over weeks by repeated daily "
                    "practice — not a single dose. Chant on the planetary "
                    "day, wear the consecrated gem/metal, and maintain "
                    "the routine. There is no measurable unit of energy; "
                    "intent, frequency, and resonance are the only tools."
                ),
            },
        ],
    }


def _chakra_practices(md_planet=None, ad_planet=None) -> Dict[str, Any]:
    """Practical blueprint for Muladhara mastery and the general daily protocol.

    Filters Daily Planetary Remedies and the 20-minute protocol
    to the active planet(s) from the birth chart (Mahadasha/Antardasha),
    so the guide reflects the person's actual chart rather than
    showing every planet's remedies for every day.
    """
    active_planets = set()
    if md_planet:
        active_planets.add(md_planet)
    if ad_planet:
        active_planets.add(ad_planet)
    # Build the planetary remedies text filtered to active planets
    all_remedies = [
        ("Saturdays (Saturn/Grounding)", "Silent morning meditation, "
         "walk barefoot on natural earth or grass for 15 minutes, "
         "selfless service (Sewa).", Planet.SATURN),
        ("Tuesdays (Mars/Vitality)", "Physical strength exercises "
         "(squats, leg work), physical discipline, recite Hanuman "
         "Chalisa or Mars root mantra (Om Kram Kreem Kroum Sah "
         "Bhaumaya Namah).", Planet.MARS),
        ("Mondays (Moon/Emotional)", "Meditation, calming rituals, "
         "silence, moon-related charity (rice, silver, white "
         "clothing).", Planet.MOON),
        ("Wednesdays (Mercury/Communication)", "Recite Budh Mantra "
         "(Om Bram Breem Broum Sah Budhaya Namaha), study or "
         "write, charitable giving of green items.", Planet.MERCURY),
        ("Thursdays (Jupiter/Wisdom)", "Recite Guru Mantra (Om Gram "
         "Greem Graum Sah Gurave Namaha), study scriptures, "
         "charity of yellow items.", Planet.JUPITER),
        ("Fridays (Venus/Harmony)", "Recite Shukra Mantra (Om Dram "
         "Dreem Droum Sah Shukraya Namaha), beauty and arts, "
         "charity of white/silver items.", Planet.VENUS),
    ]
    filtered_remedies = [r for r in all_remedies if r[2] in active_planets]
    if not filtered_remedies and active_planets:
        filtered_remedies = all_remedies  # fallback: show all if we can't match
    remedy_text = "; ".join(f"{name}: {detail}" for name, detail, _ in filtered_remedies) if filtered_remedies else \
        "Saturdays (Saturn/Grounding): Silent morning meditation, " \
        "walk barefoot on natural earth or grass for 15 minutes, " \
        "selfless service (Sewa). Tuesdays (Mars/Vitality): Physical " \
        "strength exercises (squats, leg work), physical discipline, " \
        "recite Hanuman Chalisa or Mars root mantra (Om Kram Kreem " \
        "Kroum Sah Bhaumaya Namah)."
    return {
        "muladhara_matrix": {
            "name": "Muladhara Factor Matrix",
            "physical_location": "Perineum (between anus and genitals in males, cervix in females); base of spine",
            "vedic_name": "Mula (Root) + Adhara (Support) — Foundation of the subtle body",
            "ruling_planets": "Saturn (Shani) — structure, discipline, endurance; Mars (Mangal) — physical energy, survival, instinct",
            "elemental_tattva": "Earth (Prithvi) — stability, weight, structure, physical form",
            "sense_organ": "Smell (Ghrana) — Nose",
            "action_organ": "Excretion (Payu) — Anus",
            "primary_emotion": "Fear & Insecurity (blocked) vs. Safety, Grounding & Courage (balanced)",
            "beeja_mantra": "LAM (pronounced LUM)",
            "physical_glands_organs": (
                "Adrenal glands, bones, teeth, feet, legs, "
                "immune system, colon"
            ),
            "color": "Crimson / Deep Red",
            "metal_gemstone": (
                "Iron/Panchdhatu (Saturn) or Copper (Mars); "
                "Red Coral (Moonga) or Blue Sapphire (Neelam)"
            ),
        },
        "methods": [
            {
                "name": "Bandha & Pranayama (Physical Lock & Breath Control)",
                "detail": (
                    "The primary physical key is Mula Bandha (Root Lock) "
                    "combined with Suriya Bhedana or Earth Pranayama. "
                    "How to practice Mula Bandha: Sit in Siddhasana or "
                    "Padmasana. Inhale deeply, hold (Kumbhaka), and gently "
                    "contract the pelvic floor muscles (perineum). Lift "
                    "upward toward the navel without tensing abdomen or face. "
                    "Hold 5–10 seconds. Exhale slowly. Repeat 10–15 rounds daily."
                ),
            },
            {
                "name": "Mudra & Dharana (Directing Attention)",
                "detail": (
                    "Mudra: Bhumi Mudra (Earth Gesture) or Prithvi Mudra — "
                    "touch ring-finger tip to thumb on both hands, extend "
                    "other fingers straight, palms up on knees. "
                    "Dharana: Focus at the base of the spine; visualize a "
                    "vibrant red 4-petaled lotus emitting golden-red earth "
                    "energy downward. Sankalpa: 'I am safe, anchored, and "
                    "deeply grounded in existence.'"
                ),
            },
            {
                "name": "Elemental Dietary Alignment (Ahar)",
                "detail": (
                    "Feed the Earth element with dense, grounding, "
                    "mineral-rich foods: Root vegetables (carrots, beets, "
                    "sweet potatoes, radishes, turmeric), legumes and "
                    "lentils, sesame seeds, almonds, red-colored foods "
                    "(pomegranates, apples, red lentils). Avoid excessive "
                    "light, raw, cold foods (increase Vata and loosen "
                    "grounding) and processed junk."
                ),
            },
            {
                "name": "Daily Planetary Remedies (Upayas)",
                "detail": remedy_text,
            },
        ],
        "daily_protocol": {
            "name": "20-Minute Daily Protocol for a Blocked Root Chakra",
            "symptoms": (
                "Unexplained fear, financial anxiety, chronic fatigue, "
                "lower back pain, or digestive issues"
            ),
            "steps": [
                {
                    "step": "1. Establish Grounded Posture",
                    "duration": "2 Minutes",
                    "detail": (
                        "Sit directly on the floor or a natural cloth "
                        "mat (barefoot). Rest hands in Prithvi Mudra "
                        "(thumb touching ring-finger tip) on knees. "
                        "Keep spine long, shoulders relaxed."
                    ),
                },
                {
                    "step": "2. Earth Resonance (Beeja Mantra — LAM)",
                    "duration": "5 Minutes",
                    "detail": (
                        "Close eyes, focus (Drishti) at the base of "
                        "the spine. Inhale deeply into belly. As you "
                        "exhale, chant LAM aloud in a low, resonant "
                        "tone. Feel the vibration settling into the "
                        "pelvis. Repeat for 21 or 108 breaths."
                    ),
                },
                {
                    "step": "3. Mula Bandha with Kumbhaka",
                    "duration": "5 Minutes",
                    "detail": (
                        "Inhale over 4s, hold 4s while gently "
                        "contracting and lifting the pelvic floor "
                        "(Mula Bandha). Release and exhale smoothly "
                        "over 4s. Repeat for 10 full cycles."
                    ),
                },
                {
                    "step": "4. Planetary Metal/Gemstone Activation",
                    "duration": "3 Minutes",
                    "detail": (
                        ("On Tuesday (Mars) at sunrise, wear purified "
                         "Red Coral (set in Copper) on your finger "
                         "(stone touching skin). On Saturday (Saturn) "
                         "at sunrise, wear an Iron/Panchdhatu ring "
                         "(stone touching skin). "
                         if Planet.MARS in active_planets and Planet.SATURN in active_planets
                         else ("On Tuesday at sunrise, wear purified "
                         "Red Coral (set in Copper) on your finger "
                         "(stone touching skin). Focus awareness on the "
                         "skin contact point to feel the physical "
                         "circuit close."
                         if Planet.MARS in active_planets
                         else ("On Saturday at sunrise, wear an "
                         "Iron/Panchdhatu ring (stone touching skin). "
                         "Focus awareness on the skin contact point to "
                         "feel the physical circuit close."
                         if Planet.SATURN in active_planets
                         else "On the planetary day of your Mahadasha lord at sunrise, wear the consecrated gem/metal for that planet. Focus awareness on the skin contact point to feel the physical circuit close.")))
                    ),
                },
                {
                    "step": "5. Barefoot Earth Connection (Prithvi Sparsha)",
                    "duration": "5 Minutes",
                    "detail": (
                        "Step onto raw earth, soil, or green grass. "
                        "Stand upright, feet shoulder-width apart, "
                        "knees slightly bent. Visualize residual "
                        "anxiety or nervous energy discharging straight "
                        "out of your feet down into the earth."
                    ),
                },
            ],
        },
    }


def _day_verdict(p: Dict[str, Any], activities: Dict[str, List[str]]) -> Dict[str, str]:
    keys = ("New beginnings", "Starting ventures", "Important work")
    flags = [a for a in activities.get("avoid", []) if any(k in a for k in keys)]
    if flags:
        return {"verdict": "caution", "reason": "; ".join(flags)}
    n = _abs_tithi(int(p.get("tithi_number") or 0), p.get("tithi_phase") or "Shukla")
    if n in _GOOD_TITHI and p.get("tithi_phase") == "Shukla":
        return {"verdict": "favorable", "reason": "Auspicious Shukla tithi"}
    return {"verdict": "neutral", "reason": "No strong panchanga flags today"}


def _color_of_day(vara: str) -> Optional[str]:
    wp = _WEEKDAY_PLANET.get(vara)
    if not wp:
        return None
    remedy = RemediesDatabase().get_remedy(wp)
    return remedy.colors[0] if remedy and remedy.colors else None


def _seva_today(vara: str) -> Optional[str]:
    wp = _WEEKDAY_PLANET.get(vara)
    if not wp:
        return None
    remedy = RemediesDatabase().get_remedy(wp)
    return remedy.seva.get("items") if remedy and remedy.seva else None


def _avoid_windows(m: Dict[str, Any]) -> List[Dict[str, str]]:
    factors = m.get("factors") or {}
    labels = (("rahu_kala", "Rahu Kalam"), ("yamaghanda", "Yamaganda"), ("gulika_kala", "Gulika"))
    out = []
    for key, label in labels:
        span = factors.get(key)
        if span:
            out.append({"label": label, "span": span})
    return out


def _daily_guide(p: Dict[str, Any], m: Dict[str, Any], md_planet,
                  now=None, lat: Optional[float] = None, lon: Optional[float] = None,
                  moon_sign=None, ad_planet=None) -> Dict[str, Any]:
    fasting = _fasting_flag(p)
    vara = p.get("vara") or ""
    vrat = _WEEKDAY_VRAT.get(vara, None)
    activities = _daily_activities(p)
    guide = {
        "summary": _day_summary(p, fasting, vrat),
        "day_verdict": _day_verdict(p, activities),
        "activities": activities,
        "mantras": _daily_mantras(md_planet, vara),
        "schedule": _daily_schedule(p, m),
        "fasting": fasting,
        "weekday_vrat": vrat,
        "weekday_practice": _WEEKDAY_PRACTICE.get(vara),
        "color_of_day": _color_of_day(vara),
        "seva_today": _seva_today(vara),
        "avoid_windows": _avoid_windows(m),
        "hora": _hora_windows(p.get("sunrise"), p.get("sunset"), vara),
        "choghadiya": _choghadiya(p.get("sunrise"), p.get("sunset"), vara),
        "transit": None,
        "behavioral_remedies": _behavioral_remedies(),
        "chakra_connection": _chakra_connection(md_planet, ad_planet),
        "chakra_gemstones": _chakra_gemstones(md_planet, ad_planet),
        "chakra_compatibility": _chakra_compatibility(),
        "chakra_techniques": _chakra_techniques(),
        "chakra_practices": _chakra_practices(md_planet, ad_planet),
        "references": {
            "primary": "Vedanga Jyotisha / Muhurta Chintamani — tithi, yoga, karana, nakshatra lists; Brahma Muhurta, Abhijit & Sandhya for dinacharya",
            "hora": "Classical planetary-hour sequence (Sun-Venus-Mercury-Moon-Saturn-Jupiter-Mars)",
            "choghadiya": "Day choghadiya from sunrise to sunset, weekday-seeded",
            "transit": "BPHS — Jupiter/Saturn transit effects; RemediesDatabase for actions",
            "color_seva": "Weekday lord from RemediesDatabase",
            "avoid": "SPEC 8 MuhurtaEngine — Rahu Kalam, Yamaganda, Gulika",
        },
    }
    if now is not None and lat is not None and lon is not None and moon_sign is not None:
        try:
            guide["transit"] = _transit_note(now, lat, lon, moon_sign)
        except Exception:
            guide["transit"] = None
    return guide


def _remedies_pipeline(
    ctx: ReportContext,
    life_area: Optional[str] = None,
    practice_context: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Any]]:
    planet_name, hindi_planet, _, _, _ = _names()
    db = RemediesDatabase()
    chart, doshas = ctx.chart, ctx.doshas
    md_planet = ctx.current_mahadasha.planet if ctx.current_mahadasha else None

    pc = practice_context or {}
    benefics, malefics = _functional_sets(chart)

    router = RemedyRouter(chart, doshas, md_planet, db)
    candidates = router.route()
    fctx = FilteringContext(
        chart=chart,
        current_md_planet=md_planet,
        doshas=doshas,
        functional_benefics=benefics,
        functional_malefics=malefics,
        age=_age_years(ctx.input.birth_datetime),
        health_conditions=list(pc.get("health_conditions") or []),
        dietary_restrictions=list(pc.get("dietary_restrictions") or []),
        financial_capacity=pc.get("financial_capacity"),
        time_availability=pc.get("time_availability"),
        tantric_readiness=bool(pc.get("tantric_readiness", False)),
    )
    filtered = ContextFilter().filter(candidates, fctx)
    summary = FilteringSummary.from_filtered(filtered)
    intelligencer = RemedyIntelligence(
        chart=chart, doshas=doshas, current_md_planet=md_planet,
        functional_benefics=benefics, functional_malefics=malefics,
    )
    intelligent = intelligencer.analyze(filtered, requested_life_area=life_area)

    warnings: List[Dict[str, Any]] = []
    for ic in intelligent:
        if ic.conflict.status == "duplicate":
            warnings.append({
                "type": "duplicate",
                "planet": planet_name(ic.filtered.candidate.planet),
                "conflicting_with": ic.conflict.conflicting_with,
                "rule_ids": list(ic.conflict.rule_ids),
            })
    for fc in filtered:
        if fc.feasibility == "hard_stop":
            warnings.append({
                "type": "hard_stop",
                "planet": planet_name(fc.candidate.planet),
                "reason": fc.exclusion_reason,
                "filter_reasons": list(fc.filter_reasons),
            })

    entries: Dict[str, Any] = {}
    for ic in intelligent:
        if ic.conflict.status == "duplicate":
            continue
        fc = ic.filtered
        if fc.feasibility == "hard_stop":
            continue
        c = fc.candidate
        p_name = planet_name(c.planet)
        if p_name not in entries:
            entry = dict(c.remedy_fields)
            entry["priority"] = ic.priority
            entry["priority_sanskrit"] = _PRIORITY_SANSKRIT.get(ic.priority, "Madhyama")
            entry["is_current_dasha"] = c.is_current_dasha
            entry["current_phase_note"] = (
                "This remedy is HIGH PRIORITY as {} is your current Mahadasha lord.".format(p_name)
                if c.is_current_dasha else ""
            )
            entry["reference"] = "Engine: app correspondence data (graha_reference.py)"
            entry["source_type"] = "engine"
            entry["track"] = "C"
            if c.condition_note:
                entry["condition_note"] = c.condition_note
            if c.pacification:
                entry["pacification"] = c.pacification
            entry["relevance"] = fc.relevance
            entry["applicable"] = fc.applicable
            entry["filter_reasons"] = list(fc.filter_reasons)
            entry["feasibility"] = fc.feasibility
            if fc.adjusted_params:
                entry["adjusted_params"] = dict(fc.adjusted_params)
            entry["priority_reasons"] = list(ic.priority_reasons)
            entry["rule_ids"] = list(ic.rule_ids)
            if life_area:
                la_rel = [la for la in ic.life_area_relevance if la.area == life_area]
                if la_rel:
                    entry["life_area"] = life_area
                    entry["life_area_relevance"] = la_rel[0].relevance
            if ic.deity_context.deity_alignment != "neutral":
                entry["deity_alignment"] = ic.deity_context.deity_alignment
            if ic.conflict.status != "none":
                entry["conflict"] = ic.conflict.status
            # Four-way merge record (chart / person / source / safety)
            entry["record"] = {
                "chart_evidence": list(ic.record.chart_evidence),
                "personal_context": list(ic.record.personal_context),
                "scriptural_basis": list(ic.record.scriptural_basis),
                "safety_status": list(ic.record.safety_status),
                "confidence": ic.record.confidence,
                "status": ic.record.status,
            }
            entries[p_name] = entry
        else:
            existing = entries[p_name]
            p_order = {"primary": 0, "supporting": 1, "contextual": 2}
            if p_order.get(ic.priority, 2) < p_order.get(existing.get("priority"), 2):
                existing["priority"] = ic.priority
                existing["priority_sanskrit"] = _PRIORITY_SANSKRIT.get(ic.priority, "Madhyama")
            if c.condition_note and c.condition_note not in existing.get("condition_note", ""):
                existing["condition_note"] = existing.get("condition_note", "").rstrip(".") + " " + c.condition_note
            if c.pacification and not existing.get("pacification"):
                existing["pacification"] = c.pacification
            if c.is_current_dasha:
                existing["is_current_dasha"] = True
                existing["current_phase_note"] = (
                    "This remedy is HIGH PRIORITY as {} is your current Mahadasha lord.".format(p_name)
                )

    kept = [ic for ic in intelligent
            if ic.conflict.status != "duplicate" and ic.filtered.feasibility != "hard_stop"]
    data = {
        "remedies": _json_safe(entries),
        "filtering": _json_safe(summary),
    }
    return data, warnings, kept


def _merge_procedures(general, gemstone):
    m = merge_procedures(general, gemstone)
    return {
        "planet": m["planet"],
        "category": m["category"],
        "remedy_name": m["remedy_name"],
        "procedure_status": m["procedure_status"],
        "resolved": _json_safe(m["resolved"]),
        "associations": _json_safe(m["associations"]),
        "unresolved_fields": m["unresolved_fields"],
        "deferred_fields": m["deferred_fields"],
        "conflicts": _json_safe(m["conflicts"]),
        "sources": _json_safe(m["sources"]),
        "priority": m["priority"],
    }


def _procedures_section(kept: Optional[List[Any]], current_md_planet: Optional[Any], mahadashas: List[Any], now: datetime) -> Dict[str, Any]:
    planet_name, _, _, _, _ = _names()
    if kept is None:
        raise ReportSectionError("remedy pipeline unavailable; nothing to resolve")
    resolver = ProcedureResolver()
    kept_map: Dict[str, Dict] = {}
    for ic in kept:
        c = ic.filtered.candidate
        p_name = planet_name(c.planet)
        general = resolver.resolve(c.planet, "general", "{} remedy".format(p_name), ic.priority)
        gemstone = resolver.resolve(c.planet, "gemstone", "{} remedy".format(p_name), ic.priority)
        entry = _merge_procedures(general, gemstone)
        entry["is_current_dasha"] = bool(c.planet == current_md_planet)
        kept_map[c.planet.name] = entry
    timeline = _build_dasha_timeline(mahadashas, current_md_planet, now)
    out = []
    for planet in Planet:
        pname = planet.name
        entry = kept_map.get(pname)
        if entry is None:
            out.append({
                "planet": pname,
                "planet_nature": _planet_nature(planet),
                "source_type": "none",
                "track": "none",
                "dasha_status": timeline[pname]["status"],
                "dasha_start": timeline[pname]["start"],
                "dasha_end": timeline[pname]["end"],
                "dasha_years": timeline[pname]["years"],
                "procedure": None,
                "resolved": {},
                "favoring": False,
                "note": "Not currently recommended in Procedures.",
            })
        else:
            entry["planet"] = pname
            entry["planet_nature"] = _planet_nature(planet)
            entry["source_type"] = "scripture_s3"
            entry["track"] = "A"
            entry["dasha_status"] = timeline[pname]["status"]
            entry["dasha_start"] = timeline[pname]["start"]
            entry["dasha_end"] = timeline[pname]["end"]
            entry["dasha_years"] = timeline[pname]["years"]
            entry["favoring"] = bool(planet == current_md_planet)
            entry["note"] = "Current Mahadasha lord — these remedies are favored now." if planet == current_md_planet else ""
            out.append(entry)
    return {
        "procedures": out,
        "references": {
            "procedure": "SPEC 7 ProcedureResolver — deterministic field resolution from existing project constants",
            "claim": BPHS_87_4_13_PROCEDURE_CLAIM.claim_id,
        },
        "claim_metadata": claim_metadata(BPHS_87_4_13_PROCEDURE_CLAIM.claim_id),
    }


class ReportSectionError(Exception):
    """A report section cannot produce its result (dependency unavailable)."""


def build_unified_report(
    birth_datetime: str,
    latitude: float,
    longitude: float,
    timezone: str,
    place_name: str = "Unknown",
    life_area: Optional[str] = None,
    practice_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Assemble the unified report. Raises ValueError on invalid input and
    ReportBuildError when the shared context itself cannot be built. Section
    failures are captured per-section (partial), never hidden."""
    try:
        ctx = build_report_context(birth_datetime, latitude, longitude, timezone, place_name)
    except ValueError:
        raise
    except Exception as exc:
        raise ReportBuildError(str(exc) or exc.__class__.__name__) from exc

    aware = ctx.input.birth_datetime.replace(tzinfo=ZoneInfo(ctx.input.timezone))
    loc = Location(latitude=ctx.input.latitude, longitude=ctx.input.longitude,
                   timezone=ctx.input.timezone)

    sections: Dict[str, Any] = {}

    def _section(name: str, fn, *args) -> None:
        try:
            sections[name] = {"status": "ok", "data": fn(*args)}
        except Exception as exc:
            sections[name] = {"status": "error", "error": str(exc) or exc.__class__.__name__}

    _section("chart", _chart_section, ctx)
    _section("dasha", _dasha_section, ctx)
    _section("yogas", _yoga_section, ctx)
    _section("doshas", _dosha_section, ctx)
    _section("birth_facts", _birth_facts_section, aware, loc)
    _section("panchanga", _panchanga_section, aware, loc)
    _section("muhurta", _muhurta_section, aware, loc)

    if (sections.get("panchanga", {}).get("status") == "ok"
            and sections.get("muhurta", {}).get("status") == "ok"):
        pan = sections["panchanga"]["data"]
        muh = sections["muhurta"]["data"]
        if isinstance(pan.get("today"), dict) and "error" not in pan["today"] \
                and isinstance(muh.get("today"), dict) and "error" not in muh["today"]:
            md_planet = ctx.current_mahadasha.planet if ctx.current_mahadasha else None
            moon_pos = ctx.chart.planet_positions.get(Planet.MOON)
            try:
                pan["today"]["daily_guide"] = _daily_guide(
                    pan["today"], muh["today"], md_planet,
                    now=datetime.now(ZoneInfo(ctx.input.timezone)),
                    lat=ctx.input.latitude, lon=ctx.input.longitude,
                    moon_sign=moon_pos.sign if moon_pos else None,
                )
            except Exception as exc:
                pan["today"]["daily_guide"] = {"error": str(exc) or exc.__class__.__name__}

    intelligent = None
    try:
        remedies_data, remedy_warnings, intelligent = _remedies_pipeline(ctx, life_area, practice_context)
        sections["remedies"] = {"status": "ok", "data": remedies_data}
    except Exception as exc:
        sections["remedies"] = {"status": "error", "error": str(exc) or exc.__class__.__name__}
        remedy_warnings = []
    _section("derived", derived_remedy_resolution, ctx.chart, ctx.doshas, ctx.current_mahadasha)
    now = datetime.now()
    try:
        sections["procedures"] = {"status": "ok", "data": _procedures_section(intelligent, ctx.current_mahadasha.planet if ctx.current_mahadasha else None, ctx.mahadashas, now)}
    except Exception as exc:
        sections["procedures"] = {"status": "error", "error": str(exc) or exc.__class__.__name__}

    warnings: List[Dict[str, Any]] = list(remedy_warnings)

    provenance: List[Dict[str, str]] = []
    seen = set()

    def _add(section: str, text: Any) -> None:
        if text and str(text) not in seen:
            seen.add(str(text))
            provenance.append({"section": section, "text": str(text)})

    muhurta_refs = ((sections.get("muhurta", {}).get("data") or {}).get("references") or {})
    for text in muhurta_refs.values():
        _add("muhurta", text)
    panchanga_refs = ((sections.get("panchanga", {}).get("data") or {}).get("references") or {})
    for text in panchanga_refs.values():
        _add("panchanga", text)
    procedures_refs = ((sections.get("procedures", {}).get("data") or {}).get("references") or {})
    for text in procedures_refs.values():
        _add("procedures", text)
    remedies_data_ok = (sections.get("remedies", {}).get("data") or {}).get("remedies") or {}
    for entry in remedies_data_ok.values():
        for rid in entry.get("rule_ids", []) or []:
            _add("remedies", rid)
    for proc in ((sections.get("procedures", {}).get("data") or {}).get("procedures") or []):
        for src in proc.get("sources", []) or []:
            _add("procedures", src.get("rule_id"))
    birth_rules = ((sections.get("birth_facts", {}).get("data") or {}).get("rules") or [])
    for rule in birth_rules:
        _add("birth_facts", rule.get("rule_id"))
        _add("birth_facts", rule.get("claim"))
        _add("birth_facts", (rule.get("source") or {}).get("locator")
              if isinstance(rule.get("source"), dict) else rule.get("source"))

    errors = [name for name, sec in sections.items() if sec.get("status") == "error"]
    return {
        "status": "ok" if not errors else "partial",
        "input": {
            "birth_datetime": birth_datetime,
            "timezone": ctx.input.timezone,
            "latitude": ctx.input.latitude,
            "longitude": ctx.input.longitude,
            "place_name": ctx.input.place_name,
        },
        "sections": sections,
        "warnings": warnings,
        "provenance": provenance,
        "meta": {
            "report_version": REPORT_VERSION,
            "computed_at": datetime.now(ZoneInfo(ctx.input.timezone)).isoformat(),
        },
    }


def build_daily_guide_for_date(
    birth_datetime: str,
    latitude: float,
    longitude: float,
    timezone: str,
    place_name: str = "Unknown",
    guide_date: Optional[str] = None,
) -> Dict[str, Any]:
    """Panchanga + Daily Guide for one calendar date (guide_date YYYY-MM-DD)."""
    if not guide_date:
        raise ValueError("guide_date is required (YYYY-MM-DD)")
    try:
        gd = datetime.strptime(guide_date, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("guide_date must be formatted as YYYY-MM-DD")

    try:
        ctx = build_report_context(birth_datetime, latitude, longitude, timezone, place_name)
    except ValueError:
        raise
    except Exception as exc:
        raise ReportBuildError(str(exc) or exc.__class__.__name__) from exc

    tz = ZoneInfo(ctx.input.timezone)
    # ponytail: noon-anchored day limbs; switch to sunrise if vrat edge cases matter
    aware = datetime(gd.year, gd.month, gd.day, 12, 0, tzinfo=tz)
    loc = Location(latitude=ctx.input.latitude, longitude=ctx.input.longitude,
                   timezone=ctx.input.timezone)
    p = _panchanga_data(aware, loc)
    p["datetime"] = aware.isoformat()
    m = _muhurta_data(aware, loc)

    md = VimshottariDasha().get_current_dasha(
        ctx.mahadashas, current_date=datetime(gd.year, gd.month, gd.day, 12, 0)
    )
    md_planet = md.planet if md else None
    ad_planet = ctx.current_antardasha.antardasha_lord if ctx.current_antardasha else None
    moon_pos = ctx.chart.planet_positions.get(Planet.MOON)
    guide = _daily_guide(
        p, m, md_planet,
        now=aware, lat=ctx.input.latitude, lon=ctx.input.longitude,
        moon_sign=moon_pos.sign if moon_pos else None,
        ad_planet=ad_planet,
    )
    return {
        "status": "ok",
        "date": guide_date,
        "panchanga": p,
        "daily_guide": guide,
    }
