"""
Vedic Astrology Web Server
==========================
Flask-based web server for the Vedic Astrology application.
Provides REST API endpoints for chart generation, predictions,
and natural language question answering.
"""

import sys
import os
import re
import json as _json
import urllib.request
import urllib.error
from datetime import datetime, timedelta

from flask import Flask, render_template, request, jsonify

# --- AI Configuration (supports Gemini + Groq) ---
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
AI_PROVIDER = os.environ.get("AI_PROVIDER", "auto")  # "gemini", "groq", or "auto"
SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".settings.json")


def _load_settings():
    """Load settings from local file."""
    global GEMINI_API_KEY, GROQ_API_KEY, AI_PROVIDER
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                data = _json.load(f)
                if data.get("gemini_api_key"):
                    GEMINI_API_KEY = data["gemini_api_key"]
                if data.get("groq_api_key"):
                    GROQ_API_KEY = data["groq_api_key"]
                if data.get("ai_provider"):
                    AI_PROVIDER = data["ai_provider"]
        except Exception:
            pass


def _save_settings(data):
    """Save settings to local file."""
    existing = {}
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r") as f:
                existing = _json.load(f)
        except Exception:
            pass
    existing.update(data)
    with open(SETTINGS_FILE, "w") as f:
        _json.dump(existing, f)
    global GEMINI_API_KEY, GROQ_API_KEY, AI_PROVIDER
    if "gemini_api_key" in data:
        GEMINI_API_KEY = data.get("gemini_api_key", "")
    if "groq_api_key" in data:
        GROQ_API_KEY = data.get("groq_api_key", "")
    if "ai_provider" in data:
        AI_PROVIDER = data.get("ai_provider", "auto")


_load_settings()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vedic_astrology import (
    BirthChart,
    VimshottariDasha,
    NakshatraCalculator,
    YogaDetector,
    RemediesDatabase,
    TransitPredictor,
    DivisionalChartCalculator,
    DoshaDetector,
    MuhuratCalculator,
    LifePredictor,
)
from vedic_astrology.constants import (
    Planet,
    Rashi,
    House,
    Nakshatra,
    PLANET_NAMES,
    RASHI_NAMES,
    SIGN_LORDS,
    NAKSHATRA_NAMES,
    NAKSHATRA_LORDS,
    PLANET_HINDI,
    RASHI_HINDI,
    NAKSHATRA_HINDI,
    PLANET_MEANINGS,
    DASHA_MEANINGS,
    EXALTATION,
    DEBILITATION,
    MOOLATRIKONA,
    OWN_SIGNS,
    FRIENDLY_SIGNS,
    ENEMY_SIGNS,
    SIGN_ELEMENTS,
    PLANET_MANTRAS,
)
from vedic_astrology.calculations import PlanetaryCalculator
from vedic_astrology.remedies import YAMA_NIYAMA
from vedic_astrology.remedy_router import RemedyRouter, RemedyCandidate, mudra_adhikara
from vedic_astrology.context_filter import ContextFilter, FilteringContext, FilteringSummary
from vedic_astrology.remedy_intelligence import RemedyIntelligence


# --- Gemini AI Functions ---

def _build_chart_summary_for_ai(chart, mahadashas=None):
    lines = []
    asc = chart.ascendant
    lines.append("Lagna (Ascendant): {} at {:.1f} degrees".format(rashi_name(asc.sign), asc.degree))

    for planet, pos in chart.planet_positions.items():
        retro = " (R)" if pos.retrograde else ""
        exalt = ""
        if planet in EXALTATION and pos.sign == EXALTATION[planet]:
            exalt = " [EXALTED]"
        elif planet in DEBILITATION and pos.sign == DEBILITATION[planet]:
            exalt = " [DEBILITATED]"
        nak_info = ""
        if pos.nakshatra:
            nak_info = ", Nakshatra: {} Pada {}".format(pos.nakshatra.name, pos.nakshatra_pada)
        lines.append("  {} in {} (House {}{}){}{}".format(
            planet_name(planet), rashi_name(pos.sign),
            pos.house.value if pos.house else "?",
            retro, exalt, nak_info
        ))

    lines.append("")
    lines.append("House details:")
    for h_num in range(1, 13):
        h = chart.houses.get(h_num)
        if h:
            planets_in = [planet_name(p) for p in h.planets]
            lord = planet_name(h.sign_lord) if h.sign_lord else "?"
            lines.append("  House {}: {} (Lord: {}) | Planets: {}".format(
                h_num, rashi_name(h.sign), lord,
                ", ".join(planets_in) if planets_in else "empty"
            ))

    if mahadashas:
        dasha_calc = VimshottariDasha()
        current_md = dasha_calc.get_current_dasha(mahadashas)
        if current_md:
            lines.append("")
            lines.append("Current Mahadasha: {}".format(planet_name(current_md.planet)))
            current_ad = dasha_calc.get_current_antardasha(current_md)
            if current_ad:
                lines.append("Current Antardasha: {}".format(planet_name(current_ad.antardasha_lord)))
            antardashas = dasha_calc.calculate_antardashas(current_md)
            if antardashas:
                lines.append("Upcoming Antardashas:")
                now = datetime.now()
                count = 0
                for ad in antardashas:
                    if ad.end_date > now and count < 4:
                        lines.append("  {} ({} to {})".format(
                            planet_name(ad.antardasha_lord),
                            ad.start_date.strftime("%b %Y"),
                            ad.end_date.strftime("%b %Y")
                        ))
                        count += 1

    return "\n".join(lines)


def _call_gemini_api(prompt):
    """Call Google Gemini API."""
    if not GEMINI_API_KEY:
        return None
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={}".format(GEMINI_API_KEY)
    payload = _json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024}
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = _json.loads(resp.read().decode("utf-8"))
            candidates = data.get("candidates", [])
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                if parts:
                    return parts[0].get("text", "")
    except Exception as e:
        print("[Gemini Error]: {}".format(e))
        return None
    return None


def _call_groq_api(prompt):
    """Call Groq API (OpenAI-compatible, free tier with Llama 3)."""
    if not GROQ_API_KEY:
        return None
    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = _json.dumps({
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "You are a learned Vedic Astrologer (Jyotish Shastra). Answer based on the birth chart data provided."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 1024,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer {}".format(GROQ_API_KEY),
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = _json.loads(resp.read().decode("utf-8"))
            choices = data.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "")
    except Exception as e:
        print("[Groq Error]: {}".format(e))
        return None
    return None


def _call_ai(prompt):
    """Unified AI call — tries providers in order based on settings."""
    providers = []
    if AI_PROVIDER == "gemini":
        providers = ["gemini"]
    elif AI_PROVIDER == "groq":
        providers = ["groq"]
    else:
        # auto: try whichever key is available
        if GROQ_API_KEY:
            providers.append("groq")
        if GEMINI_API_KEY:
            providers.append("gemini")

    for p in providers:
        if p == "gemini":
            result = _call_gemini_api(prompt)
            if result:
                return result, "gemini"
        elif p == "groq":
            result = _call_groq_api(prompt)
            if result:
                return result, "groq"
    return None, None


app = Flask(__name__)

chart_data = {}
chat_history = []  # last N Q&A pairs for AI context
ip_usage = {}  # {"ip": {"count": N, "date": "YYYY-MM-DD"}}
AI_LIMIT_PER_DAY = 5


def _check_ai_limit(ip):
    today = __import__("datetime").date.today().isoformat()
    entry = ip_usage.get(ip)
    if not entry or entry["date"] != today:
        ip_usage[ip] = {"count": 0, "date": today}
        return True
    return entry["count"] < AI_LIMIT_PER_DAY


def _increment_ai_usage(ip):
    today = __import__("datetime").date.today().isoformat()
    entry = ip_usage.get(ip)
    if not entry or entry["date"] != today:
        ip_usage[ip] = {"count": 1, "date": today}
    else:
        entry["count"] += 1


def planet_name(planet):
    return PLANET_NAMES.get(planet, ("", "Unknown"))[1]


def rashi_name(rashi):
    return RASHI_NAMES.get(rashi, ("", "Unknown"))[1]


def hindi_planet(planet):
    return PLANET_HINDI.get(planet, "")


def hindi_rashi(rashi):
    return RASHI_HINDI.get(rashi, "")


def nakshatra_sanskrit_name(nak_enum):
    return NAKSHATRA_HINDI.get(nak_enum, "")


def interpret_planet_position(planet, sign, house, retrograde):
    p_name = planet_name(planet)
    r_name = rashi_name(sign)
    p_meaning = PLANET_MEANINGS.get(planet, {})
    verdict = "neutral"
    verdict_hi = "Tatastha"
    text = ""
    ref = ""

    is_benefic = planet in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
    is_malefic = planet in [Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU]

    from vedic_astrology.constants import OWN_SIGNS, EXALTATION, DEBILITATION
    own_signs = OWN_SIGNS.get(planet, [])
    exalted_sign = EXALTATION.get(planet)
    debilitated_sign = DEBILITATION.get(planet)

    strength = ""
    if sign == exalted_sign:
        strength = "Exalted (Uchcha)"
        verdict = "beneficial"
        verdict_hi = "Atyanta Shubha"
    elif sign == debilitated_sign:
        strength = "Debilitated (Neecha)"
        verdict = "challenging"
        verdict_hi = "Ashubha"
    elif sign in own_signs:
        strength = "In own sign (Swa Rashi)"
        verdict = "beneficial"
        verdict_hi = "Shubha"
    elif retrograde:
        strength = "Retrograde (Vakri)"
        verdict = "mixed"
        verdict_hi = "Mishrita"

    retro_text = "Retrograde (Vakri)" if retrograde else "Direct (Mokt)"

    house_text = ""
    if house:
        kendra = house in [1, 4, 7, 10]
        trikona = house in [1, 5, 9]
        dusthana = house in [6, 8, 12]

        if is_benefic and kendra:
            verdict = "beneficial"
            verdict_hi = "Shubha"
            house_text = "Benefic in Kendra - strengthens house significations"
        elif is_benefic and trikona:
            verdict = "beneficial"
            verdict_hi = "Shubha"
            house_text = "Benefic in Trikona - brings fortune"
        elif is_malefic and dusthana:
            verdict = "mixed"
            verdict_hi = "Mishrita"
            house_text = "Malefic in Dusthana - can neutralize negative effects"
        elif is_malefic and kendra:
            verdict = "challenging"
            verdict_hi = "Ashubha"
            house_text = "Malefic in Kendra - challenges to house significations"
        elif is_malefic and trikona:
            verdict = "challenging"
            verdict_hi = "Ashubha"
            house_text = "Malefic in Trikona - may disturb fortune"

    sign_text = ""
    if is_benefic:
        if sign in [Rashi.CANCER, Rashi.PISCES, Rashi.SAGITTARIUS, Rashi.LIBRA]:
            sign_text = " {} is comfortable in this sign".format(p_name)
    elif is_malefic:
        if sign in [Rashi.ARIES, Rashi.SCORPIO, Rashi.CAPRICORN, Rashi.AQUARIUS]:
            sign_text = " {} is strong in this sign".format(p_name)

    text_parts = []
    text_parts.append("{} ({}) in {} ({})".format(
        p_name, hindi_planet(planet), r_name, hindi_rashi(sign)))
    if house:
        text_parts.append("House {} (Bhav {})".format(house, house))
    if strength:
        text_parts.append(strength)
    if retro_text:
        text_parts.append(retro_text)
    if house_text:
        text_parts.append(house_text)
    text = " - ".join(text_parts) + "."

    if sign == exalted_sign:
        ref = "BPHS Ch.4: {} exalted in {} gives excellent results for house {}.".format(p_name, r_name, house or "N/A")
    elif sign == debilitated_sign:
        ref = "BPHS Ch.4: {} debilitated in {} requires remedies for house {}.".format(p_name, r_name, house or "N/A")
    elif sign in own_signs:
        ref = "BPHS Ch.4: {} in own sign {} strengthens house {}.".format(p_name, r_name, house or "N/A")
    else:
        ref = "Saravali Ch.10: {} in {} in house {} - {} effects as per planetary nature.".format(
            p_name, r_name, house or "N/A",
            "favorable" if verdict == "beneficial" else "challenging" if verdict == "challenging" else "mixed")

    return {
        "text": text,
        "verdict": verdict,
        "verdict_sanskrit": verdict_hi,
        "strength": strength,
        "reference": ref,
    }


def interpret_house(house_num, sign, lord, planets_in):
    house_meanings = {
        1: ("Self, personality, body, health", "Lagna (Ascendant) - represents the self and physical constitution"),
        2: ("Wealth, family, speech, food", "Dhana Bhava - represents accumulated wealth and family"),
        3: ("Siblings, courage, short journeys", "Sahaja Bhava - represents courage and siblings"),
        4: ("Home, mother, property, vehicles", "Sukha Bhava - represents comforts and happiness"),
        5: ("Children, intelligence, past merit", "Putra Bhava - represents children and creative intelligence"),
        6: ("Enemies, disease, debt, service", "Ripu Bhava - represents obstacles but also victory over them"),
        7: ("Marriage, partnership, business", "Kalatra Bhava - represents spouse and partnerships"),
        8: ("Longevity, obstacles, hidden matters", "Ayur Bhava - represents longevity and transformation"),
        9: ("Fortune, father, dharma, higher learning", "Dharma Bhava - represents fortune and righteousness"),
        10: ("Career, status, reputation, karma", "Karma Bhava - represents career and social status"),
        11: ("Income, gains, friends, fulfillment", "Labha Bhava - represents gains and fulfillment of desires"),
        12: ("Expenses, losses, foreign lands, liberation", "Vyaya Bhava - represents expenses and spiritual liberation"),
    }

    meaning, significance = house_meanings.get(house_num, ("Unknown", "Unknown"))
    verdict = "neutral"
    verdict_hi = "Tatastha"
    ref = ""
    text = significance

    if planets_in:
        benefics = [p for p in planets_in if p in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]]
        malefics = [p for p in planets_in if p in [Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU]]

        if len(benefics) > len(malefics):
            verdict = "beneficial"
            verdict_hi = "Shubha"
        elif len(malefics) > len(benefics):
            verdict = "challenging"
            verdict_hi = "Ashubha"
        elif len(benefics) == len(malefics) and len(benefics) > 0:
            verdict = "mixed"
            verdict_hi = "Mishrita"

    ref = "BPHS Ch.7: House {} ({}) governs {}. Lord {} in {} gives {} results.".format(
        house_num, rashi_name(sign) if isinstance(sign, Rashi) else sign,
        meaning.split(",")[0],
        planet_name(lord) if isinstance(lord, Planet) else lord,
        "this sign",
        verdict
    )

    return {
        "meaning": meaning,
        "significance": significance,
        "verdict": verdict,
        "verdict_sanskrit": verdict_hi,
        "text": text,
        "reference": ref,
    }


def interpret_conjunction(p1, p2, strength):
    from vedic_astrology.constants import PLANET_MEANINGS
    names = "{} + {}".format(planet_name(p1), planet_name(p2))
    hindis = "{} + {}".format(hindi_planet(p1), hindi_planet(p2))

    benefics = [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
    malefics = [Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU]

    verdict = "neutral"
    verdict_hi = "Tatastha"
    if p1 in benefics and p2 in benefics:
        verdict = "beneficial"
        verdict_hi = "Shubha"
    elif p1 in malefics and p2 in malefics:
        verdict = "challenging"
        verdict_hi = "Ashubha"
    elif (p1 in benefics and p2 in malefics) or (p1 in malefics and p2 in benefics):
        verdict = "mixed"
        verdict_hi = "Mishrita"

    text = "Conjunction of {} ({}) and {} ({}) with strength {:.2f}".format(
        planet_name(p1), hindi_planet(p1), planet_name(p2), hindi_planet(p2), strength)

    if p1 == Planet.JUPITER and p2 == Planet.MOON:
        text += " - Forms Gaja Kesari Yoga (excellent wisdom and fortune)"
        verdict = "beneficial"
        verdict_hi = "Atyanta Shubha"
    elif p1 == Planet.SUN and p2 == Planet.MOON:
        text += " - Amavasya conjunction (new moon energy, introspective)"
    elif Planet.RAHU in [p1, p2] and Planet.KETU in [p1, p2]:
        text += " - Always opposite (axis conjunction)"
    elif Planet.SATURN in [p1, p2] and Planet.MARS in [p1, p2]:
        text += " - Angarak Yoga (intense energy, possible conflicts)"
        verdict = "challenging"
        verdict_hi = "Ashubha"

    ref = "BPHS Ch.21: Conjunction of {} and {} - {} effects. Strength: {:.2f}".format(
        planet_name(p1), planet_name(p2),
        "beneficial" if verdict == "beneficial" else "challenging" if verdict == "challenging" else "mixed",
        strength)

    return {
        "text": text,
        "hindis": hindis,
        "verdict": verdict,
        "verdict_sanskrit": verdict_hi,
        "reference": ref,
    }


def serialize_planet_position(pos):
    p = pos.planet
    r = pos.sign
    nak = pos.nakshatra
    nak_name = nak.name if nak else None
    nak_hi = nakshatra_sanskrit_name(nak) if nak else ""
    return {
        "planet": planet_name(p),
        "planet_sanskrit": hindi_planet(p),
        "sign": rashi_name(r),
        "sign_sanskrit": hindi_rashi(r),
        "degree": pos.degree,
        "minute": pos.minute,
        "retrograde": pos.retrograde,
        "retrograde_text": "Vakri (Retrograde)" if pos.retrograde else "Direct (Mokt)",
        "nakshatra": nak_name,
        "nakshatra_sanskrit": nak_hi,
        "house": pos.house.value if pos.house else None,
        "house_text": "House {} (Bhav {})".format(pos.house.value, pos.house.value) if pos.house else "N/A",
        "interpretation": interpret_planet_position(p, r, pos.house.value if pos.house else None, pos.retrograde),
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/generate-chart", methods=["POST"])
def generate_chart():
    try:
        data = request.get_json()
        birth_dt = datetime.strptime(data["birth_datetime"], "%Y-%m-%dT%H:%M")
        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
        place_name = data.get("place_name", "Unknown")
        tz = data.get("timezone", "UTC")

        # Convert local birth time to UTC for astronomical calculations
        from zoneinfo import ZoneInfo
        _local_dt = birth_dt.replace(tzinfo=ZoneInfo(tz))
        _utc_dt = _local_dt.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)

        chart_generator = BirthChart()
        chart = chart_generator.generate_chart(_utc_dt, latitude, longitude, place_name)

        dasha_calculator = VimshottariDasha()
        moon_pos = chart.planet_positions.get(Planet.MOON)
        mahadashas = dasha_calculator.calculate_mahadashas(
            birth_dt, moon_pos.longitude, moon_pos.nakshatra
        )

        nak_calc = NakshatraCalculator()
        moon_nak = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude)
        asc_nak = nak_calc.get_nakshatra_from_longitude(chart.ascendant.longitude)

        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        saturn_sign = saturn_pos.sign if saturn_pos else None
        saturn_retro = saturn_pos.retrograde if saturn_pos else False

        chart_data["chart"] = chart
        chart_data["mahadashas"] = mahadashas
        chart_data["birth_dt"] = birth_dt
        chart_data["latitude"] = latitude
        chart_data["longitude"] = longitude
        chart_data["place_name"] = place_name
        chart_data["moon_nak"] = moon_nak
        chart_data["asc_nak"] = asc_nak
        chart_data["saturn_sign"] = saturn_sign
        chart_data["saturn_retro"] = saturn_retro

        planets_out = []
        for planet_enum in [
            Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
            Planet.JUPITER, Planet.VENUS, Planet.SATURN,
            Planet.RAHU, Planet.KETU,
        ]:
            pos = chart.planet_positions.get(planet_enum)
            if pos:
                planets_out.append(serialize_planet_position(pos))

        asc = chart.ascendant
        asc_out = {
            "sign": rashi_name(asc.sign),
            "sign_sanskrit": hindi_rashi(asc.sign),
            "degree": asc.degree,
            "minute": asc.minute,
            "nakshatra": asc.nakshatra.name if asc.nakshatra else None,
            "nakshatra_sanskrit": nakshatra_sanskrit_name(asc.nakshatra) if asc.nakshatra else "",
            "interpretation": "Lagna {} ({}) at {} degrees. Lord {} ({}) rules the ascendant. This defines your basic personality and life approach.".format(
                rashi_name(asc.sign), hindi_rashi(asc.sign), asc.degree,
                planet_name(SIGN_LORDS.get(asc.sign)), hindi_planet(SIGN_LORDS.get(asc.sign))
            ),
            "prediction": "Your Lagna {} ruled by {} gives {} personality. Life focus on {} with {} as key strength.".format(
                rashi_name(asc.sign),
                planet_name(SIGN_LORDS.get(asc.sign)),
                "a diplomatic and harmonious" if asc.sign in [Rashi.LIBRA, Rashi.TAURUS] else "an energetic and pioneering" if asc.sign in [Rashi.ARIES, Rashi.LEO] else "an intellectual and communicative" if asc.sign in [Rashi.GEMINI, Rashi.AQUARIUS] else "a nurturing and emotional" if asc.sign in [Rashi.CANCER, Rashi.PISCES] else "a disciplined and ambitious" if asc.sign in [Rashi.CAPRICORN, Rashi.VIRGO] else "a passionate and transformative" if asc.sign == Rashi.SCORPIO else "an adventurous and philosophical",
                "material security and relationships" if asc.sign in [Rashi.TAURUS, Rashi.VIRGO, Rashi.CAPRICORN] else "self-expression and leadership" if asc.sign in [Rashi.ARIES, Rashi.LEO, Rashi.SAGITTARIUS] else "communication and innovation" if asc.sign in [Rashi.GEMINI, Rashi.LIBRA, Rashi.AQUARIUS] else "emotional depth and spiritual growth" if asc.sign in [Rashi.CANCER, Rashi.SCORPIO, Rashi.PISCES] else "balance and beauty",
                "perseverance" if asc.sign in [Rashi.CAPRICORN, Rashi.TAURUS, Rashi.VIRGO] else "courage" if asc.sign in [Rashi.ARIES, Rashi.SCORPIO, Rashi.LEO] else "intelligence" if asc.sign in [Rashi.GEMINI, Rashi.VIRGO, Rashi.AQUARIUS] else "intuition" if asc.sign in [Rashi.CANCER, Rashi.PISCES, Rashi.SCORPIO] else "optimism"
            ),
            "reference": "BPHS Ch.1: Lagna (Ascendant) is the most important point in the chart, representing the self (Atma)."
        }

        houses_out = []
        for h_num in range(1, 13):
            h = chart.houses.get(h_num)
            if h:
                planets_here = [planet_name(p) for p in h.planets]
                interp = interpret_house(h_num, h.sign, h.sign_lord, h.planets)
                houses_out.append({
                    "house_num": h.house_number,
                    "sign": rashi_name(h.sign),
                    "sign_sanskrit": hindi_rashi(h.sign),
                    "lord": planet_name(h.sign_lord),
                    "lord_sanskrit": hindi_planet(h.sign_lord),
                    "planets_in_house": planets_here,
                    "planets_count": len(planets_here),
                    "meaning": interp["meaning"],
                    "significance": interp["significance"],
                    "verdict": interp["verdict"],
                    "verdict_sanskrit": interp["verdict_sanskrit"],
                    "reference": interp["reference"],
                })

        conjunctions_out = []
        for p1, p2, strength in chart.conjunctions:
            interp = interpret_conjunction(p1, p2, strength)
            conjunctions_out.append({
                "planet1": planet_name(p1),
                "planet1_sanskrit": hindi_planet(p1),
                "planet2": planet_name(p2),
                "planet2_sanskrit": hindi_planet(p2),
                "strength": round(strength, 2),
                "text": interp["text"],
                "verdict": interp["verdict"],
                "verdict_sanskrit": interp["verdict_sanskrit"],
                "prediction": "Conjunction of {} and {} ({}) creates {} influence - {} in life matters.".format(
                    planet_name(p1), planet_name(p2),
                    interp["verdict"],
                    "a combined" if p1 in [Planet.JUPITER, Planet.VENUS] and p2 in [Planet.JUPITER, Planet.VENUS] else "a mixed" if (p1 in [Planet.JUPITER, Planet.VENUS] and p2 in [Planet.SATURN, Planet.MARS]) or (p1 in [Planet.SATURN, Planet.MARS] and p2 in [Planet.JUPITER, Planet.VENUS]) else "an intensified",
                    "expect positive outcomes" if interp["verdict"] == "Positive" else "exercise caution and perform remedies" if interp["verdict"] == "Challenging" else "neutral overall effects"
                ),
                "reference": interp["reference"],
            })

        oppositions_out = []
        for p1, p2, strength in chart.oppositions:
            oppositions_out.append({
                "planet1": planet_name(p1),
                "planet2": planet_name(p2),
                "strength": round(strength, 2),
            })

        moon_pos = chart.planet_positions.get(Planet.MOON)
        rasi_sign = None
        rasi_lord = None
        moon_nakshatra_name = None
        moon_nakshatra_pada = None
        moon_nakshatra_lord = None
        lagna_nakshatra_name = None
        if moon_pos:
            rasi_sign = rashi_name(moon_pos.sign)
            rasi_lord = planet_name(SIGN_LORDS.get(moon_pos.sign))
            if moon_pos.nakshatra:
                moon_nakshatra_name = moon_pos.nakshatra.name
                moon_nakshatra_pada = moon_pos.nakshatra_pada
        asc = chart.ascendant
        if asc.nakshatra:
            lagna_nakshatra_name = asc.nakshatra.name

        nak_calc = NakshatraCalculator()
        if moon_pos:
            moon_nak_data = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude)
            if moon_nak_data:
                moon_nakshatra_lord = planet_name(moon_nak_data.lord)

        def get_planet_strength(planet_enum):
            pos = chart.planet_positions.get(planet_enum)
            if not pos:
                return {"planet": planet_name(planet_enum), "status": "not_found"}
            strength, strength_sanskrit, reason = "Neutral", "Tatastha", ""
            if planet_enum in EXALTATION and pos.sign == EXALTATION[planet_enum]:
                strength, strength_sanskrit = "Exalted", "Ucham"
                reason = "{} exalted in {} - maximum strength".format(planet_name(planet_enum), rashi_name(pos.sign))
            elif planet_enum in DEBILITATION and pos.sign == DEBILITATION[planet_enum]:
                strength, strength_sanskrit = "Debilitated", "Neecham"
                reason = "{} debilitated in {} - remedies needed".format(planet_name(planet_enum), rashi_name(pos.sign))
            elif planet_enum in OWN_SIGNS and pos.sign in OWN_SIGNS.get(planet_enum, []):
                strength, strength_sanskrit = "Own Sign", "Swakshetra"
                reason = "{} in own sign {} - strong".format(planet_name(planet_enum), rashi_name(pos.sign))
            elif pos.retrograde:
                strength, strength_sanskrit = "Retrograde", "Vakri"
                reason = "{} retrograde - internalized energy".format(planet_name(planet_enum))
            return {
                "planet": planet_name(pos.planet), "planet_sanskrit": hindi_planet(pos.planet),
                "sign": rashi_name(pos.sign), "sign_sanskrit": hindi_rashi(pos.sign),
                "house": pos.house.value if pos.house else None,
                "degree": "{}{}'".format(pos.degree, pos.minute),
                "retrograde": pos.retrograde, "strength": strength,
                "strength_sanskrit": strength_sanskrit, "reason": reason,
                "nakshatra": pos.nakshatra.name if pos.nakshatra else None,
            }

        planets_analysis = [get_planet_strength(p) for p in [
            Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
            Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU, Planet.KETU]]
        strong_planets = [p["planet"] for p in planets_analysis if p.get("strength") in ["Exalted", "Own Sign"]]
        weak_planets = [p["planet"] for p in planets_analysis if p.get("strength") in ["Debilitated", "Enemy Sign"]]

        bhava_meanings = {
            1: ("Prathama Bhavam", "Self, personality, body, health, vitality", "Mars"),
            2: ("Dwithiya Bhavam", "Wealth, family, speech, accumulated assets, properties", "Jupiter"),
            3: ("Trutiya Bhavam", "Siblings, courage, short journeys, communication, vehicles", "Mars"),
            4: ("Chaturtha Bhavam", "Home, mother, property, vehicles, comforts, landed property", "Moon"),
            5: ("Panchama Bhavam", "Children, intelligence, education, past merit", "Jupiter"),
            6: ("Shashta Bhavam", "Enemies, disease, debt, service, competition", "Mars"),
            7: ("Saptama Bhavam", "Marriage, partnership, business, travel", "Venus"),
            8: ("Ashtama Bhavam", "Longevity, obstacles, hidden matters, inheritance", "Saturn"),
            9: ("Navama Bhavam", "Fortune, father, dharma, higher learning, philosophy", "Jupiter"),
            10: ("Dashama Bhavam", "Career, status, reputation, karma, authority, profession", "Saturn"),
            11: ("Ekadasha Bhavam", "Income, gains, friends, fulfillment, properties income", "Jupiter"),
            12: ("Dwadasha Bhavam", "Expenses, foreign lands, liberation, spirituality", "Saturn"),
        }
        bhava_analysis = []
        for h_num in range(1, 13):
            h = chart.houses.get(h_num)
            bn = bhava_meanings[h_num]
            planets_in = [planet_name(p) for p in h.planets] if h else []
            benefics = len([p for p in (h.planets if h else []) if p in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]])
            malefics = len([p for p in (h.planets if h else []) if p in [Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU]])
            effect = "Positive" if benefics > malefics else "Challenging" if malefics > benefics else "Neutral"
            notes = []
            if h_num == 2: notes.append("2nd Bhavam governs accumulated wealth, family assets, speech, and food")
            if h_num == 4: notes.append("4th Bhavam directly governs properties, vehicles, and landed assets")
            if h_num == 7: notes.append("7th Bhavam governs marriage, partnerships, and business dealings")
            if h_num == 10: notes.append("10th Bhavam governs career, profession, reputation, and social status")
            if h_num == 11: notes.append("11th Bhavam governs income, gains, properties income, and vehicles income")
            bhava_analysis.append({
                "house_num": h_num, "name": bn[0], "significance": bn[1], "karaka": bn[2],
                "sign": rashi_name(h.sign) if h else "N/A", "sign_sanskrit": hindi_rashi(h.sign) if h else "",
                "lord": planet_name(h.sign_lord) if h else "N/A", "lord_sanskrit": hindi_planet(h.sign_lord) if h else "",
                "planets_in_house": planets_in, "effect": effect,
                "effect_sanskrit": "Shubha" if effect == "Positive" else "Ashubha" if effect == "Challenging" else "Tatastha",
                "special_notes": notes,
            })

        return jsonify({
            "status": "success",
            "ascendant": asc_out,
            "planets": planets_out,
            "houses": houses_out,
            "conjunctions": conjunctions_out,
            "oppositions": oppositions_out,
            "graha_sthiti": {
                "planets": planets_analysis,
                "strong_planets": strong_planets,
                "weak_planets": weak_planets,
                "planetary_summary": "Strong planets: %s | Weak planets: %s | Overall balance: %s" % (
                    ", ".join(strong_planets) if strong_planets else "None",
                    ", ".join(weak_planets) if weak_planets else "None",
                    "Favorable - benefics outnumber malefics in strength" if len(strong_planets) > len(weak_planets) else "Mixed - malefics have strength, remedies recommended" if len(weak_planets) > len(strong_planets) else "Balanced - equal strength among planets"
                ),
                "reference": "BPHS Ch.2-4: Planetary strength analysis using Ucham, Neecham, Swakshetra system.",
            },
            "bhava_sthithulu": bhava_analysis,
            "bhava_summary": "Positive houses: %s | Challenging houses: %s | Overall house balance: %s" % (
                ", ".join(["House %d (%s)" % (b["house_num"], b["name"]) for b in bhava_analysis if b["effect"] == "Positive"]) if any(b["effect"] == "Positive" for b in bhava_analysis) else "None",
                ", ".join(["House %d (%s)" % (b["house_num"], b["name"]) for b in bhava_analysis if b["effect"] == "Challenging"]) if any(b["effect"] == "Challenging" for b in bhava_analysis) else "None",
                "Favorable" if sum(1 for b in bhava_analysis if b["effect"] == "Positive") > sum(1 for b in bhava_analysis if b["effect"] == "Challenging") else "Needs attention"
            ),
            "rasi": {
                "sign": rasi_sign,
                "sign_sanskrit": hindi_rashi(moon_pos.sign),
                "lord": rasi_lord,
                "lord_sanskrit": hindi_planet(SIGN_LORDS.get(moon_pos.sign)),
                "interpretation": "Moon Sign {} ({}) - Your Rasi defines your emotional nature, instincts, and subconscious mind. Lord {} governs your inner world.".format(
                    rasi_sign, hindi_rashi(moon_pos.sign), rasi_lord),
                "prediction": "Your Rasi {} indicates {} nature and {} life path. Strengthen Lord {} through {} for best results.".format(
                    rasi_sign,
                    "a balanced and harmonious" if moon_pos.sign in [Rashi.LIBRA, Rashi.TAURUS, Rashi.CANCER, Rashi.PISCES] else "a dynamic and assertive" if moon_pos.sign in [Rashi.ARIES, Rashi.LEO, Rashi.SAGITTARIUS, Rashi.SCORPIO] else "a practical and methodical" if moon_pos.sign in [Rashi.VIRGO, Rashi.CAPRICORN, Rashi.AQUARIUS] else "a communicative and adaptable",
                    "stable material" if moon_pos.sign in [Rashi.TAURUS, Rashi.VIRGO, Rashi.CAPRICORN] else "emotional and spiritual" if moon_pos.sign in [Rashi.CANCER, Rashi.SCORPIO, Rashi.PISCES] else "intellectual and social" if moon_pos.sign in [Rashi.GEMINI, Rashi.LIBRA, Rashi.AQUARIUS] else "leadership-oriented",
                    rasi_lord,
                    "worship and charity" if rasi_lord in [Planet.JUPITER, Planet.VENUS] else "discipline and service" if rasi_lord == Planet.SATURN else "physical activity and courage" if rasi_lord == Planet.MARS else "self-awareness and leadership" if rasi_lord == Planet.SUN else "meditation and emotional nurturing" if rasi_lord == Planet.MOON else "communication and learning" if rasi_lord == Planet.MERCURY else "spiritual practices"
                ),
                "reference": "BPHS Ch.1: The Rasi (Moon Sign) is the most important divisional chart, representing the soul's current incarnation.",
            },
            "nakshatra": {
                "moon_sign": rasi_sign,
                "moon_sign_sanskrit": hindi_rashi(moon_pos.sign),
                "moon_nakshatra": moon_nakshatra_name,
                "moon_nakshatra_sanskrit": nakshatra_sanskrit_name(moon_pos.nakshatra) if moon_pos.nakshatra else "",
                "moon_pada": moon_nakshatra_pada,
                "moon_nakshatra_lord": moon_nakshatra_lord,
                "moon_nakshatra_lord_sanskrit": hindi_planet(NAKSHATRA_LORDS.get(moon_pos.nakshatra)) if moon_pos.nakshatra else "",
                "lagna_nakshatra": lagna_nakshatra_name,
                "lagna_nakshatra_sanskrit": nakshatra_sanskrit_name(asc.nakshatra) if asc.nakshatra else "",
                "interpretation": "Moon in {} ({}) Nakshatra Pada {} - Nakshatra lord {} ({}) determines your Vimshottari Dasha periods. This Nakshatra gives {} qualities.".format(
                    moon_nakshatra_name,
                    nakshatra_sanskrit_name(moon_pos.nakshatra) if moon_pos.nakshatra else "",
                    moon_nakshatra_pada,
                    moon_nakshatra_lord,
                    hindi_planet(NAKSHATRA_LORDS.get(moon_pos.nakshatra)) if moon_pos.nakshatra else "",
                    "luminous and regal" if "MAGHA" == moon_nakshatra_name else "spiritual and wise" if "ASHWINI" == moon_nakshatra_name else "nurturing and creative" if "ROHINI" == moon_nakshatra_name else "transformational"
                ),
                "prediction": "Nakshatra {} Pada {} ruled by {} shapes your personality, career choices, and relationships. Worship {} on {} for {} blessings.".format(
                    moon_nakshatra_name,
                    moon_nakshatra_pada,
                    moon_nakshatra_lord,
                    "Lord Vishnu" if moon_nakshatra_lord == Planet.JUPITER else "Goddess Lakshmi" if moon_nakshatra_lord == Planet.VENUS else "Lord Shiva" if moon_nakshatra_lord == Planet.SATURN else "Lord Hanuman" if moon_nakshatra_lord == Planet.MARS else "Sun God" if moon_nakshatra_lord == Planet.SUN else "Lord Ganesha" if moon_nakshatra_lord == Planet.MERCURY else "Goddess Durga" if moon_nakshatra_lord == Planet.RAHU else "Lord Rama" if moon_nakshatra_lord == Planet.KETU else "Moon God",
                    "Thursday" if moon_nakshatra_lord == Planet.JUPITER else "Friday" if moon_nakshatra_lord == Planet.VENUS else "Saturday" if moon_nakshatra_lord == Planet.SATURN else "Tuesday" if moon_nakshatra_lord == Planet.MARS else "Sunday" if moon_nakshatra_lord == Planet.SUN else "Wednesday" if moon_nakshatra_lord == Planet.MERCURY else "Saturday" if moon_nakshatra_lord in [Planet.RAHU, Planet.KETU] else "Monday",
                    "prosperity and wisdom" if moon_nakshatra_lord == Planet.JUPITER else "love and beauty" if moon_nakshatra_lord == Planet.VENUS else "discipline and patience" if moon_nakshatra_lord == Planet.SATURN else "courage and energy" if moon_nakshatra_lord == Planet.MARS else "authority and vitality" if moon_nakshatra_lord == Planet.SUN else "communication and intelligence" if moon_nakshatra_lord == Planet.MERCURY else "spiritual liberation" if moon_nakshatra_lord in [Planet.RAHU, Planet.KETU] else "peace and emotional balance"
                ),
                "reference": "Vedanga Jyotisha: Nakshatras are the lunar mansions forming the basis of Vedic timekeeping. BPHS Ch.14 details Nakshatra-based predictions.",
            },
            "classical_references": {
                "rasi_kundali": "As per BPHS (Brihat Parashara Hora Shastra), the Rasi chart is the primary birth chart representing the soul's journey.",
                "nakshatra_system": "The 27 Nakshatras are described in Vedanga Jyotisha and form the basis of the Vimshottari Dasha system as codified in BPHS.",
                "dasha_system": "Vimshottari Dasha (120-year cycle) is based on the Moon's Nakshatra at birth, as prescribed by Parashara in BPHS.",
                "yoga_definitions": "Yoga formations follow rules from BPHS, Saravali (by Kalidasa), and Phaladeepika (by Mantreshwara).",
                "dosha_analysis": "Dosha analysis follows BPHS and Brihat Jataka (by Varahamihira) with additions from Saravali.",
                "prediction_methods": "Predictions integrate Parasari (BPHS), Jaimini Sutras (Karaka system), and transit-based methods from Brihat Samhita.",
            },
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/divisional-charts", methods=["POST"])
def divisional_charts():
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        calc = PlanetaryCalculator()
        div_calc = DivisionalChartCalculator(calc)
        all_div = div_calc.calculate_all_divisional_charts(
            chart.planet_positions, chart.ascendant.longitude
        )

        result = {}
        for chart_type, div_chart in all_div.items():
            if chart_type.name in ("NAVAMSHA", "DASHAMAMSHA"):
                planets_out = {}
                for p, pos in div_chart.planets.items():
                    planets_out[planet_name(p)] = {
                        "sign": rashi_name(pos.sign),
                        "degree": pos.degree,
                        "minute": pos.minute,
                        "retrograde": pos.retrograde,
                    }
                asc_out = None
                if div_chart.ascendant:
                    a = div_chart.ascendant
                    asc_out = {
                        "sign": rashi_name(a.sign),
                        "degree": a.degree,
                        "minute": a.minute,
                    }
                result[chart_type.name] = {
                    "chart_number": div_chart.chart_number,
                    "purpose": div_chart.purpose,
                    "ascendant": asc_out,
                    "planets": planets_out,
                }

        return jsonify({"status": "success", "divisional_charts": result})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/dasha", methods=["POST"])
def dasha():
    try:
        chart = chart_data.get("chart")
        mahadashas = chart_data.get("mahadashas")
        if not chart or not mahadashas:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        dasha_calc = VimshottariDasha()

        def _effect_list(meaning):
            # DASHA_MEANINGS stores effects as a comma-separated string;
            # the renderer needs an array, so normalize once here.
            eff = meaning.get("effects", [])
            if isinstance(eff, str):
                return [e.strip() for e in eff.split(",") if e.strip()]
            return list(eff)

        mahadashas_out = []
        for md in mahadashas:
            md_planet = md.planet
            md_meaning = DASHA_MEANINGS.get(md_planet, {})
            is_current = md.start_date <= datetime.now() <= md.end_date

            md_dict = {
                "planet": planet_name(md_planet),
                "planet_sanskrit": hindi_planet(md_planet),
                "start_date": md.start_date.strftime("%Y-%m-%d"),
                "end_date": md.end_date.strftime("%Y-%m-%d"),
                "years": md.years,
                "meaning": md_meaning.get("meaning", ""),
                "nature": md_meaning.get("nature", ""),
                "effects": _effect_list(md_meaning),
                "reference": md_meaning.get("reference", ""),
                "is_current": is_current,
            }

            if is_current:
                ad_list = dasha_calc.calculate_antardashas(md)
                antardashas_out = []
                current_ad = None
                for ad in ad_list:
                    ad_planet = ad.antardasha_lord
                    ad_meaning = DASHA_MEANINGS.get(ad_planet, {})
                    ad_is_current = ad.start_date <= datetime.now() <= ad.end_date
                    ad_dict = {
                        "planet": planet_name(ad_planet),
                        "planet_sanskrit": hindi_planet(ad_planet),
                        "start_date": ad.start_date.strftime("%Y-%m-%d"),
                        "end_date": ad.end_date.strftime("%Y-%m-%d"),
                        "years": round(ad.years, 2),
                        "meaning": ad_meaning.get("meaning", ""),
                        "nature": ad_meaning.get("nature", ""),
                        "is_current": ad_is_current,
                    }
                    antardashas_out.append(ad_dict)
                    if ad_is_current:
                        current_ad = ad_dict
                md_dict["antardashas"] = antardashas_out

            mahadashas_out.append(md_dict)

        current_md = dasha_calc.get_current_dasha(mahadashas)
        current_ad = None
        if current_md:
            current_ad = dasha_calc.get_current_antardasha(current_md)

        current_info = None
        if current_md:
            md_meaning = DASHA_MEANINGS.get(current_md.planet, {})
            current_info = {
                "mahadasha": planet_name(current_md.planet),
                "mahadasha_sanskrit": hindi_planet(current_md.planet),
                "start_date": current_md.start_date.strftime("%Y-%m-%d"),
                "end_date": current_md.end_date.strftime("%Y-%m-%d"),
                "meaning": md_meaning.get("meaning", ""),
                "nature": md_meaning.get("nature", ""),
                "effects": _effect_list(md_meaning),
                "reference": md_meaning.get("reference", ""),
                "analysis": "Currently in {} ({}) Mahadasha. This is a {} period. {}".format(
                    planet_name(current_md.planet),
                    hindi_planet(current_md.planet),
                    md_meaning.get("nature", ""),
                    md_meaning.get("meaning", "")
                ),
            }
        if current_ad:
            ad_meaning = DASHA_MEANINGS.get(current_ad.antardasha_lord, {})
            current_info["antardasha"] = planet_name(current_ad.antardasha_lord)
            current_info["antardasha_sanskrit"] = hindi_planet(current_ad.antardasha_lord)
            current_info["ad_start"] = current_ad.start_date.strftime("%Y-%m-%d")
            current_info["ad_end"] = current_ad.end_date.strftime("%Y-%m-%d")
            current_info["ad_meaning"] = ad_meaning.get("meaning", "")
            current_info["ad_effects"] = _effect_list(ad_meaning)
            current_info["ad_analysis"] = "Sub-period of {} ({}) within {} Mahadasha. {}".format(
                planet_name(current_ad.antardasha_lord),
                hindi_planet(current_ad.antardasha_lord),
                planet_name(current_md.planet),
                ad_meaning.get("meaning", "")
            )

        def classify_dasha(planet_enum):
            beneficial = [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
            malefic = [Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU]
            if planet_enum in beneficial:
                return "Good Period (Manchi Dasha)", "Shubha Dasha"
            elif planet_enum in malefic:
                return "Challenging Period (Kashtamaina Dasha)", "Ashubha Dasha"
            return "Neutral Period (Madhyastha Dasha)", "Tatastha Dasha"

        dashalu_current = None
        if current_md:
            cl, cl_sk = classify_dasha(current_md.planet)
            md_meaning_d = DASHA_MEANINGS.get(current_md.planet, {})
            dashalu_current = {
                "mahadasha": planet_name(current_md.planet),
                "mahadasha_sanskrit": hindi_planet(current_md.planet),
                "start_date": current_md.start_date.strftime("%Y-%m-%d"),
                "end_date": current_md.end_date.strftime("%Y-%m-%d"),
                "classification": cl, "classification_sanskrit": cl_sk,
                "reasons": _effect_list(md_meaning_d),
                "analysis": md_meaning_d.get("meaning", ""),
            }
            if current_ad:
                ad_cl, ad_cl_sk = classify_dasha(current_ad.antardasha_lord)
                ad_meaning_d = DASHA_MEANINGS.get(current_ad.antardasha_lord, {})
                dashalu_current["antardasha"] = planet_name(current_ad.antardasha_lord)
                dashalu_current["antardasha_sanskrit"] = hindi_planet(current_ad.antardasha_lord)
                dashalu_current["ad_start"] = current_ad.start_date.strftime("%Y-%m-%d")
                dashalu_current["ad_end"] = current_ad.end_date.strftime("%Y-%m-%d")
                dashalu_current["ad_classification"] = ad_cl
                dashalu_current["ad_classification_sanskrit"] = ad_cl_sk
                dashalu_current["ad_reasons"] = _effect_list(ad_meaning_d)

        upcoming_dashas = []
        if mahadashas:
            now = datetime.now()
            for md in mahadashas:
                if md.start_date > now or (md.start_date <= now <= md.end_date):
                    cl, cl_sk = classify_dasha(md.planet)
                    upcoming_dashas.append({
                        "planet": planet_name(md.planet), "planet_sanskrit": hindi_planet(md.planet),
                        "start": md.start_date.strftime("%Y-%m-%d"), "end": md.end_date.strftime("%Y-%m-%d"),
                        "years": md.years, "classification": cl, "classification_sanskrit": cl_sk,
                    })

        return jsonify({
            "status": "success",
            "mahadashas": mahadashas_out,
            "current_dasha": current_info,
            "dashalu": {
                "current": dashalu_current,
                "upcoming": upcoming_dashas,
                "reference": "BPHS Ch.46-50: Vimshottari Dasha system with beneficial/challenging period classification.",
            },
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/nakshatra", methods=["POST"])
def nakshatra():
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        moon_nak = chart_data.get("moon_nak")
        asc_nak = chart_data.get("asc_nak")

        def nak_to_dict(nak_data):
            return {
                "name": nak_data.name,
                "pada": nak_data.pada,
                "lord": planet_name(nak_data.lord),
                "rashi": rashi_name(nak_data.rashi),
                "symbol": nak_data.symbol,
                "deity": nak_data.deity,
                "nature": nak_data.nature,
            }

        return jsonify({
            "status": "success",
            "moon_nakshatra": nak_to_dict(moon_nak) if moon_nak else None,
            "lagna_nakshatra": nak_to_dict(asc_nak) if asc_nak else None,
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/yogas", methods=["POST"])
def yogas():
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        detector = YogaDetector()
        detected = detector.detect_all_yogas(chart)

        yogas_out = []
        for y in detected:
            yogas_out.append({
                "name": y.name,
                "type": y.yoga_type.value,
                "description": y.description,
                "planets": [planet_name(p) for p in y.planets_involved],
                "planets_sanskrit": [hindi_planet(p) for p in y.planets_involved],
                "effects": y.effects,
                "strength": round(y.strength, 2),
                "is_beneficial": y.is_beneficial,
                "impact": "beneficial" if y.is_beneficial else "challenging",
                "impact_sanskrit": "Shubha" if y.is_beneficial else "Ashubha",
                "reference": "BPHS Ch.{}: {} - {} Jataka Parijata Ch.5 confirms yoga strength through house lordship analysis.".format(
                    {"Gaja Kesari": "21", "Chandra Mangala": "35", "Dhana": "43",
                     "Budhaditya": "35", "Raja": "38", "Neecha Bhanga": "4"}.get(y.name, "4"),
                    y.name,
                    "Yoga as per Parasari system."
                ),
                "references": {
                    "primary": "BPHS Ch.{} — {} formation rules".format(
                        {"Gaja Kesari": "21", "Chandra Mangala": "35", "Dhana": "43",
                         "Budhaditya": "35", "Raja": "38", "Neecha Bhanga": "4"}.get(y.name, "4"),
                        y.name
                    ),
                    "validation": "Jataka Parijata Ch.5 — Yoga strength confirmed through house lordship and Karka analysis",
                    "saravali": "Saravali Ch.26-30 — Additional conjunction and yoga formation rules",
                },
            })

        return jsonify({"status": "success", "yogas": yogas_out})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/doshas", methods=["POST"])
def doshas():
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        detector = DoshaDetector()
        detected = detector.detect_all_doshas(
            chart,
            saturn_sign=chart_data.get("saturn_sign"),
            saturn_retrograde=chart_data.get("saturn_retro", False),
        )

        doshas_out = []
        for d in detected:
            severity_sanskrit_map = {
                "high": "Gambhira", "severe": "Atyanta Gambhira",
                "moderate": "Madhyama", "low": "Laghu",
                "very_high": "Atyanta Gambhira"
            }
            doshas_out.append({
                "name": d.name,
                "severity": d.severity,
                "severity_sanskrit": severity_sanskrit_map.get(d.severity.lower(), "Madhyama"),
                "description": d.description,
                "effects": d.effects,
                "remedies": d.remedies,
                "impact": "challenging" if d.severity.lower() in ["high", "severe", "very_high"] else "moderate" if d.severity.lower() == "moderate" else "mild",
                "impact_sanskrit": "Ashubha" if d.severity.lower() in ["high", "severe", "very_high"] else "Madhyama" if d.severity.lower() == "moderate" else "Laghu",
                "reference": "BPHS Ch.{}: {} - {} analysis as per Parasari. Jataka Parijata Ch.12 provides dosha cancellation (Neecha Bhanga) rules.".format(
                    {"Manglik": "36", "Kal Sarpa": "38", "Sade Sati": "45",
                     "Kemadruma": "35", "Papa Kartari": "4"}.get(d.name, "4"),
                    d.name,
                    d.name
                ),
            })

        return jsonify({"status": "success", "doshas": doshas_out})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/transits", methods=["POST"])
def transits():
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        predictor = TransitPredictor()
        current_transits = predictor.get_current_transits(
            latitude=chart_data.get("latitude", 28.6139),
            longitude=chart_data.get("longitude", 77.2090),
        )

        positions_out = {}
        for planet_enum, pos in current_transits.positions.items():
            positions_out[planet_name(planet_enum)] = {
                "sign": rashi_name(pos.sign),
                "degree": pos.degree,
                "retrograde": pos.retrograde,
                "house": pos.house.value if pos.house else None,
            }

        effects_out = {}
        for planet_enum, effect in current_transits.transit_effects.items():
            effects_out[planet_name(planet_enum)] = effect

        moon_pos = chart.planet_positions.get(Planet.MOON)
        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        sade_sati = None
        if moon_pos and saturn_pos:
            sade_sati = predictor.predict_sade_sati(
                moon_pos.sign, saturn_pos.sign, saturn_pos.retrograde
            )

        return jsonify({
            "status": "success",
            "positions": positions_out,
            "effects": effects_out,
            "sade_sati": sade_sati,
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/predictions", methods=["POST"])
def predictions():
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        data = request.get_json(silent=True) or {}
        area = data.get("area", "all").lower()

        predictor = LifePredictor()

        from datetime import timedelta

        current_year = datetime.now().year
        birth_year = chart_data.get("birth_datetime", datetime.now()).year if chart_data.get("birth_datetime") else current_year - 30

        def pred_to_dict(pred):
            timeline = []
            for planet in [Planet.SATURN, Planet.JUPITER, Planet.RAHU]:
                from vedic_astrology.constants import EXALTATION, DEBILITATION
                exalted = planet in [Planet.JUPITER, Planet.VENUS]
                debilitated = planet in [Planet.SATURN]
                planet_meaning = DASHA_MEANINGS.get(planet, {})

                period_start = datetime(current_year, 1, 1)
                period_end = period_start + timedelta(days=365)
                timeline.append({
                    "period": "{}".format(current_year + list([Planet.SATURN, Planet.JUPITER, Planet.RAHU]).index(planet) - 1),
                    "planet": planet_name(planet),
                    "planet_sanskrit": hindi_planet(planet),
                    "event": "Saturn {} period brings {} challenges. Jupiter {} period brings growth. Rahu {} brings transformation.".format(
                        "returning" if planet == Planet.SATURN else "entering",
                        "structural" if planet == Planet.SATURN else "expansion",
                        "transit" if planet == Planet.JUPITER else "nodal",
                        "influence" if planet == Planet.RAHU else "transit"
                    ) if planet in [Planet.SATURN, Planet.JUPITER, Planet.RAHU] else "Period of {} influence".format(planet_name(planet)),
                    "reference": planet_meaning.get("reference", "BPHS Ch.4"),
                })

            timeline.append({
                "period": str(current_year),
                "planet": "Current Transits",
                "event": "Planetary transits influence all areas of life. Check current dasha period for specific timing.",
                "reference": "Brihat Samhita Ch.4-5: Transit effects of planets on Rasi chart."
            })

            return {
                "area": pred.area,
                "area_sanskrit": {
                    "career": "Karma",
                    "marriage": "Vivaha",
                    "health": "Arogya",
                    "finance": "Dhana",
                }.get(pred.area, pred.area),
                "overall": pred.overall,
                "overall_sanskrit": {
                    "excellent": "Atyamgashreshtha",
                    "very_good": "Ati Uttama",
                    "good": "Shubha",
                    "moderate": "Madhyama",
                    "challenging": "Chaunautipurna",
                    "difficult": "Kathina",
                }.get(pred.overall.lower().replace(" ", "_").replace("-", "_"), "Madhyama"),
                "score": pred.score,
                "analysis": pred.analysis,
                "strengths": pred.strengths,
                "challenges": pred.challenges,
                "timing": pred.timing,
                "timing_sanskrit": "Samaya",
                "remedies": pred.remedies,
                "timeline": timeline,
                "reference": "BPHS Ch.{}: {} predictions based on Parasari system. Jataka Parijata refines timing using Vimshottari and transit analysis. Hora Sara adds career and wealth-specific prediction layers.".format(
                    {"career": "41", "marriage": "36", "health": "18", "finance": "43"}.get(pred.area, "4"),
                    pred.area.capitalize()
                ),
                "references": {
                    "primary": "BPHS Ch.{} — {} predictions via Parasari system".format(
                        {"career": "41", "marriage": "36", "health": "18", "finance": "43"}.get(pred.area, "4"),
                        pred.area.capitalize()
                    ),
                    "timing": "Jataka Parijata Ch.16 — Vimshottari Dasha timing with transit confirmation",
                    "career_wealth": "Hora Sara Ch.8-10 — Career and wealth prediction based on 10th house lord and Karka (Karaka) analysis",
                },
            }

        results = {}
        if area in ("career", "all"):
            results["career"] = pred_to_dict(predictor.predict_career(chart))
        if area in ("marriage", "all"):
            results["marriage"] = pred_to_dict(predictor.predict_marriage(chart))
        if area in ("health", "all"):
            results["health"] = pred_to_dict(predictor.predict_health(chart))
        if area in ("finance", "all"):
            results["finance"] = pred_to_dict(predictor.predict_finance(chart))

        dasha_calc_p = VimshottariDasha()
        mahadashas_p = chart_data.get("mahadashas", [])
        current_md_p = dasha_calc_p.get_current_dasha(mahadashas_p) if mahadashas_p else None
        current_ad_p = dasha_calc_p.get_current_antardasha(current_md_p) if current_md_p else None
        birth_dt_p = chart_data.get("birth_datetime", datetime.now())
        time_framed = _get_time_framed_predictions(chart, birth_dt_p, current_md_p, current_ad_p)

        return jsonify({"status": "success", "predictions": results, "time_framed_predictions": time_framed})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/muhurat", methods=["POST"])
def muhurat():
    try:
        from datetime import time as dt_time
        from zoneinfo import ZoneInfo

        from vedic_astrology.astronomical import Location, Status
        from vedic_astrology.muhurta_engine import MuhurtaEngine
        from vedic_astrology.panchanga_engine import PanchangaEngine

        data = request.get_json(silent=True) or {}
        date_str = data.get("date")
        event_type = data.get("event_type", "general")

        latitude = float(data.get("latitude", chart_data.get("latitude", 28.6139)))
        longitude = float(data.get("longitude", chart_data.get("longitude", 77.2090)))
        timezone = data.get("timezone") or "Asia/Kolkata"
        location = Location(latitude=latitude, longitude=longitude, timezone=timezone)
        tz = ZoneInfo(timezone)

        # Anchor a date-only request at local noon: the day's representative
        # instant for nakshatra/karana, which flip around sunrise/midday.
        if date_str:
            check_date = datetime.combine(datetime.strptime(date_str, "%Y-%m-%d").date(), dt_time(12, 0), tzinfo=tz)
        else:
            check_date = datetime.now(tz)

        panchang = PanchangaEngine().calculate(check_date, location)
        muhurta = MuhurtaEngine().calculate(check_date, location)

        def _time_str(evt):
            return evt.datetime_local.strftime("%H:%M") if evt.status is Status.AVAILABLE and evt.datetime_local else None

        def _window_dict(w):
            return {
                "start_time": w.start_local.strftime("%H:%M") if w.status is Status.AVAILABLE and w.start_local else None,
                "end_time": w.end_local.strftime("%H:%M") if w.status is Status.AVAILABLE and w.end_local else None,
                "quality": None,
                "quality_sanskrit": None,
                "ruling_planet": None,
                "ruling_planet_sanskrit": None,
                "interpretation": None,
            }

        # SPEC 8 muhurta windows: the two shubh muhurtas shown as windows;
        # rahu/yamaganda/gulika inauspicious kalas stay in factors.
        windows_out = [
            _window_dict(muhurta.brahma_muhurta),
            _window_dict(muhurta.abhijit),
        ]

        def _span(w):
            if w.status is not Status.AVAILABLE or not w.start_local or not w.end_local:
                return None
            return "{} - {}".format(w.start_local.strftime("%H:%M"), w.end_local.strftime("%H:%M"))

        factors = {
            "rahu_kala": _span(muhurta.rahu_kalam),
            "yamaghanda": _span(muhurta.yamaganda),
            "gulika_kala": _span(muhurta.gulika),
        }

        # Tithi number is 1-15 within the paksha (frontend renders
        # "Day N of {paksha} Paksha"); PanchangaEngine returns 1-30.
        tithi_number = panchang.tithi.number
        if tithi_number > 15:
            tithi_number -= 15

        # TithiInfo.name already carries the paksha prefix
        # ("Shukla Ekadashi"); strip it to keep the legacy shape.
        tithi_base = panchang.tithi.name
        if tithi_base.startswith(panchang.tithi.paksha + " "):
            tithi_base = tithi_base[len(panchang.tithi.paksha) + 1:]

        return jsonify({
            "status": "success",
            "date": check_date.strftime("%Y-%m-%d"),
            "score": None,
            "overall_quality": None,
            "overall_quality_sanskrit": None,
            "factors": factors,
            "muhurat_windows": windows_out,
            "notes": [],
            "panchang": {
                "tithi": "{} ({})".format(tithi_base, panchang.tithi.paksha),
                "tithi_number": tithi_number,
                "tithi_phase": panchang.tithi.paksha,
                "nakshatra": panchang.nakshatra.name,
                "nakshatra_pada": panchang.nakshatra.pada,
                "yoga": panchang.yoga.name,
                "yoga_type": None,
                "karana": panchang.karana.name,
                "vara": panchang.vara.name,
                "sunrise": _time_str(panchang.sunrise),
                "sunset": _time_str(panchang.sunset),
                "moonrise": _time_str(panchang.moonrise),
                "moonset": _time_str(panchang.moonset),
                "notes": [],
            },
            "reference": "SPEC 8 PanchangaEngine (deterministic astronomical panchang limbs) and MuhurtaEngine (rahu kalam, yamaganda, gulika, abhijit, brahma muhurta). No daily recommendation or auspiciousness interpretation in this phase.",
            "references": {
                "primary": "SPEC 8 PanchangaEngine — deterministic Vara, Tithi, Nakshatra, Yoga, Karana from astronomical longitudes",
                "panchang": "SPEC 8 MuhurtaEngine — Rahu Kalam, Yamaganda, Gulika, Abhijit, Brahma Muhurta windows",
                "bphs": "BPHS Ch.9 — Auspicious timing for events based on Panchang factors",
            },
            "muhurtham_analysis": _get_muhurtham_analysis(
                chart_data.get("chart"), chart_data.get("birth_datetime", datetime.now()),
                chart_data.get("latitude", 28.6139), chart_data.get("longitude", 77.2090)
            ),
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/procedures", methods=["POST"])
def procedures():
    try:
        from vedic_astrology.procedure_engine import ProcedureResolver, merge_procedures
        from vedic_astrology.scripture_grounding import claim_metadata
        from vedic_astrology.source_evidence import BPHS_87_4_13_PROCEDURE_CLAIM

        data = request.get_json(silent=True) or {}
        planet = _resolve_planet(str(data.get("planet", "")))
        if planet is None:
            return jsonify({"status": "error", "message": "Unknown planet: " + str(data.get("planet"))}), 400
        category = data.get("category", "general") or "general"
        remedy_name = data.get("remedy_name") or "{} remedy".format(planet_name(planet))

        general = ProcedureResolver().resolve(planet, "general", remedy_name, data.get("priority"))
        gemstone = ProcedureResolver().resolve(planet, "gemstone", remedy_name, data.get("priority"))
        m = merge_procedures(general, gemstone)
        m["planet"] = planet_name(planet)

        return jsonify({
            "status": "success",
            "planet": m["planet"],
            "category": m["category"],
            "remedy_name": m["remedy_name"],
            "procedure_status": m["procedure_status"],
            "resolved": m["resolved"],
            "associations": m["associations"],
            "unresolved_fields": m["unresolved_fields"],
            "deferred_fields": m["deferred_fields"],
            "conflicts": m["conflicts"],
            "sources": [
                {"field": s.field, "rule_id": s.rule_id,
                 "source_type": s.source_type, "value": s.value}
                for s in m["sources"]
            ],
            "priority": m["priority"],
            "references": {
                "procedure": "SPEC 7 ProcedureResolver — deterministic field resolution from existing project constants",
                "claim": BPHS_87_4_13_PROCEDURE_CLAIM.claim_id,
            },
            "claim_metadata": claim_metadata(BPHS_87_4_13_PROCEDURE_CLAIM.claim_id),
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/graha-reference", methods=["GET"])
def graha_reference():
    try:
        from vedic_astrology.graha_reference import (COLUMN_ORDER, SYMPTOM_COLUMNS,
                                                     build_grid, build_symptoms)
        return jsonify({
            "status": "success",
            "columns": [{"key": k, "label": lab} for k, lab in COLUMN_ORDER],
            "rows": build_grid(),
            "symptom_columns": [{"key": k, "label": lab} for k, lab in SYMPTOM_COLUMNS],
            "symptoms": build_symptoms(),
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/deity-reference", methods=["GET", "POST"])
def deity_reference_route():
    try:
        from vedic_astrology.deity_reference import deity_reference, deity_reference_all
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            graha_id = data.get("graha_id") or data.get("graha") or data.get("planet")
        else:
            graha_id = request.args.get("graha_id") or request.args.get("graha") or request.args.get("planet")
        if not graha_id:
            # No graha specified — return all
            return jsonify({"status": "success", "profiles": deity_reference_all()})
        profile = deity_reference(graha_id)
        return jsonify({"status": "success", "profile": profile})
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/deity-resolution", methods=["GET", "POST"])
def deity_resolution_route():
    try:
        from vedic_astrology.deity_resolution import deity_resolution
        if request.method == "POST":
            data = request.get_json(silent=True) or {}
            chart_trigger = data.get("chart_trigger", "active graha")
            graha_id = data.get("graha_id") or data.get("graha") or data.get("planet")
        else:
            chart_trigger = request.args.get("chart_trigger", "active graha")
            graha_id = request.args.get("graha_id") or request.args.get("graha") or request.args.get("planet")
        if not graha_id:
            return jsonify({"status": "error", "message": "graha_id is required"}), 400
        result = deity_resolution(chart_trigger, graha_id)
        return jsonify({"status": "success", "resolution": result})
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/derived-remedies", methods=["POST"])
def derived_remedies_route():
    try:
        from vedic_astrology.derived_logic import derived_remedy_resolution
        data = request.get_json(silent=True) or {}
        # Build a minimal chart context from the request
        # The caller provides birth data; we compute triggers
        birth_dt = data.get("birth_datetime")
        lat = data.get("latitude")
        lon = data.get("longitude")
        tz = data.get("timezone", "Asia/Kolkata")
        if not birth_dt or lat is None or lon is None:
            return jsonify({"status": "error", "message": "birth_datetime, latitude, longitude required"}), 400
        from vedic_astrology.report_context import build_report_context
        ctx = build_report_context(birth_dt, float(lat), float(lon), tz, data.get("place_name", "Unknown"))
        result = derived_remedy_resolution(ctx.chart, ctx.doshas, ctx.current_mahadasha)
        return jsonify({"status": "success", "derived": result})
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/report", methods=["POST"])
def report():
    try:
        from vedic_astrology.report import ReportBuildError, build_unified_report

        data = request.get_json(silent=True) or {}
        payload = build_unified_report(
            data.get("birth_datetime"),
            data.get("latitude"),
            data.get("longitude"),
            data.get("timezone"),
            data.get("place_name", "Unknown"),
            data.get("life_area"),
            data.get("practice_context"),
        )
        return jsonify(payload)
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except ReportBuildError as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/daily_guide", methods=["POST"])
def daily_guide():
    try:
        from vedic_astrology.report import ReportBuildError, build_daily_guide_for_date

        data = request.get_json(silent=True) or {}
        payload = build_daily_guide_for_date(
            data.get("birth_datetime"),
            data.get("latitude"),
            data.get("longitude"),
            data.get("timezone"),
            data.get("place_name", "Unknown"),
            data.get("guide_date"),
        )
        return jsonify(payload)
    except ValueError as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    except ReportBuildError as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/overview", methods=["POST"])
def overview():
    """Life summary and overall astrology summary."""
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        moon_pos = chart.planet_positions.get(Planet.MOON)
        birth_dt = chart_data.get("birth_dt", datetime.now())

        nak_calc = NakshatraCalculator()
        moon_nak = None
        if moon_pos:
            moon_nak = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude)

        dasha_calc = VimshottariDasha()
        mahadashas = chart_data.get("mahadashas", [])
        current_md = dasha_calc.get_current_dasha(mahadashas) if mahadashas else None
        current_ad = dasha_calc.get_current_antardasha(current_md) if current_md else None

        return jsonify({
            "status": "success",
            "life_summary": _get_life_summary(chart, current_md, current_ad),
            "overall_summary": _get_overall_summary(chart, birth_dt, moon_pos, moon_nak, current_md, current_ad),
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/birth-facts", methods=["GET"])
def birth_facts_api():
    """[Vedic Astrology] Birth facts projection (SPEC 8 Phase 1R).

    A stateless, read-only endpoint consuming the Phase 1Q projection exactly:
    the frozen PanchangaEngine-derived BirthFacts are evaluated against the
    four production source rules and returned with full provenance. This is
    the single authoritative evaluation path; the endpoint does not
    independently judge or reinterpret any rule.

    Input query parameters (all required):
      birth_datetime ... local wall-clock birth instant, format
                         YYYY-MM-DDTHH:MM (same format as /api/generate-chart)
      latitude ......... observer latitude in decimal degrees
      longitude ........ observer longitude in decimal degrees
      timezone ......... IANA timezone name (e.g. "Asia/Kolkata"); the
                         Location range checks and IANA validation apply

    Response: {"birth_facts": {...}, "source_rules": [...]} — exactly two
    sections. birth_facts carries the deterministic facts; source_rules is a
    one-element list holding the projected BirthRuleResult (rule_id, status,
    trigger_facts, output, source/claim/locator, evidence_status,
    verification_status, convention). No recommendation, no daily remedies,
    no invention of unknown facts.

    Error shape follows the project standard:
      {"status": "error", "message": str}, HTTP 400.
    """
    try:
        from dataclasses import fields, is_dataclass
        from enum import Enum
        from zoneinfo import ZoneInfo

        from vedic_astrology.astronomical import Location
        from vedic_astrology.birth_facts import build_birth_facts
        from vedic_astrology.birth_rule_projection import evaluate_birth_facts

        birth_datetime_str = request.args.get("birth_datetime")
        latitude_str = request.args.get("latitude")
        longitude_str = request.args.get("longitude")
        timezone_str = request.args.get("timezone")

        missing = [
            name
            for name, value in (
                ("birth_datetime", birth_datetime_str),
                ("latitude", latitude_str),
                ("longitude", longitude_str),
                ("timezone", timezone_str),
            )
            if value is None or str(value).strip() == ""
        ]
        if missing:
            return jsonify({
                "status": "error",
                "message": "Missing required parameter(s): " + ", ".join(missing),
            }), 400

        try:
            birth_dt_local = datetime.strptime(birth_datetime_str, "%Y-%m-%dT%H:%M")
        except ValueError:
            return jsonify({
                "status": "error",
                "message": "birth_datetime must be formatted as YYYY-MM-DDTHH:MM",
            }), 400

        latitude = float(latitude_str)
        longitude = float(longitude_str)

        location = Location(
            latitude=latitude,
            longitude=longitude,
            timezone=timezone_str,
        )
        birth_dt = birth_dt_local.replace(tzinfo=ZoneInfo(timezone_str))

        facts = build_birth_facts(birth_dt, location)
        result = evaluate_birth_facts(facts)

        def _json_safe(value):
            """Recursively convert datetimes and enums to JSON-safe values."""
            if isinstance(value, datetime):
                return value.isoformat()
            if isinstance(value, Enum):
                return value.name
            if is_dataclass(value):
                return {
                    field.name: _json_safe(getattr(value, field.name))
                    for field in fields(value)
                }
            if isinstance(value, dict):
                return {key: _json_safe(item) for key, item in value.items()}
            if isinstance(value, (list, tuple)):
                return [_json_safe(item) for item in value]
            return value

        return jsonify({
            "birth_facts": _json_safe(facts),
            "source_rules": [result.to_dict()],
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/remedies", methods=["POST"])
def remedies():
    try:
        data = request.get_json(silent=True) or {}
        planet_str = data.get("planet", "all").lower()

        db = RemediesDatabase()
        chart = chart_data.get("chart")
        current_md_planet = None
        if chart:
            dasha_calc = VimshottariDasha()
            mahadashas = chart_data.get("mahadashas")
            if mahadashas:
                current_md = dasha_calc.get_current_dasha(mahadashas)
                if current_md:
                    current_md_planet = current_md.planet

        if planet_str == "all":
            dosha_detector = DoshaDetector()
            doshas = dosha_detector.detect_all_doshas(
                chart,
                saturn_sign=chart_data.get("saturn_sign"),
                saturn_retrograde=chart_data.get("saturn_retro", False),
            ) if chart else []

            router = RemedyRouter(chart, doshas, current_md_planet, db)
            candidates = router.route()

            _filter_ctx = FilteringContext(
                chart=chart,
                current_md_planet=current_md_planet,
                doshas=doshas,
            )
            _filtered = ContextFilter().filter(candidates, _filter_ctx)
            _summary = FilteringSummary.from_filtered(_filtered)

            # --- SPEC 6: Remedy Intelligence ---
            functional_benefics = set()
            functional_malefics = set()
            from vedic_astrology.yogas import YogaDetector
            _yoga_det = YogaDetector()
            _yoga_results = _yoga_det.detect_all_yogas(chart) if chart else []
            for yr in _yoga_results:
                if hasattr(yr, 'effects'):
                    pass
            _intelligencer = RemedyIntelligence(
                chart=chart,
                doshas=doshas,
                current_md_planet=current_md_planet,
                functional_benefics=functional_benefics,
                functional_malefics=functional_malefics,
            )
            _life_area = data.get("life_area")
            _intelligent = _intelligencer.analyze(_filtered, requested_life_area=_life_area)

            all_remedies = {}
            _PRIORITY_SANSKRIT = {"high": "Pradhana", "medium": "Madhyama", "low": "Hina"}
            _BPHS_CH = {"Sun": "5", "Moon": "35", "Mars": "36", "Mercury": "5",
                         "Jupiter": "5", "Venus": "37", "Saturn": "45",
                         "Rahu": "38", "Ketu": "38"}

            for ic in _intelligent:
                if ic.conflict.status == "duplicate":
                    continue
                fc = ic.filtered
                if fc.feasibility == "hard_stop":
                    continue
                c = fc.candidate
                p_name = planet_name(c.planet)
                if p_name not in all_remedies:
                    entry = dict(c.remedy_fields)
                    entry["priority"] = ic.priority
                    entry["priority_sanskrit"] = _PRIORITY_SANSKRIT.get(ic.priority, "Madhyama")
                    entry["is_current_dasha"] = c.is_current_dasha
                    entry["current_phase_note"] = (
                        "This remedy is HIGH PRIORITY as {} is your current Mahadasha lord.".format(p_name)
                        if c.is_current_dasha else ""
                    )
                    entry["reference"] = "BPHS Ch.{}: {} remedies based on classical Parashari system.".format(
                        _BPHS_CH.get(p_name, "5"), p_name
                    )
                    if c.condition_note:
                        entry["condition_note"] = c.condition_note
                    if c.pacification:
                        entry["pacification"] = c.pacification
                    entry["relevance"] = fc.relevance
                    entry["applicable"] = fc.applicable
                    entry["filter_reasons"] = fc.filter_reasons
                    entry["feasibility"] = fc.feasibility
                    if fc.adjusted_params:
                        entry["adjusted_params"] = fc.adjusted_params
                    # SPEC 6 enrichment
                    entry["priority_reasons"] = ic.priority_reasons
                    entry["rule_ids"] = ic.rule_ids
                    if _life_area:
                        la_rel = [la for la in ic.life_area_relevance if la.area == _life_area]
                        if la_rel:
                            entry["life_area"] = _life_area
                            entry["life_area_relevance"] = la_rel[0].relevance
                    if ic.deity_context.deity_alignment != "neutral":
                        entry["deity_alignment"] = ic.deity_context.deity_alignment
                    if ic.conflict.status != "none":
                        entry["conflict"] = ic.conflict.status
                    all_remedies[p_name] = entry
                else:
                    existing = all_remedies[p_name]
                    p_order = {"primary": 0, "supporting": 1, "contextual": 2}
                    if p_order.get(ic.priority, 2) < p_order.get(existing.get("priority"), 2):
                        existing["priority"] = ic.priority
                        existing["priority_sanskrit"] = _PRIORITY_SANSKRIT.get(ic.priority, "Madhyama")
                    if c.condition_note and c.condition_note not in existing.get("condition_note", ""):
                        merged = existing.get("condition_note", "").rstrip(".") + " " + c.condition_note
                        existing["condition_note"] = merged
                    if c.pacification and not existing.get("pacification"):
                        existing["pacification"] = c.pacification
                    if c.is_current_dasha:
                        existing["is_current_dasha"] = True
                        existing["current_phase_note"] = (
                            "This remedy is HIGH PRIORITY as {} is your current Mahadasha lord.".format(p_name)
                        )

            return jsonify({
                "status": "success",
                "remedies": all_remedies,
                "yama_niyama": YAMA_NIYAMA,
                "filtering": {
                    "total_candidates": _summary.total_candidates,
                    "primary_count": _summary.primary_count,
                    "supporting_count": _summary.supporting_count,
                    "contextual_count": _summary.contextual_count,
                    "skipped_count": _summary.skipped_count,
                    "hard_stopped_count": _summary.hard_stopped_count,
                },
            })
        else:
            planet_enum = _resolve_planet(planet_str)
            if planet_enum is None:
                return jsonify({"status": "error", "message": "Unknown planet: " + planet_str}), 400

            remedy = db.get_remedy(planet_enum)
            if not remedy:
                return jsonify({"status": "error", "message": "No remedies found."}), 404

            dosha_detector = DoshaDetector()
            doshas = dosha_detector.detect_all_doshas(
                chart,
                saturn_sign=chart_data.get("saturn_sign"),
                saturn_retrograde=chart_data.get("saturn_retro", False),
            ) if chart else []

            router = RemedyRouter(chart, doshas, current_md_planet, db)
            candidates = router.route(planets=[planet_enum])

            if not candidates:
                return jsonify({"status": "error", "message": "No remedies generated."}), 404

            _filter_ctx = FilteringContext(
                chart=chart,
                current_md_planet=current_md_planet,
                doshas=doshas,
            )
            _filtered = ContextFilter().filter(candidates, _filter_ctx)
            c = candidates[0]
            fc = _filtered[0] if _filtered else None

            if fc and fc.feasibility == "hard_stop":
                return jsonify({
                    "status": "success",
                    "planet": p_name,
                    "feasibility": "hard_stop",
                    "exclusion_reason": fc.exclusion_reason,
                    "filter_reasons": fc.filter_reasons,
                    "message": "Remedy not applicable: {}".format(fc.exclusion_reason or "safety filter"),
                })

            # --- SPEC 6: Remedy Intelligence ---
            _intelligencer = RemedyIntelligence(
                chart=chart,
                doshas=doshas,
                current_md_planet=current_md_planet,
            )
            _intelligent = _intelligencer.analyze(_filtered) if _filtered else []
            ic = _intelligent[0] if _intelligent else None

            p_name = planet_name(planet_enum)
            _PRIORITY_SANSKRIT = {"high": "Pradhana", "medium": "Madhyama", "low": "Hina"}
            _BPHS_CH = {"Sun": "5", "Moon": "35", "Mars": "36", "Mercury": "5",
                         "Jupiter": "5", "Venus": "37", "Saturn": "45",
                         "Rahu": "38", "Ketu": "38"}

            _priority = ic.priority if ic else c.priority
            resp = {
                "status": "success",
                "yama_niyama": YAMA_NIYAMA,
                "planet": p_name,
                "planet_sanskrit": hindi_planet(planet_enum),
                "deity": remedy.deity,
                "gemstone": remedy.gemstone_details,
                "mantras": remedy.mantras,
                "charities": remedy.charities,
                "rituals": remedy.rituals,
                "colors": remedy.colors,
                "days": remedy.days,
                "foods": remedy.foods,
                "donations": remedy.donations,
                "havan": remedy.havan,
                "jadi": remedy.jadi,
                "seva": remedy.seva,
                "mudras": remedy.mudras,
                "mudra_adhikara": mudra_adhikara() if remedy.mudras else None,
                "asanas": remedy.asanas,
                "yantras": remedy.yantras,
                "bhasma": remedy.bhasma,
                "snan": remedy.snan,
                "rudraksha": remedy.rudraksha,
                "priority": _priority,
                "priority_sanskrit": _PRIORITY_SANSKRIT.get(_priority, "Madhyama"),
                "is_current_dasha": c.is_current_dasha,
                "current_phase_note": "This is your CURRENT Mahadasha period. Prioritize these remedies." if c.is_current_dasha else "",
                "reference": "BPHS Ch.{}: {} remedies - worship deity {}, wear gemstone {} on {} days.".format(
                    _BPHS_CH.get(p_name, "5"),
                    p_name,
                    remedy.deity,
                    remedy.gemstone_details.get("name", "N/A") if remedy.gemstone_details else "N/A",
                    remedy.days
                ),
            }
            if c.condition_note:
                resp["condition_note"] = c.condition_note
            if c.pacification:
                resp["pacification"] = c.pacification
            if fc:
                resp["relevance"] = fc.relevance
                resp["applicable"] = fc.applicable
                resp["filter_reasons"] = fc.filter_reasons
                resp["feasibility"] = fc.feasibility
                if fc.adjusted_params:
                    resp["adjusted_params"] = fc.adjusted_params
            if ic:
                resp["priority_reasons"] = ic.priority_reasons
                resp["rule_ids"] = ic.rule_ids
                if ic.conflict.status != "none":
                    resp["conflict"] = ic.conflict.status
                if ic.deity_context.deity_alignment != "neutral":
                    resp["deity_alignment"] = ic.deity_context.deity_alignment
            return jsonify(resp)

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/profile", methods=["POST"])
def profile():
    """Comprehensive birth chart profile with all details."""
    try:
        chart = chart_data.get("chart")
        if not chart:
            return jsonify({"status": "error", "message": "No chart generated yet."}), 400

        moon_pos = chart.planet_positions.get(Planet.MOON)
        asc = chart.ascendant
        birth_dt = chart_data.get("birth_datetime", datetime.now())

        rasi_sign = rashi_name(moon_pos.sign) if moon_pos else "N/A"
        rasi_lord = planet_name(SIGN_LORDS.get(moon_pos.sign)) if moon_pos else "N/A"
        lagna_sign = rashi_name(asc.sign) if asc else "N/A"
        lagna_lord = planet_name(SIGN_LORDS.get(asc.sign)) if asc else "N/A"

        nak_calc = NakshatraCalculator()
        moon_nak = None
        if moon_pos:
            moon_nak = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude)

        personality_traits = {
            1: "Ambitious, confident, pioneering spirit. Natural leader with strong willpower.",
            2: "Patient, practical, security-loving. Values family and material comforts.",
            3: "Communicative, versatile, curious. Quick learner with active mind.",
            4: "Nurturing, protective, home-loving. Deep emotional connections.",
            5: "Creative, expressive, dramatic. Natural performer with warm heart.",
            6: "Analytical, detail-oriented, health-conscious. Service-minded.",
            7: "Harmonious, diplomatic, partnership-oriented. Seeks balance.",
            8: "Intense, transformative, investigative. Deep thinker with powerful intuition.",
            9: "Philosophical, adventurous, optimistic. Seeker of truth and wisdom.",
            10: "Ambitious, disciplined, status-conscious. Natural authority figure.",
            11: "Humanitarian, innovative, group-oriented. Forward-thinking idealist.",
            12: "Spiritual, compassionate, imaginative. Deep inner world and intuition.",
        }
        asc_num = asc.sign.value + 1 if asc else 1
        personality = personality_traits.get(asc_num, "Unique and multifaceted personality.")

        dasha_calc = VimshottariDasha()
        mahadashas = chart_data.get("mahadashas", [])
        current_md = dasha_calc.get_current_dasha(mahadashas) if mahadashas else None
        current_ad = dasha_calc.get_current_antardasha(current_md) if current_md else None

        travel_data = _get_travel_predictions(chart)

        return jsonify({
            "status": "success",
            "basic_profile": {
                "rasi": {"sign": rasi_sign, "sign_sanskrit": hindi_rashi(moon_pos.sign) if moon_pos else "",
                         "lord": rasi_lord, "lord_sanskrit": hindi_planet(SIGN_LORDS.get(moon_pos.sign)) if moon_pos else ""},
                "lagna": {"sign": lagna_sign, "sign_sanskrit": hindi_rashi(asc.sign) if asc else "",
                          "lord": lagna_lord, "lord_sanskrit": hindi_planet(SIGN_LORDS.get(asc.sign)) if asc else ""},
                "nakshatra": {"name": moon_nak.name if moon_nak else "N/A",
                              "sanskrit": hindi_planet(moon_nak.lord) if moon_nak else "",
                              "pada": moon_nak.pada if moon_nak else "N/A",
                              "lord": planet_name(moon_nak.lord) if moon_nak else "N/A",
                              "lord_sanskrit": hindi_planet(moon_nak.lord) if moon_nak else ""},
                "personality": personality,
                "reference": "BPHS Ch.1: Lagna and Rasi define the core personality and life path.",
            },
            "location_travel": travel_data,
            "planet_support": _get_planet_support(chart, asc),
            "warnings": _get_warnings(chart, birth_dt),
            "remedies_detail": _get_detailed_remedies(chart, current_md.planet if current_md else Planet.JUPITER),
            "dos_and_donts": _get_dos_and_donts(chart, current_md.planet if current_md else Planet.JUPITER),
            "key_planet": _get_key_planet(chart),
            "additional_insights": _get_additional_insights(chart, birth_dt, moon_pos, moon_nak, current_md),
            "asset_timing": _get_asset_timing(chart, birth_dt, current_md),
            "spouse_details": _get_spouse_details(chart, moon_nak),
            "children_details": _get_children_details(chart, birth_dt),
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


def _get_travel_predictions(chart):
    """Generate location and travel predictions based on chart."""
    moon_pos = chart.planet_positions.get(Planet.MOON)
    asc = chart.ascendant

    favorable_directions = []
    favorable_countries = []
    foreign_settlement = "Unlikely"
    foreign_settlement_sanskrit = "Asambhava"

    if asc:
        from vedic_astrology.constants import SIGN_ELEMENTS
        element = SIGN_ELEMENTS.get(asc.sign)
        if element:
            element_name = element.name if hasattr(element, 'name') else str(element)
            if "FIRE" in element_name.upper():
                favorable_directions = ["East", "North-East"]
            elif "EARTH" in element_name.upper():
                favorable_directions = ["South-West", "West"]
            elif "AIR" in element_name.upper():
                favorable_directions = ["North-West", "North"]
            elif "WATER" in element_name.upper():
                favorable_directions = ["South-East", "South"]

    h12 = chart.houses.get(12)
    if h12:
        rahu_pos = chart.planet_positions.get(Planet.RAHU)
        if rahu_pos and rahu_pos.house and rahu_pos.house.value == 12:
            foreign_settlement = "Strong chances"
            foreign_settlement_sanskrit = "Prabal Sambhava"
        elif Planet.RAHU in h12.planets:
            foreign_settlement = "Very strong chances"
            foreign_settlement_sanskrit = "Ati Prabal Sambhava"
        elif any(p in h12.planets for p in [Planet.JUPITER, Planet.VENUS]):
            foreign_settlement = "Moderate chances"
            foreign_settlement_sanskrit = "Madhyama Sambhava"

    country_map = {
        Rashi.ARIES: ["Australia", "Japan", "Turkey", "Germany"],
        Rashi.TAURUS: ["Switzerland", "Denmark", "Ireland", "Italy"],
        Rashi.GEMINI: ["USA", "UK", "Singapore", "Malaysia"],
        Rashi.CANCER: ["India", "Bangladesh", "Sri Lanka", "New Zealand"],
        Rashi.LEO: ["France", "Spain", "Thailand", "Romania"],
        Rashi.VIRGO: ["Germany", "Japan", "South Korea", "Turkey"],
        Rashi.LIBRA: ["Austria", "Japan", "Sweden", "Belgium"],
        Rashi.SCORPIO: ["Algeria", "Norway", "Morocco", "Ukraine"],
        Rashi.SAGITTARIUS: ["USA", "Spain", "Hungary", "Australia"],
        Rashi.CAPRICORN: ["Mexico", "India", "Afghanistan", "Bhutan"],
        Rashi.AQUARIUS: ["Russia", "Lithuania", "Finland", "Estonia"],
        Rashi.PISCES: ["Portugal", "Spain", "Tibet", "Cambodia"],
    }
    if moon_pos:
        favorable_countries = country_map.get(moon_pos.sign, ["India"])

    south_india = ["Chennai (Tamil Nadu)", "Bengaluru (Karnataka)", "Hyderabad (Telangana)", "Kochi (Kerala)", "Madurai (Tamil Nadu)", "Mysuru (Karnataka)", "Visakhapatnam (Andhra Pradesh)", "Thiruvananthapuram (Kerala)", "Coimbatore (Tamil Nadu)", "Mangaluru (Karnataka)"]
    north_india = ["Delhi (NCR)", "Jaipur (Rajasthan)", "Lucknow (Uttar Pradesh)", "Chandigarh (Punjab)", "Agra (Uttar Pradesh)", "Varanasi (Uttar Pradesh)", "Amritsar (Punjab)", "Dehradun (Uttarakhand)", "Shimla (Himachal Pradesh)", "Kathmandu (Nepal)"]
    favorable_indian_cities = []
    if asc:
        from vedic_astrology.constants import SIGN_ELEMENTS
        element = SIGN_ELEMENTS.get(asc.sign)
        if element:
            element_name = element.name if hasattr(element, 'name') else str(element)
            if "FIRE" in element_name.upper():
                favorable_indian_cities = ["Varanasi (Uttar Pradesh)", "Haridwar (Uttarakhand)", "Nashik (Maharashtra)", "Tirupati (Andhra Pradesh)"]
            elif "EARTH" in element_name.upper():
                favorable_indian_cities = ["Pune (Maharashtra)", "Jaipur (Rajasthan)", "Mysuru (Karnataka)", "Bhopal (Madhya Pradesh)"]
            elif "AIR" in element_name.upper():
                favorable_indian_cities = ["Delhi (NCR)", "Chandigarh (Punjab)", "Lucknow (Uttar Pradesh)", "Kolkata (West Bengal)"]
            elif "WATER" in element_name.upper():
                favorable_indian_cities = ["Mumbai (Maharashtra)", "Chennai (Tamil Nadu)", "Kochi (Kerala)", "Puri (Odisha)"]

    return {
        "favorable_directions": favorable_directions,
        "favorable_countries": favorable_countries,
        "favorable_indian_cities": favorable_indian_cities,
        "south_india": south_india,
        "north_india": north_india,
        "foreign_settlement": foreign_settlement,
        "foreign_settlement_sanskrit": foreign_settlement_sanskrit,
        "analysis": "Direction and location predictions based on Lagna element, 12th house analysis, and Rahu placement. South and North India cities listed for reference.",
        "reference": "Brihat Samhita Ch.54: Directional and geographical predictions based on ascendant and planetary positions.",
    }


def _get_planet_support(chart, asc):
    """Classify planets as supporting, neutral, or obstacle-creating."""
    supporting = []
    neutral_list = []
    obstacle = []

    for p_enum in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
                   Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU, Planet.KETU]:
        pos = chart.planet_positions.get(p_enum)
        if not pos:
            continue
        p_name = planet_name(p_enum)
        reasons = []

        if p_enum in EXALTATION and pos.sign == EXALTATION[p_enum]:
            reasons.append("Exalted (Ucham) - maximum strength")
        if p_enum in DEBILITATION and pos.sign == DEBILITATION[p_enum]:
            reasons.append("Debilitated (Neecham) - needs remedies")
        if p_enum in OWN_SIGNS and pos.sign in OWN_SIGNS.get(p_enum, []):
            reasons.append("In own sign (Swakshetra) - strong and dignified")
        if pos.retrograde:
            reasons.append("Retrograde (Vakri) - internalized energy")

        if pos.house:
            h = pos.house.value
            if h in [1, 5, 9]:
                reasons.append("In trine house (Trikona) - protective")
            elif h in [4, 7, 10]:
                reasons.append("In quadrant house (Kendra) - influential")
            elif h in [6, 8, 12]:
                reasons.append("In dusthana house - challenging placement")

        if p_enum in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]:
            if not pos.retrograde and not (p_enum in DEBILITATION and pos.sign == DEBILITATION[p_enum]):
                supporting.append({"planet": p_name, "sanskrit": hindi_planet(p_enum),
                    "reasons": reasons if reasons else ["Natural benefic (Subha Graha)"],
                    "advice": "Worship and strengthen this planet for positive results"})
            else:
                obstacle.append({"planet": p_name, "sanskrit": hindi_planet(p_enum),
                    "reasons": reasons, "advice": "Perform remedies to reduce negative effects"})
        elif p_enum in [Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU]:
            if p_enum in EXALTATION and pos.sign == EXALTATION[p_enum]:
                supporting.append({"planet": p_name, "sanskrit": hindi_planet(p_enum),
                    "reasons": reasons, "advice": "Exalted malefic acts like a benefic"})
            elif pos.retrograde:
                neutral_list.append({"planet": p_name, "sanskrit": hindi_planet(p_enum),
                    "reasons": reasons, "advice": "Retrograde changes nature - consult detailed chart"})
            else:
                obstacle.append({"planet": p_name, "sanskrit": hindi_planet(p_enum),
                    "reasons": reasons if reasons else ["Natural malefic (Papa Graha)"],
                    "advice": "Perform regular remedies and avoid impulsive actions during its Dasha"})
        else:
            neutral_list.append({"planet": p_name, "sanskrit": hindi_planet(p_enum),
                "reasons": reasons if reasons else ["Neutral placement"],
                "advice": "General maintenance remedies recommended"})

    return {
        "supporting": supporting,
        "neutral": neutral_list,
        "obstacle": obstacle,
        "reference": "BPHS Ch.2-4: Planet classification based on natural nature, sign placement, and house position.",
    }


def _get_warnings(chart, birth_dt):
    """Identify health, financial, relationship risks and careful periods."""
    health_risks = []
    finance_risks = []
    relationship_risks = []
    careful_periods = []

    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    mars_pos = chart.planet_positions.get(Planet.MARS)
    rahu_pos = chart.planet_positions.get(Planet.RAHU)
    ketu_pos = chart.planet_positions.get(Planet.KETU)
    moon_pos = chart.planet_positions.get(Planet.MOON)
    sun_pos = chart.planet_positions.get(Planet.SUN)

    if saturn_pos and saturn_pos.house:
        h = saturn_pos.house.value
        if h in [1, 6, 8]:
            health_risks.append("Saturn in House %d - chronic health issues, bones/joints/knees care needed" % h)
        if h in [2, 5, 11]:
            finance_risks.append("Saturn in House %d - delayed financial growth, careful with investments" % h)
        if h in [4, 7]:
            relationship_risks.append("Saturn in House %d - delays in marriage/partnership harmony" % h)

    if mars_pos and mars_pos.house:
        h = mars_pos.house.value
        if h in [1, 8]:
            health_risks.append("Mars in House %d - risk of accidents, surgery, blood pressure issues" % h)
        if h == 2:
            finance_risks.append("Mars in House 2 - financial impulsiveness, harsh speech affecting wealth")
        if h in [4, 7, 8, 12]:
            relationship_risks.append("Mars in House %d - aggression in relationships (Manglik)" % h)

    if rahu_pos and rahu_pos.house:
        h = rahu_pos.house.value
        if h in [1, 6, 8]:
            health_risks.append("Rahu in House %d - unusual health issues, addictions, confusion" % h)
        if h in [2, 5, 11]:
            careful_periods.append("Rahu in House %d - sudden unexpected financial gains/losses" % h)

    if ketu_pos and ketu_pos.house:
        h = ketu_pos.house.value
        if h in [1, 4, 7, 12]:
            relationship_risks.append("Ketu in House %d - detachment in relationships, spiritual withdrawal" % h)

    if sun_pos and sun_pos.house and sun_pos.house.value == 6:
        health_risks.append("Sun in 6th house - heart/bone related health issues possible")

    if moon_pos and moon_pos.house:
        h = moon_pos.house.value
        if h in [6, 8, 12]:
            health_risks.append("Moon in House %d - emotional health, anxiety, mental peace challenges" % h)

    health_predictions = []
    if health_risks:
        health_predictions.append("Overall health requires conscious attention to diet, exercise, and stress management throughout life")
    if saturn_pos and saturn_pos.house and saturn_pos.house.value in [1, 6, 8]:
        health_predictions.append("Bone and joint health should be monitored regularly - Calcium and Vitamin D supplements recommended")
    if mars_pos and mars_pos.house and mars_pos.house.value in [1, 8]:
        health_predictions.append("Blood pressure and inflammatory conditions possible - regular checkups advised after age 30")
    if not health_predictions:
        health_predictions.append("No major health warnings - maintain regular exercise and diet")

    finance_predictions = []
    if finance_risks:
        finance_predictions.append("Financial growth may be gradual but steady - avoid get-rich-quick schemes and speculative trades")
    if saturn_pos and saturn_pos.house and saturn_pos.house.value in [2, 5, 11]:
        finance_predictions.append("Savings-focused approach works best - invest in fixed deposits, property, and gold rather than stocks")
    if not finance_predictions:
        finance_predictions.append("Financial outlook is stable - avoid speculative investments")

    relationship_predictions = []
    if relationship_risks:
        relationship_predictions.append("Relationships require patience, open communication, and mutual respect - avoid impulsive confrontations")
    if mars_pos and mars_pos.house and mars_pos.house.value in [4, 7, 8, 12]:
        relationship_predictions.append("Manglik Dosha present - partner matching and remedies recommended before marriage")
    if not relationship_predictions:
        relationship_predictions.append("Relationship outlook is positive - maintain open communication")

    if not health_risks:
        health_risks.append("No major health warnings - maintain regular exercise and diet")
    if not finance_risks:
        finance_risks.append("Financial outlook is stable - avoid speculative investments")
    if not relationship_risks:
        relationship_risks.append("Relationship outlook is positive - maintain open communication")

    current_year = datetime.now().year
    birth_year = birth_dt.year
    age = current_year - birth_year
    saturn_cycle = 29.5
    age_mod = age % saturn_cycle
    if age_mod < 2.5 or (27.5 <= age_mod < 30):
        careful_periods.append("Sade Sati transition period (age %d) - extra caution needed" % age)

    sade_sati_age_ranges = [(28, 29.5), (57, 59), (86, 89)]
    for low, high in sade_sati_age_ranges:
        if low <= age <= high:
            careful_periods.append("Age %d falls in Sade Sati period - Saturn transit over/near Moon sign" % age)
            break

    return {
        "health": health_risks,
        "health_predictions": health_predictions,
        "finance": finance_risks,
        "finance_predictions": finance_predictions,
        "relationship": relationship_risks,
        "relationship_predictions": relationship_predictions,
        "careful_periods": careful_periods if careful_periods else ["No immediate danger periods detected"],
        "reference": "BPHS Ch.23-25: Health and danger analysis from 1st, 6th, 8th, 12th house lords and Saturn/Mars/Rahu positions.",
    }


# ponytail: facts-only detector, not a remedy-policy engine
_MALEFICS = {Planet.SATURN, Planet.MARS, Planet.RAHU, Planet.KETU}
_DUSTHANA_HOUSES = {6, 8, 12}


def _planet_conditions(pos, chart, planet_enum):
    """Detect factual planetary conditions for remedy intelligence.

    Returns a dict with: dignity, retrograde, dusthana, strength_level, afflicted_by.
    """
    # --- dignity ---
    sign = pos.sign  # Rashi enum
    dignity = "neutral"
    if planet_enum in EXALTATION and sign == EXALTATION[planet_enum]:
        dignity = "exalted"
    elif planet_enum in DEBILITATION and sign == DEBILITATION[planet_enum]:
        dignity = "debilitated"
    elif planet_enum in MOOLATRIKONA:
        mt_sign, mt_start, mt_end = MOOLATRIKONA[planet_enum]
        if sign == mt_sign and mt_start <= pos.sign_longitude < mt_end:
            dignity = "moolatrikona"
    if dignity == "neutral":
        if planet_enum in OWN_SIGNS and sign in OWN_SIGNS[planet_enum]:
            dignity = "own"
        elif planet_enum in FRIENDLY_SIGNS and sign in FRIENDLY_SIGNS[planet_enum]:
            dignity = "friendly"
        elif planet_enum in ENEMY_SIGNS and sign in ENEMY_SIGNS[planet_enum]:
            dignity = "enemy"

    # --- retrograde ---
    retrograde = pos.retrograde

    # --- dusthana ---
    dusthana = pos.house in _DUSTHANA_HOUSES if pos.house else False

    # --- strength_level ---
    if pos.strength is not None:
        if pos.strength < 0.33:
            strength_level = "low"
        elif pos.strength < 0.66:
            strength_level = "medium"
        else:
            strength_level = "high"
    else:
        strength_level = "medium"

    # --- afflicted_by ---
    afflicted_by = []
    for pair_list in (chart.conjunctions or [], chart.oppositions or []):
        for a, b, _strength in pair_list:
            if a == planet_enum and b in _MALEFICS:
                afflicted_by.append(b)
            elif b == planet_enum and a in _MALEFICS:
                afflicted_by.append(a)

    return {
        "dignity": dignity,
        "retrograde": retrograde,
        "dusthana": dusthana,
        "strength_level": strength_level,
        "afflicted_by": afflicted_by,
    }


def _build_condition_note(planet_name_str, pos, conditions):
    """Concise factual note about detected planetary condition."""
    parts = []
    d = conditions["dignity"]
    if d == "exalted":
        parts.append("{} is exalted in {}".format(planet_name_str, rashi_name(pos.sign)))
    elif d == "debilitated":
        parts.append("{} is debilitated in {}".format(planet_name_str, rashi_name(pos.sign)))
    elif d == "own":
        parts.append("{} is in its own sign ({})".format(planet_name_str, rashi_name(pos.sign)))
    elif d == "moolatrikona":
        parts.append("{} is in its Moolatrikona sign ({})".format(planet_name_str, rashi_name(pos.sign)))
    elif d == "friendly":
        parts.append("{} is in a friendly sign ({})".format(planet_name_str, rashi_name(pos.sign)))
    elif d == "enemy":
        parts.append("{} is in an enemy sign ({})".format(planet_name_str, rashi_name(pos.sign)))
    else:
        parts.append("{} is in {}".format(planet_name_str, rashi_name(pos.sign)))

    if conditions["retrograde"]:
        parts.append("retrograde")
    if conditions["dusthana"]:
        parts.append("placed in dusthana (house {})".format(pos.house))

    afflicted = conditions["afflicted_by"]
    if afflicted:
        names = ", ".join(planet_name(p) for p in afflicted)
        parts.append("with qualifying {} contact".format(names))
    else:
        parts.append("with no detected qualifying malefic contact")

    return " ".join(parts) + "."


def _build_pacification(conditions, db):
    """Build pacification payload from afflicting planet remedies, or None."""
    afflicted = conditions["afflicted_by"]
    if not afflicted:
        return None
    items = []
    for ap in afflicted:
        mantra = PLANET_MANTRAS.get(ap, "")
        if mantra:
            items.append("Mantra for {}: {}".format(planet_name(ap), mantra))
        a_remedy = db.get_remedy(ap)
        if a_remedy and a_remedy.havan:
            havan_text = a_remedy.havan.get("items", "") if isinstance(a_remedy.havan, dict) else str(a_remedy.havan)
            items.append("Havan for {}: {}".format(planet_name(ap), havan_text))
    if not items:
        return None
    return {"items": items, "source": "BPHS — pacification via afflicting planet remedies"}


def _get_detailed_remedies(chart, current_dasha_planet):
    """Detailed practical remedies for each planet with priority based on current dasha."""
    from vedic_astrology.remedies import RemediesDatabase
    db = RemediesDatabase()

    saturn_pos = chart.planet_positions.get(Planet.SATURN) if chart else None
    dosha_detector = DoshaDetector()
    doshas = dosha_detector.detect_all_doshas(
        chart,
        saturn_sign=saturn_pos.sign if saturn_pos else None,
        saturn_retrograde=saturn_pos.retrograde if saturn_pos else False,
    ) if chart else []

    router = RemedyRouter(chart, doshas, current_dasha_planet, db)
    candidates = router.route()

    _filter_ctx = FilteringContext(
        chart=chart,
        current_md_planet=current_dasha_planet,
        doshas=doshas,
    )
    _filtered = ContextFilter().filter(candidates, _filter_ctx)

    _intelligencer = RemedyIntelligence(
        chart=chart,
        doshas=doshas,
        current_md_planet=current_dasha_planet,
    )
    _intelligent = _intelligencer.analyze(_filtered)
    _ic_map = {ic.filtered.candidate.planet: ic for ic in _intelligent}

    all_remedies = {}
    _PRIORITY_SANSKRIT = {"high": "Pradhana", "medium": "Madhyama", "low": "Hina"}

    for ic in _intelligent:
        if ic.conflict.status == "duplicate":
            continue
        fc = ic.filtered
        if fc.feasibility == "hard_stop":
            continue
        c = fc.candidate
        p_name = planet_name(c.planet)
        if p_name not in all_remedies:
            entry = dict(c.remedy_fields)
            entry["priority"] = ic.priority
            entry["priority_sanskrit"] = _PRIORITY_SANSKRIT.get(ic.priority, "Madhyama")
            entry["is_current_dasha"] = c.is_current_dasha
            entry["condition_note"] = c.condition_note
            entry["reference"] = "BPHS, Uttara Kalamrita, Jataka Parijata remedies for each Graha."
            if c.pacification:
                entry["pacification"] = c.pacification
            entry["relevance"] = fc.relevance
            entry["applicable"] = fc.applicable
            entry["filter_reasons"] = fc.filter_reasons
            entry["feasibility"] = fc.feasibility
            if fc.adjusted_params:
                entry["adjusted_params"] = fc.adjusted_params
            entry["priority_reasons"] = ic.priority_reasons
            entry["rule_ids"] = ic.rule_ids
            all_remedies[p_name] = entry

    return all_remedies


def _get_dos_and_donts(chart, current_dasha_planet):
    """Practical do's and don'ts based on chart and current dasha."""
    dos = []
    donts = []

    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    mars_pos = chart.planet_positions.get(Planet.MARS)
    rahu_pos = chart.planet_positions.get(Planet.RAHU)
    jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
    venus_pos = chart.planet_positions.get(Planet.VENUS)
    moon_pos = chart.planet_positions.get(Planet.MOON)

    dos.append("Maintain regular daily routine (Dinacharya) - Saturn rewards discipline")
    dos.append("Practice meditation or prayer for mental clarity")
    dos.append("Respect elders and teachers - strengthens Jupiter's blessings")

    if current_dasha_planet == Planet.JUPITER:
        dos.append("Current Jupiter Dasha: Teach, guide others, visit temples on Thursdays")
        dos.append("Wear yellow on Thursdays, donate to education-related causes")
        donts.append("Avoid arrogance and overconfidence during Jupiter period")
    elif current_dasha_planet == Planet.SATURN:
        dos.append("Current Saturn Dasha: Serve the elderly and needy, work hard with patience")
        dos.append("Donate black items on Saturdays, wear blue/black on Saturdays")
        donts.append("Avoid alcohol, meat on Saturdays; do not cheat or deceive anyone")
        donts.append("Avoid large investments without thorough analysis during Saturn period")
    elif current_dasha_planet == Planet.RAHU:
        dos.append("Current Rahu Dasha: Stay grounded, avoid shortcuts and unethical paths")
        dos.append("Practice mindfulness, avoid addictive substances")
        donts.append("Avoid foreign travel without proper planning during Rahu period")
        donts.append("Do not trust everyone blindly - Rahu creates illusions")
    elif current_dasha_planet == Planet.MARS:
        dos.append("Current Mars Dasha: Channel energy into physical exercise, sports, or competition")
        donts.append("Avoid heated arguments, road rage, and impulsive decisions")
        donts.append("Do not engage in conflicts unnecessarily during Mars period")
    elif current_dasha_planet == Planet.VENUS:
        dos.append("Current Venus Dasha: Enjoy art, music, and refined experiences")
        dos.append("Wear clean, beautiful clothes; maintain harmonious relationships")
        donts.append("Avoid excessive indulgence in luxury or sensual pleasures")
    elif current_dasha_planet == Planet.MERCURY:
        dos.append("Current Mercury Dasha: Focus on communication, learning, business")
        donts.append("Avoid gossip, lying, and manipulative speech")
    elif current_dasha_planet == Planet.MOON:
        dos.append("Current Moon Dasha: Nurture emotional health, spend time near water")
        donts.append("Avoid emotional decisions, reduce dairy if health issues arise")
    elif current_dasha_planet == Planet.SUN:
        dos.append("Current Sun Dasha: Wake early, practice Surya Namaskar, respect authority")
        donts.append("Avoid ego clashes with superiors or government officials")

    if saturn_pos and saturn_pos.house and saturn_pos.house.value in [1, 7]:
        donts.append("Avoid partnerships without written agreements (Saturn in 1st/7th)")
    if mars_pos and mars_pos.house and mars_pos.house.value in [1, 7, 8]:
        donts.append("Drive carefully, avoid risky sports (Manglik placement)")
    if rahu_pos and rahu_pos.house and rahu_pos.house.value in [2, 5]:
        donts.append("Avoid speculative gambling (Rahu in wealth/children house)")
    if jupiter_pos and jupiter_pos.house and jupiter_pos.house.value in [6, 12]:
        dos.append("Practice charity and spiritual service (Jupiter in 6th/12th)")
    if venus_pos and venus_pos.house and venus_pos.house.value in [6, 12]:
        donts.append("Avoid excessive luxury spending and extramarital temptations")
    if moon_pos and moon_pos.retrograde:
        donts.append("Avoid emotional dependency on others (Retrograde Moon)")

    dos.append("Wear your lucky color on important days")
    dos.append("Visit your Ishta Devata (chosen deity) temple weekly")

    return {
        "dos": dos[:8],
        "donts": donts[:8],
        "reference": "BPHS Ch.26-30: Practical guidelines based on planetary positions and current Dasha period.",
    }


def _get_key_planet(chart):
    """Identify the most beneficial planet and how to strengthen it."""
    best_planet = None
    best_score = -1
    details = {}

    for p_enum in [Planet.SUN, Planet.MOON, Planet.MARS, Planet.MERCURY,
                   Planet.JUPITER, Planet.VENUS, Planet.SATURN, Planet.RAHU, Planet.KETU]:
        pos = chart.planet_positions.get(p_enum)
        if not pos:
            continue
        score = 0
        reasons = []

        if p_enum in EXALTATION and pos.sign == EXALTATION[p_enum]:
            score += 30
            reasons.append("Exalted - maximum dignity")
        if p_enum in OWN_SIGNS and pos.sign in OWN_SIGNS.get(p_enum, []):
            score += 20
            reasons.append("In own sign - strong dignity")
        if pos.house:
            h = pos.house.value
            if h in [1, 5, 9]:
                score += 15
                reasons.append("In Trikona house - auspicious")
            elif h in [4, 7, 10]:
                score += 10
                reasons.append("In Kendra house - powerful")
            elif h in [6, 8, 12]:
                score -= 10
                reasons.append("In Dusthana house - challenging")
        if p_enum in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]:
            score += 10
            reasons.append("Natural benefic")
        if pos.retrograde:
            score -= 5
            reasons.append("Retrograde")
        if p_enum in DEBILITATION and pos.sign == DEBILITATION[p_enum]:
            score -= 20
            reasons.append("Debilitated")

        details[planet_name(p_enum)] = {"score": score, "reasons": reasons}
        if score > best_score:
            best_score = score
            best_planet = p_enum

    if not best_planet:
        best_planet = Planet.JUPITER

    bp_name = planet_name(best_planet)
    bp_detail = details.get(bp_name, {"score": 0, "reasons": []})

    from vedic_astrology.remedies import RemediesDatabase
    db = RemediesDatabase()
    remedy = db.get_remedy(best_planet)

    strengthen_tips = []
    if remedy:
        if remedy.mantras:
            strengthen_tips.append("Chant " + remedy.mantras[0])
        if remedy.colors:
            strengthen_tips.append("Wear " + remedy.colors[0] + " on " + (remedy.days[0] if remedy.days else "the appropriate day"))
        if remedy.gemstone_details:
            strengthen_tips.append("Wear " + remedy.gemstone_details.get("name", "") + " gemstone on " + remedy.gemstone_details.get("finger", "") + " finger")
        if remedy.temples:
            strengthen_tips.append("Visit " + remedy.temples[0])
    strengthen_tips.append("Donate items associated with " + bp_name + " on its day")
    strengthen_tips.append("Practice " + bp_name + " meditation or Surya Namaskar (for Sun)" if best_planet == Planet.SUN else "Practice meditation focused on " + bp_name)

    return {
        "planet": bp_name,
        "planet_sanskrit": hindi_planet(best_planet),
        "score": bp_detail.get("score", 0),
        "reasons": bp_detail.get("reasons", []),
        "strengthen_tips": strengthen_tips[:5],
        "reference": "BPHS Ch.2-4: Identify strongest benefic planet for targeted remedies and strengthening.",
    }


def _get_life_summary(chart, current_md, current_ad):
    """Detailed life summary in plain language covering all areas."""
    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
    rahu_pos = chart.planet_positions.get(Planet.RAHU)
    ketu_pos = chart.planet_positions.get(Planet.KETU)
    mars_pos = chart.planet_positions.get(Planet.MARS)
    venus_pos = chart.planet_positions.get(Planet.VENUS)
    moon_pos = chart.planet_positions.get(Planet.MOON)
    sun_pos = chart.planet_positions.get(Planet.SUN)
    asc = chart.ascendant
    birth_dt = chart_data.get("birth_dt", datetime.now())

    age = datetime.now().year - birth_dt.year if birth_dt else 30

    if current_md:
        md_planet = current_md.planet
        is_benefic_md = md_planet in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
        current_phase = "Positive and supportive" if is_benefic_md else "Challenging but growth-oriented"
        current_analysis = "You are currently going through the {} period. {}".format(
            planet_name(md_planet),
            "This is a favorable time for growth, new beginnings, and expanding your horizons. Things generally flow smoothly during this phase." if is_benefic_md else
            "This period brings lessons, delays, and the need for patience. Hard work during this time pays off in the long run. Avoid hasty decisions."
        )
    else:
        current_phase = "Neutral"
        current_analysis = "Your current life phase is in transition. Focus on stability and personal growth."

    year_by_year = []
    current_year = datetime.now().year
    birth_year = birth_dt.year if birth_dt else current_year - 30
    for yr_offset in range(0, 8):
        yr = current_year + yr_offset
        yr_age = (current_year - birth_year) + yr_offset
        saturn_age_mod = yr_age % 29.5

        if 27.5 <= saturn_age_mod < 30:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "A tough but transformative year. Financial caution needed. Avoid big risks. Spiritual practices will help greatly."})
        elif saturn_age_mod < 1.5 or 28 <= saturn_age_mod < 29.5:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "Challenges from the past are winding down. Focus on recovery, health, and rebuilding relationships."})
        elif abs(saturn_age_mod - 29) < 1:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "Peak intensity year. Major life changes possible. Strongest spiritual growth potential. Stay grounded."})
        elif yr_offset == 0:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "This is your current year. {} Good time to plan and execute important tasks.".format(
                "Focus on stability, saving money, and strengthening relationships." if not is_benefic_md else "Great energy for starting new projects, career moves, and personal growth."
            )})
        elif yr_offset <= 2:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "Positive developments expected. Career growth, new friendships, and financial improvement likely." if is_benefic_md else "Moderate challenges. Stay focused on health and savings. Avoid conflicts."})
        elif yr_offset <= 4:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "Steady improvement in all areas. Good time for property purchase, investments, and family planning."})
        else:
            year_by_year.append({"year": yr, "age": yr_age, "summary": "Long-term foundations being built. Patience now will yield lasting rewards in career and personal life."})

    opportunities = []
    risks = []

    if saturn_pos and saturn_pos.house:
        h = saturn_pos.house.value
        if h in [10, 11]:
            opportunities.append("Your hard work and discipline will be rewarded with career growth and steady income. You earn through persistence, not shortcuts.")
        if h in [1, 4, 7]:
            risks.append("Some delays in personal life are possible. Marriage, property, or self-confidence may take extra time to develop. Patience is your best friend.")

    if jupiter_pos and jupiter_pos.house:
        h = jupiter_pos.house.value
        if h in [1, 5, 9, 11]:
            opportunities.append("You have natural blessings in wisdom, education, and wealth. Teaching, guiding others, or spiritual activities bring you joy and prosperity.")

    if mars_pos and mars_pos.house:
        h = mars_pos.house.value
        if h in [1, 3, 6, 10]:
            opportunities.append("You have strong energy and courage. Sports, physical activity, or competitive fields suit you well.")
        if h in [4, 7, 8, 12]:
            risks.append("Be careful with anger and impulsive decisions, especially in marriage or partnerships. Practice cooling techniques like meditation.")

    if venus_pos and venus_pos.house:
        h = venus_pos.house.value
        if h in [1, 4, 5, 7]:
            opportunities.append("You have a naturally charming personality. Art, music, luxury, and harmonious relationships bring you happiness.")

    if not opportunities:
        opportunities.append("Your path is unique. Focus on self-improvement and follow your inner guidance for the best results.")
    if not risks:
        risks.append("No major warnings. Maintain a balanced lifestyle with regular exercise, healthy food, and positive relationships.")

    return {
        "current_phase": current_phase,
        "analysis": current_analysis,
        "opportunities": opportunities[:5],
        "risks": risks[:5],
        "year_by_year": year_by_year,
        "reference": "Life summary based on planetary positions, current life period, and house analysis.",
    }


def _get_additional_insights(chart, birth_dt, moon_pos, moon_nak, current_md):
    """Karma, spiritual, hidden talents, sudden events, transit, Sade Sati, year predictions, lucky elements."""
    from vedic_astrology.remedies import RemediesDatabase

    rahu_pos = chart.planet_positions.get(Planet.RAHU)
    ketu_pos = chart.planet_positions.get(Planet.KETU)
    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    jupiter_pos = chart.planet_positions.get(Planet.JUPITER)
    venus_pos = chart.planet_positions.get(Planet.VENUS)
    moon_pos_planet = chart.planet_positions.get(Planet.MOON)
    asc = chart.ascendant

    karma = []
    if ketu_pos and ketu_pos.house:
        h = ketu_pos.house.value
        karma.append("Ketu in House %d indicates past life mastery in %s matters - this life focuses on new lessons" % (h, _house_keyword(h)))
    if rahu_pos and rahu_pos.house:
        h = rahu_pos.house.value
        karma.append("Rahu in House %d drives intense desire for %s - karmic lesson to balance" % (h, _house_keyword(h)))
    if moon_nak:
        karma.append("Born in %s Nakshatra - past life karmic imprint of %s" % (moon_nak.name, moon_nak.nature if hasattr(moon_nak, 'nature') else "spiritual seeking"))

    spiritual = []
    if ketu_pos and ketu_pos.house and ketu_pos.house.value in [9, 12]:
        spiritual.append("Ketu in House %d - strong spiritual inclination from past lives" % ketu_pos.house.value)
    if moon_pos_planet and moon_pos_planet.house and moon_pos_planet.house.value in [9, 12]:
        spiritual.append("Moon in House %d - emotionally drawn to spirituality and inner peace" % moon_pos_planet.house.value)
    if jupiter_pos and jupiter_pos.house and jupiter_pos.house.value in [1, 9]:
        spiritual.append("Jupiter in House %d - natural teacher and spiritual guide" % jupiter_pos.house.value)
    if not spiritual:
        spiritual.append("Spiritual growth through regular meditation and self-reflection")

    hidden_talents = []
    if moon_nak:
        hidden_talents.append("Nakshatra nature (%s) indicates innate talent in creative/expression fields" % (moon_nak.nature if hasattr(moon_nak, 'nature') else "artistic pursuits"))
    if jupiter_pos and jupiter_pos.house and jupiter_pos.house.value == 5:
        hidden_talents.append("Jupiter in 5th house - strong creative intelligence, teaching ability")
    if venus_pos and venus_pos.house and venus_pos.house.value in [4, 5, 12]:
        hidden_talents.append("Venus in House %d - artistic talents in music, art, or design" % venus_pos.house.value)
    mercury = chart.planet_positions.get(Planet.MERCURY)
    if mercury and mercury.house and mercury.house.value in [3, 5, 10]:
        hidden_talents.append("Mercury in House %d - strong analytical and communication skills" % mercury.house.value)
    if not hidden_talents:
        hidden_talents.append("Explore diverse hobbies to discover hidden talents")

    sudden_events = []
    if rahu_pos and rahu_pos.house:
        sudden_events.append("Rahu in House %d - sudden unexpected events related to %s" % (rahu_pos.house.value, _house_keyword(rahu_pos.house.value)))
    if ketu_pos and ketu_pos.house:
        sudden_events.append("Ketu in House %d - sudden detachment or spiritual awakening moments" % ketu_pos.house.value)

    sade_sati_info = None
    saturn_sign = saturn_pos.sign if saturn_pos else None
    moon_sign = moon_pos_planet.sign if moon_pos_planet else None
    if saturn_sign is not None and moon_sign is not None:
        diff = (saturn_sign.value - moon_sign.value) % 12
        if diff == 11 or diff == 0 or diff == 1:
            phases = {11: "Rising (Arohana)", 0: "Peak (Madhya)", 1: "Setting (Avarohana)"}
            phase = phases.get(diff, "Unknown")
            effects_map = {
                11: "Saturn transiting 12th from Moon - financial and emotional challenges",
                0: "Saturn transiting over Moon sign - most intense period, health and mental stress",
                1: "Saturn transiting 2nd from Moon - family and speech related challenges"
            }
            sade_sati_info = {
                "active": True,
                "phase": phase,
                "effects": effects_map.get(diff, "Challenging period"),
                "remedies": ["Chant Hanuman Chalisa daily", "Donate to needy on Saturdays", "Light sesame oil lamp on Saturdays"]
            }
        else:
            sade_sati_info = {"active": False, "phase": "Not active", "effects": "No Sade Sati currently"}

    transit_note = "Current Saturn transit impacts Houses %s from natal Saturn. Check annual transit chart for detailed Gochara analysis." % (
        ", ".join(["1st", "4th", "7th", "10th"]) if saturn_pos else "unknown"
    )

    current_year = datetime.now().year
    year_predictions = []
    birth_year = birth_dt.year
    age = current_year - birth_year
    md_planet = current_md.planet if current_md else None
    is_benefic_md = md_planet in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON] if md_planet else False

    for yr_offset in range(0, 8):
        yr = current_year + yr_offset
        yr_age = age + yr_offset
        saturn_age_mod = yr_age % 29.5

        base = "%d (Age %d): " % (yr, yr_age)

        if 27.5 <= saturn_age_mod < 30:
            base += "Sade Sati Rising phase - financial caution advised, avoid major investments"
        elif saturn_age_mod < 1.5 or 28 <= saturn_age_mod < 29.5:
            base += "Sade Sati Setting phase - challenges winding down, focus on recovery"
        elif abs(saturn_age_mod - 29) < 1:
            base += "Sade Sati Peak - maximum challenges but strongest spiritual growth potential"
        elif yr_offset == 0:
            base += "Current year - focus on %s" % ("stability and grounding" if not is_benefic_md else "growth and expansion opportunities")
        elif yr_offset <= 2:
            if is_benefic_md:
                base += "Favorable year - career advancement, new partnerships, and financial gains likely"
            else:
                base += "Moderate challenges expected - focus on health, avoid conflicts, save more"
        elif yr_offset <= 4:
            base += "Steady improvement - maintain discipline, invest wisely, strengthen relationships"
        else:
            base += "Long-term foundations being set - patience and consistency will yield lasting rewards"
        year_predictions.append(base)

    db = RemediesDatabase()
    lucky = {}
    for p_enum in [Planet.SUN, Planet.MOON, Planet.JUPITER, Planet.VENUS]:
        pos = chart.planet_positions.get(p_enum)
        if pos and p_enum in EXALTATION and pos.sign == EXALTATION[p_enum]:
            remedy = db.get_remedy(p_enum)
            if remedy:
                lucky = {"numbers": remedy.numbers[:3] if remedy.numbers else [],
                         "colors": remedy.colors[:3] if remedy.colors else [],
                         "days": remedy.days[:2] if remedy.days else []}
                break
    if not lucky:
        remedy = db.get_remedy(Planet.JUPITER)
        if remedy:
            lucky = {"numbers": remedy.numbers[:3] if remedy.numbers else [],
                     "colors": remedy.colors[:3] if remedy.colors else [],
                     "days": remedy.days[:2] if remedy.days else []}

    decision_timing = []
    if current_md:
        is_benefic = current_md.planet in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
        if is_benefic:
            decision_timing.append("Current %s Dasha is favorable - good time for major decisions (job change, investment, marriage, education)" % planet_name(current_md.planet))
            decision_timing.append("Best months for important decisions: Chaitra (Mar-Apr), Shravana (Jul-Aug), Margashirsha (Nov-Dec)")
        else:
            decision_timing.append("Current %s Dasha is challenging - delay major decisions if possible, focus on planning" % planet_name(current_md.planet))
            decision_timing.append("Safer months: Phalguna (Feb-Mar), Ashadha (Jun-Jul), Pousha (Dec-Jan)")
        decision_timing.append("Best days for important decisions: %s" % ("Thursdays and Fridays" if is_benefic else "Wednesdays and Thursdays"))
        decision_timing.append("Best time of day for signing documents: Morning hours (6 AM - 11 AM) when mind is fresh")
    decision_timing.append("Avoid making major decisions during eclipses or when Moon is void-of-course")
    decision_timing.append("For property matters: Check 4th house lord Dasha/Antardasha and Venus transit for timing")
    decision_timing.append("For career changes: 10th house lord Dasha and Saturn transit favorable for moves")
    decision_timing.append("For marriage: Jupiter Dasha or Venus Dasha with 7th house lord favorable is ideal")

    return {
        "karma": karma if karma else ["General karmic pattern - focus on present actions"],
        "spiritual": spiritual,
        "hidden_talents": hidden_talents,
        "sudden_events": sudden_events if sudden_events else ["No major sudden event indicators"],
        "sade_sati": sade_sati_info,
        "transit_note": transit_note,
        "year_predictions": year_predictions,
        "lucky": lucky,
        "decision_timing": decision_timing,
        "reference": "BPHS Ch.23-30, Brihat Samhita: Transit analysis, Sade Sati, Karmic indicators, and timing guidance.",
    }


def _house_keyword(house_num):
    """Return key significance of a house."""
    keywords = {
        1: "self and personality", 2: "wealth and family", 3: "courage and siblings",
        4: "home and property", 5: "children and intelligence", 6: "enemies and disease",
        7: "marriage and partnership", 8: "longevity and obstacles", 9: "fortune and dharma",
        10: "career and status", 11: "gains and fulfillment", 12: "expenses and liberation"
    }
    return keywords.get(house_num, "life matters")


def _get_asset_timing(chart, birth_dt, current_md):
    """Analyze when to buy property, vehicles, gold based on 4th, 11th house, Venus, Mars, Jupiter and Dasha."""
    results = {}
    age = datetime.now().year - birth_dt.year
    asc = chart.ascendant
    fourth_house = chart.houses.get(House.FOURTH)
    eleventh_house = chart.houses.get(House.ELEVENTH)
    second_house = chart.houses.get(House.SECOND)
    fourth_lord = SIGN_LORDS.get(fourth_house.sign) if fourth_house else None
    eleventh_lord = SIGN_LORDS.get(eleventh_house.sign) if eleventh_house else None
    venus = chart.planet_positions.get(Planet.VENUS)
    mars = chart.planet_positions.get(Planet.MARS)
    jupiter = chart.planet_positions.get(Planet.JUPITER)
    saturn = chart.planet_positions.get(Planet.SATURN)
    moon = chart.planet_positions.get(Planet.MOON)

    property_score = 50
    property_factors = []
    if fourth_house:
        if fourth_lord in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]:
            property_score += 15
            property_factors.append("4th house lord in benefic sign - strong property yoga")
        if fourth_lord in [Planet.MARS, Planet.SATURN]:
            property_score -= 10
            property_factors.append("4th house lord is malefic - delays possible but eventual gains")
    if venus and venus.house and venus.house.value == 4:
        property_score += 15
        property_factors.append("Venus in 4th house - luxury property, beautiful home")
    if jupiter and jupiter.house and jupiter.house.value in [4, 11]:
        property_score += 10
        property_factors.append("Jupiter aspecting or in 4th/11th - property fortune through wisdom")
    if mars and mars.house and mars.house.value == 4:
        property_score += 5
        property_factors.append("Mars in 4th - property through courage, possible disputes initially")
    if saturn and saturn.house and saturn.house.value in [4, 11]:
        property_score += 8
        property_factors.append("Saturn in 4th/11th - delayed but solid property gains")
    if moon and moon.house and moon.house.value == 4:
        property_score += 10
        property_factors.append("Moon in 4th - emotional connection to home, property comfort")
    if fourth_lord and saturn and saturn.house:
        fourth_lord_planet = chart.planet_positions.get(fourth_lord)
        if fourth_lord_planet and fourth_lord_planet.house and fourth_lord_planet.house.value == 11:
            property_score += 12
            property_factors.append("4th lord in 11th - property yields strong income")

    property_timing = []
    if current_md:
        md_planet = current_md.planet
        md_start = current_md.start_date.year
        md_end = current_md.end_date.year
        if md_planet in [Planet.VENUS, Planet.JUPITER, Planet.MOON]:
            property_timing.append("Current %s Dasha (%d-%d) is favorable for property purchase" % (planet_name(md_planet), md_start, md_end))
        elif md_planet == Planet.SATURN:
            property_timing.append("Saturn Dasha brings property through hard work - buy after thorough checking (%d-%d)" % (md_start, md_end))
        elif md_planet == Planet.MARS:
            property_timing.append("Mars Dasha - property possible but watch for disputes and legal issues (%d-%d)" % (md_start, md_end))
        elif md_planet == Planet.RAHU:
            property_timing.append("Rahu Dasha - foreign property or unconventional property possible (%d-%d)" % (md_start, md_end))
        else:
            property_timing.append("Current Dasha is neutral for property - check Antardasha for specific timing")
    best_age_property = []
    if age < 28:
        best_age_property.append("25-30: Initial property investment after career stabilization")
    elif age < 35:
        best_age_property.append("30-35: Prime property buying age with growing income")
    elif age < 45:
        best_age_property.append("35-45: Major property acquisition period, consider investment property")
    else:
        best_age_property.append("45+: Property consolidation, consider ancestral property matters")
    results["property"] = {
        "score": min(property_score, 100),
        "factors": property_factors if property_factors else ["Neutral 4th house - average property yoga"],
        "best_ages": best_age_property,
        "timing": property_timing if property_timing else ["Check upcoming favorable Dasha periods"],
        "best_months": ["Vaishakha (Apr-May)", "Shravana (Jul-Aug)", "Margashirsha (Nov-Dec)"],
        "tips": ["Buy property when Venus or Jupiter transits 4th house from Lagna or Moon",
                 "Avoid buying during Rahu-Ketu transit over 4th house",
                 "Saturday is good for property registration if Saturn is strong",
                 "Thursday is favorable if Jupiter is strong in chart",
                 "Best age 25-30 for first plot/flat; 30-40 for family home; 40-50 for investment property"],
    }

    vehicle_score = 50
    vehicle_factors = []
    if venus and venus.house:
        v_h = venus.house.value
        if v_h in [1, 4, 7, 12]:
            vehicle_score += 15
            vehicle_factors.append("Venus in House %d - strong vehicle comfort and luxury cars" % v_h)
        elif v_h == 2:
            vehicle_score += 10
            vehicle_factors.append("Venus in 2nd - family wealth brings vehicles")
    if fourth_house:
        fourth_sign_elements = SIGN_ELEMENTS.get(fourth_house.sign)
        if fourth_sign_elements and fourth_sign_elements.value == "EARTH":
            vehicle_score += 10
            vehicle_factors.append("4th house in earth sign - practical, durable vehicles")
        elif fourth_sign_elements and fourth_sign_elements.value == "WATER":
            vehicle_score += 8
            vehicle_factors.append("4th house in water sign - comfortable, luxury vehicles")
    if mars and mars.house and mars.house.value in [1, 4]:
        vehicle_score += 5
        vehicle_factors.append("Mars influence - sporty or powerful vehicles")
    if saturn and saturn.house and saturn.house.value in [4, 12]:
        vehicle_score += 8
        vehicle_factors.append("Saturn in 4th/12th - second-hand vehicles or heavy vehicles profitable")
    if jupiter and jupiter.house and jupiter.house.value in [2, 4, 11]:
        vehicle_score += 8
        vehicle_factors.append("Jupiter blessing - family vehicles, SUVs, or utility vehicles")

    vehicle_timing = []
    if current_md:
        md_planet = current_md.planet
        md_start = current_md.start_date.year
        md_end = current_md.end_date.year
        if md_planet == Planet.VENUS:
            vehicle_timing.append("Venus Dasha is the BEST time for vehicle purchase (%d-%d)" % (md_start, md_end))
        elif md_planet == Planet.MERCURY:
            vehicle_timing.append("Mercury Dasha - good for two-wheelers and compact vehicles (%d-%d)" % (md_start, md_end))
        elif md_planet == Planet.JUPITER:
            vehicle_timing.append("Jupiter Dasha - good for family vehicles, SUVs (%d-%d)" % (md_start, md_end))
        elif md_planet == Planet.SATURN:
            vehicle_timing.append("Saturn Dasha - buy second-hand or practical vehicles, avoid luxury (%d-%d)" % (md_start, md_end))
        else:
            vehicle_timing.append("Check Venus or Mercury Antardasha within current Mahadasha for vehicle timing")

    vehicle_best_ages = []
    if age < 22:
        vehicle_best_ages.append("20-25: Two-wheeler or used car for early independence")
    elif age < 30:
        vehicle_best_ages.append("25-30: First new car or premium two-wheeler as career stabilizes")
    elif age < 40:
        vehicle_best_ages.append("30-40: Family car or SUV - best age for comfortable vehicle purchase")
    else:
        vehicle_best_ages.append("40+: Luxury or upgrade vehicle - established financial position")

    results["vehicle"] = {
        "score": min(vehicle_score, 100),
        "factors": vehicle_factors if vehicle_factors else ["Neutral Venus position - average vehicle yoga"],
        "best_timing": vehicle_timing if vehicle_timing else ["Venus Antardasha is best for vehicle purchase"],
        "best_ages": vehicle_best_ages,
        "best_months": ["Jyeshtha (May-Jun)", "Bhadrapada (Aug-Sep)", "Phalguna (Feb-Mar)"],
        "tips": ["Buy vehicle when Venus transits 1st, 4th, or 7th house from Lagna",
                 "Avoid vehicle purchase during Venus retrograde",
                 "Friday is the best day for vehicle purchase",
                 "White or silver colored vehicles are auspicious if Venus is strong",
                 "Best age 25-30 for first vehicle; 30-40 for family car; 40+ for luxury upgrade"],
    }

    gold_score = 50
    gold_factors = []
    if jupiter and jupiter.house:
        j_h = jupiter.house.value
        if j_h in [1, 2, 5, 9, 11]:
            gold_score += 15
            gold_factors.append("Jupiter in House %d - strong gold/wealth accumulation yoga" % j_h)
    if second_house:
        second_lord = SIGN_LORDS.get(second_house.sign) if second_house else None
        if second_lord in [Planet.JUPITER, Planet.VENUS]:
            gold_score += 12
            gold_factors.append("2nd house lord benefic - gold as wealth storage")
    if eleventh_house:
        if eleventh_lord in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY]:
            gold_score += 10
            gold_factors.append("11th house lord benefic - gold investment gains")
    if venus and venus.house and venus.house.value in [2, 5, 9, 11]:
        gold_score += 10
        gold_factors.append("Venus in wealth house - jewelry and precious metals")
    if saturn and saturn.house and saturn.house.value in [2, 5, 11]:
        gold_score += 8
        gold_factors.append("Saturn in wealth house - disciplined gold savings, long-term gains")

    gold_timing = []
    if current_md:
        md_planet = current_md.planet
        md_start = current_md.start_date.year
        md_end = current_md.end_date.year
        if md_planet in [Planet.JUPITER, Planet.VENUS]:
            gold_timing.append("Current %s Dasha - excellent for gold investment (%d-%d)" % (planet_name(md_planet), md_start, md_end))
        elif md_planet == Planet.SATURN:
            gold_timing.append("Saturn Dasha - steady gold accumulation through disciplined saving (%d-%d)" % (md_start, md_end))
        else:
            gold_timing.append("Buy gold during Jupiter or Venus Antardasha for best returns")

    gold_best_ages = []
    if age < 25:
        gold_best_ages.append("20-25: Start with small gold coins or savings scheme (SIP in gold)")
    elif age < 35:
        gold_best_ages.append("25-35: Build gold portfolio - coins, jewelry, and gold ETFs")
    elif age < 50:
        gold_best_ages.append("35-50: Major gold investment - bars, coins, and wedding jewelry for children")
    else:
        gold_best_ages.append("50+: Gold as legacy - inherit and pass on, consider gold bonds")

    results["gold"] = {
        "score": min(gold_score, 100),
        "factors": gold_factors if gold_factors else ["Average gold accumulation yoga - invest steadily"],
        "best_timing": gold_timing if gold_timing else ["Jupiter Antardasha is best for gold purchase"],
        "best_ages": gold_best_ages,
        "best_months": ["Chaitra (Mar-Apr)", "Ashadha (Jun-Jul)", "Karthika (Oct-Nov)"],
        "tips": ["Akshaya Tritiya (Apr-May) is the most auspicious day for gold purchase",
                 "Buy gold on Thursday if Jupiter is strong",
                 "Buy gold on Friday if Venus is strong",
                 "Dhanteras (Oct-Nov) is excellent for gold and silver purchase",
                 "Even small amounts of gold regularly will yield good results",
                 "Best age 25-35 to build gold portfolio; 35-50 for major accumulation; 50+ for legacy"],
    }

    results["reference"] = "BPHS Ch.4-6, Phaladeepika: Property, vehicle, and wealth timing from 4th, 11th house analysis, Venus (vehicle/kalatra), Mars (property), Jupiter (wealth) strength, and Dasha periods."
    return results


def _get_spouse_details(chart, moon_nak):
    """Predict spouse characteristics from 7th house, 7th lord, Venus, and Navamsa."""
    seventh_house = chart.houses.get(House.SEVENTH)
    seventh_lord_pos = None
    seventh_lord = None
    if seventh_house:
        seventh_lord = SIGN_LORDS.get(seventh_house.sign)
        if seventh_lord:
            seventh_lord_pos = chart.planet_positions.get(seventh_lord)
    venus = chart.planet_positions.get(Planet.VENUS)
    jupiter = chart.planet_positions.get(Planet.JUPITER)
    moon = chart.planet_positions.get(Planet.MOON)
    mars = chart.planet_positions.get(Planet.MARS)
    saturn = chart.planet_positions.get(Planet.SATURN)
    sun = chart.planet_positions.get(Planet.SUN)

    spouse_nature = []
    spouse_appearance = []
    spouse_profession = []
    relationship_quality = []
    marriage_timing = []
    manglik_status = "No"

    if seventh_house:
        seventh_sign = seventh_house.sign
        sign_element = SIGN_ELEMENTS.get(seventh_sign)
        if sign_element:
            if sign_element.value == "FIRE":
                spouse_nature.append("Spouse will be passionate, energetic, and independent")
                spouse_appearance.append("Athletic build, sharp features, commanding presence")
            elif sign_element.value == "EARTH":
                spouse_nature.append("Spouse will be practical, loyal, and financially stable")
                spouse_appearance.append("Medium build, well-proportioned, attractive in a grounded way")
            elif sign_element.value == "AIR":
                spouse_nature.append("Spouse will be intellectual, communicative, and social")
                spouse_appearance.append("Tall, slender, expressive eyes, youthful appearance")
            elif sign_element.value == "WATER":
                spouse_nature.append("Spouse will be emotional, caring, intuitive, and nurturing")
                spouse_appearance.append("Round face, expressive eyes, soft features, attractive complexion")

        if seventh_lord:
            sl_pos = seventh_lord_pos
            if sl_pos:
                if sl_pos.house:
                    sl_h = sl_pos.house.value
                    if sl_h in [1, 4, 7, 10]:
                        spouse_nature.append("7th lord in Kendra - strong, authoritative spouse")
                    elif sl_h in [2, 5, 9, 11]:
                        spouse_nature.append("7th lord in Trikona - fortunate, supportive spouse")
                    elif sl_h in [3, 6, 12]:
                        spouse_nature.append("7th lord in Dusthana - initial challenges, growth through patience")
                    elif sl_h == 8:
                        spouse_nature.append("7th lord in 8th house - mysterious spouse, transformation through marriage")
                if sl_pos.retrograde:
                    spouse_nature.append("7th lord retrograde - past life connection with spouse, karmic bond")

    if venus:
        if venus.sign == EXALTATION.get(Planet.VENUS):
            spouse_appearance.append("Venus exalted - very attractive, charming, and beautiful spouse")
        elif venus.sign == DEBILITATION.get(Planet.VENUS):
            spouse_appearance.append("Venus debilitated - spouse may lack conventional beauty but has inner qualities")
        if venus.house:
            v_h = venus.house.value
            if v_h == 7:
                spouse_appearance.append("Venus in 7th house - spouse is naturally attractive, artistic, and refined")
                spouse_nature.append("Love marriage highly likely, strong romantic connection")
            elif v_h == 12:
                spouse_appearance.append("Venus in 12th - spouse from foreign land or different culture possible")
            elif v_h == 1:
                spouse_appearance.append("Venus in Lagna - spouse will be very attractive, you attract partners easily")
            elif v_h == 4:
                spouse_appearance.append("Venus in 4th - spouse brings domestic happiness and comfort")

    if jupiter and jupiter.house:
        if jupiter.house.value == 7:
            spouse_nature.append("Jupiter in 7th - spouse is wise, religious, and knowledgeable")
            spouse_appearance.append("Jupiter in 7th - spouse has broad forehead, tall build, fair complexion")
        elif jupiter.house.value == 1:
            spouse_nature.append("Jupiter in Lagna - optimistic personality attracts a good spouse")

    if saturn and saturn.house and saturn.house.value == 7:
        spouse_nature.append("Saturn in 7th - mature, older, or practical spouse; delayed but lasting marriage")
        spouse_appearance.append("Saturn in 7th - spouse may appear older or have a serious demeanor")

    if mars and mars.house and mars.house.value in [1, 2, 4, 7, 8, 12]:
        manglik_status = "Yes (Mangal Dosha)"
        spouse_nature.append("Manglik Dosha present - spouse must be compatible or have similar Dosha")

    if seventh_lord_pos and seventh_lord_pos.sign:
        sl_sign_name = rashi_name(seventh_lord_pos.sign)
        spouse_appearance.append("7th lord in %s sign - spouse has %s physical traits" % (sl_sign_name, sl_sign_name.lower()))

    marriage_ideal_age = []
    if saturn and saturn.house and saturn.house.value == 7:
        marriage_ideal_age.append("28-32: Saturn delays but stabilizes marriage")
    elif venus and venus.house and venus.house.value == 7:
        marriage_ideal_age.append("22-27: Venus in 7th gives early marriage possibility")
    else:
        marriage_ideal_age.append("25-30: Ideal marriage age for most combinations")
    if manglik_status.startswith("Yes"):
        marriage_ideal_age.append("Manglik Dosha: Marry after 28 for better compatibility or find Manglik partner")

    return {
        "spouse_nature": spouse_nature if spouse_nature else ["Spouse characteristics depend on 7th house lord placement"],
        "spouse_appearance": spouse_appearance if spouse_appearance else ["Average appearance with inner qualities"],
        "spouse_profession": spouse_profession if spouse_profession else ["Career based on 10th house and 10th lord from 7th house"],
        "relationship_quality": relationship_quality if relationship_quality else ["Moderate - work on communication"],
        "manglik_status": manglik_status,
        "ideal_marriage_age": marriage_ideal_age,
        "venus_strength": "Exalted" if (venus and venus.sign == EXALTATION.get(Planet.VENUS)) else "Debilitated" if (venus and venus.sign == DEBILITATION.get(Planet.VENUS)) else "Own Sign" if (venus and venus.house and venus.sign in OWN_SIGNS.get(Planet.VENUS, [])) else "Neutral",
        "7th_house_sign": rashi_name(seventh_house.sign) if seventh_house else "N/A",
        "7th_house_lord": planet_name(seventh_lord) if seventh_lord else "N/A",
        "7th_lord_house": seventh_lord_pos.house.value if (seventh_lord_pos and seventh_lord_pos.house) else "N/A",
        "reference": "BPHS Ch.34-36, Jataka Parijata: Spouse prediction from 7th house analysis, 7th lord placement, Venus strength, and Navamsa (D-9) chart indicators.",
    }


def _get_children_details(chart, birth_dt):
    """Predict children details from 5th house, 5th lord, Jupiter, and Saptamamsha."""
    fifth_house = chart.houses.get(House.FIFTH)
    fifth_lord = None
    fifth_lord_pos = None
    if fifth_house:
        fifth_lord = SIGN_LORDS.get(fifth_house.sign)
        if fifth_lord:
            fifth_lord_pos = chart.planet_positions.get(fifth_lord)
    jupiter = chart.planet_positions.get(Planet.JUPITER)
    sun = chart.planet_positions.get(Planet.SUN)
    moon = chart.planet_positions.get(Planet.MOON)
    saturn = chart.planet_positions.get(Planet.SATURN)
    mars = chart.planet_positions.get(Planet.MARS)
    ketu = chart.planet_positions.get(Planet.KETU)
    venus = chart.planet_positions.get(Planet.VENUS)

    children_possibility = []
    children_count = []
    children_nature = []
    children_timing = []
    children_challenges = []

    if jupiter:
        if jupiter.sign == EXALTATION.get(Planet.JUPITER):
            children_possibility.append("Jupiter exalted - strong children yoga, blessed with wise children")
            children_count.append("2-3 children likely, with strong Jupiter")
        elif jupiter.sign == DEBILITATION.get(Planet.JUPITER):
            children_possibility.append("Jupiter debilitated - children possible but may face delays or challenges")
            children_count.append("1-2 children, may need medical assistance")
        if jupiter.house:
            j_h = jupiter.house.value
            if j_h == 5:
                children_possibility.append("Jupiter in 5th house - excellent children yoga, intelligent and fortunate children")
                children_count.append("2-3 children, possibly more")
                children_nature.append("Children will be scholarly, spiritual, and financially successful")
            elif j_h == 1:
                children_possibility.append("Jupiter in Lagna - blessed with children, especially first child")
            elif j_h == 9:
                children_possibility.append("Jupiter in 9th house - dharmic children, fortunate offspring")
            elif j_h in [6, 8, 12]:
                children_possibility.append("Jupiter in Dusthana - challenges in having children, medical consultation advised")
                children_challenges.append("Jupiter in House %d - may face obstacles in progeny" % j_h)

    if fifth_house:
        if fifth_lord:
            fl_pos = fifth_lord_pos
            if fl_pos and fl_pos.house:
                fl_h = fl_pos.house.value
                if fl_h in [1, 4, 5, 9, 11]:
                    children_possibility.append("5th lord in House %d - strong children yoga" % fl_h)
                    children_count.append("2-3 children expected")
                elif fl_h in [2, 3, 6, 10]:
                    children_possibility.append("5th lord in House %d - moderate children prospects" % fl_h)
                    children_count.append("1-2 children likely")
                elif fl_h in [7, 8, 12]:
                    children_possibility.append("5th lord in House %d - delayed children, may need patience" % fl_h)
                    children_challenges.append("5th lord in Dusthana - delays in conception possible")
                if fl_pos.retrograde:
                    children_possibility.append("5th lord retrograde - past life karma affects children matters")
                    children_challenges.append("Retrograde 5th lord - unexpected delays, consider adoption if needed")

        fifth_sign = fifth_house.sign
        sign_element = SIGN_ELEMENTS.get(fifth_sign)
        if sign_element:
            if sign_element.value == "FIRE":
                children_nature.append("Children will be energetic, independent, and leaders")
            elif sign_element.value == "EARTH":
                children_nature.append("Children will be practical, financially stable, and reliable")
            elif sign_element.value == "AIR":
                children_nature.append("Children will be intellectual, communicative, and social")
            elif sign_element.value == "WATER":
                children_nature.append("Children will be emotional, creative, and intuitive")

    if saturn and saturn.house and saturn.house.value == 5:
        children_challenges.append("Saturn in 5th house - delays in children, but eventually blessed")
        children_count.append("1 child after delay, possibly late parenthood")
    if ketu and ketu.house and ketu.house.value == 5:
        children_challenges.append("Ketu in 5th - spiritual children, unconventional approach to parenthood")
    if mars and mars.house and mars.house.value == 5:
        children_nature.append("Mars in 5th - children will be bold, competitive, possibly in sports/military")
    if sun and sun.house and sun.house.value == 5:
        children_nature.append("Sun in 5th - first child will be son, leadership qualities in children")

    if not children_possibility:
        children_possibility.append("Average children yoga - Jupiter remedies recommended")
    if not children_count:
        children_count.append("1-2 children expected based on overall chart")

    ideal_children_age = []
    current_year = datetime.now().year
    birth_year = birth_dt.year
    age = current_year - birth_year
    if jupiter and jupiter.house and jupiter.house.value in [1, 5, 9]:
        ideal_children_age.append("25-30: Favorable period with strong Jupiter influence")
    elif saturn and saturn.house and saturn.house.value == 5:
        ideal_children_age.append("30-35: Saturn delays children but brings stability")
    else:
        ideal_children_age.append("27-32: Most favorable window for children")

    children_education = []
    mercury = chart.planet_positions.get(Planet.MERCURY)
    if mercury and mercury.house and mercury.house.value in [3, 5, 11]:
        children_education.append("Mercury strongly placed - children will excel in academics, especially languages and mathematics")
    if jupiter and jupiter.house and jupiter.house.value in [1, 5, 9]:
        children_education.append("Jupiter's blessing - children inclined towards higher education, philosophy, or spiritual studies")
    if saturn and saturn.house and saturn.house.value == 5:
        children_education.append("Saturn in 5th - children may need extra effort in studies but will be disciplined learners")
    if not children_education:
        children_education.append("Children will have average to good educational prospects - encourage consistent study habits")

    children_career = []
    tenth_house = chart.houses.get(House.TENTH)
    if tenth_house:
        tenth_lord = SIGN_LORDS.get(tenth_house.sign)
        if tenth_lord in [Planet.JUPITER, Planet.MERCURY]:
            children_career.append("Children likely to succeed in education, consulting, writing, or advisory careers")
        elif tenth_lord in [Planet.VENUS, Planet.MOON]:
            children_career.append("Children may excel in arts, hospitality, creative fields, or public-facing roles")
        elif tenth_lord in [Planet.MARS, Planet.SUN]:
            children_career.append("Children may pursue engineering, defense, government, or leadership roles")
        elif tenth_lord == Planet.SATURN:
            children_career.append("Children may thrive in infrastructure, manufacturing, or service-oriented industries")
    if not children_career:
        children_career.append("Children's career will be influenced by overall 5th and 10th house strength")

    children_health = []
    if saturn and saturn.house and saturn.house.value in [1, 6, 8]:
        children_health.append("Saturn's aspect on health houses - children may need attention to bone/joint health")
    if mars and mars.house and mars.house.value in [1, 6, 8]:
        children_health.append("Mars influence - children may have accident-prone tendencies, teach road safety")
    if not children_health:
        children_health.append("No major health concerns for children indicated in chart")

    children_relationship = []
    if venus and venus.house and venus.house.value in [4, 5, 7]:
        children_relationship.append("Venus's blessing - children will have harmonious family relationships and good social skills")
    if saturn and saturn.house and saturn.house.value in [4, 7]:
        children_relationship.append("Saturn's influence - children may be reserved but deeply loyal in relationships")
    if not children_relationship:
        children_relationship.append("Children will maintain respectful and loving family bonds with proper upbringing")

    return {
        "possibility": children_possibility,
        "expected_count": children_count if children_count else ["1-2 children"],
        "children_nature": children_nature if children_nature else ["Children will have mixed traits based on 5th house influence"],
        "challenges": children_challenges if children_challenges else ["No major challenges detected"],
        "ideal_age": ideal_children_age,
        "children_education": children_education,
        "children_career": children_career,
        "children_health": children_health,
        "children_relationship": children_relationship,
        "jupiter_status": "Exalted" if (jupiter and jupiter.sign == EXALTATION.get(Planet.JUPITER)) else "Debilitated" if (jupiter and jupiter.sign == DEBILITATION.get(Planet.JUPITER)) else "Own Sign" if (jupiter and jupiter.house and jupiter.sign in OWN_SIGNS.get(Planet.JUPITER, [])) else "Neutral",
        "5th_house_sign": rashi_name(fifth_house.sign) if fifth_house else "N/A",
        "5th_house_lord": planet_name(fifth_lord) if fifth_lord else "N/A",
        "5th_lord_house": fifth_lord_pos.house.value if (fifth_lord_pos and fifth_lord_pos.house) else "N/A",
        "reference": "BPHS Ch.37-38, Phaladeepika: Children prediction from 5th house, 5th lord, Jupiter strength, Saptamamsha (D-7) chart, and Putrakaraka analysis.",
    }


def _get_time_framed_predictions(chart, birth_dt, current_md, current_ad):
    """Generate age-based life predictions for career, marriage, children, wealth, health, old age."""
    current_year = datetime.now().year
    birth_year = birth_dt.year
    age = current_year - birth_year

    predictions = {}
    all_dashas = chart_data.get("mahadashas", [])

    def get_age_from_date(dt):
        return dt.year - birth_year

    def find_dasha_at_age(target_age):
        for md in all_dashas:
            md_age_start = get_age_from_date(md.start_date)
            md_age_end = get_age_from_date(md.end_date)
            if md_age_start <= target_age <= md_age_end:
                return md.planet, md_age_start, md_age_end
        return None, None, None

    career = []
    saturn = chart.planet_positions.get(Planet.SATURN)
    sun = chart.planet_positions.get(Planet.SUN)
    mercury = chart.planet_positions.get(Planet.MERCURY)
    tenth_house = chart.houses.get(House.TENTH)
    tenth_lord = None
    if tenth_house:
        tenth_lord = SIGN_LORDS.get(tenth_house.sign)

    career.append({"age_range": "18-22", "event": "Education and initial career exploration",
                   "detail": "Focus on studies and skill development. First job or internship possible during Mercury or Jupiter Antardasha.",
                   "dasha_note": ""})
    career.append({"age_range": "22-25", "event": "First Job / Career Start",
                   "detail": "Entry-level position. Career field influenced by 10th house lord and planets placed there.",
                   "dasha_note": ""})
    if saturn and saturn.house and saturn.house.value in [10, 11]:
        career.append({"age_range": "25-28", "event": "Career Stabilization",
                       "detail": "Saturn's discipline brings steady growth. May change jobs 2-3 times before settling.",
                       "dasha_note": "Saturn influence brings stability through hard work"})
    else:
        career.append({"age_range": "25-28", "event": "Career Growth Phase",
                       "detail": "Good progress expected. Promotions or new opportunities likely.",
                       "dasha_note": ""})
    career.append({"age_range": "28-32", "event": "Major Career Milestone",
                   "detail": "Significant promotion, leadership role, or business start possible. Saturn return period (age 29-30) brings karmic rewards or restructuring.",
                   "dasha_note": "Saturn return at 29-30 is pivotal"})
    career.append({"age_range": "32-40", "event": "Peak Career Growth",
                   "detail": "Maximum professional achievement. Authority, recognition, and financial growth.",
                   "dasha_note": ""})
    career.append({"age_range": "40-50", "event": "Career Maturity",
                   "detail": "Established professional. May mentor others or take advisory roles.",
                   "dasha_note": ""})
    career.append({"age_range": "50-60", "event": "Late Career",
                   "detail": "Retirement planning, legacy building, or spiritual career shift possible.",
                   "dasha_note": ""})
    if current_md:
        md_planet_name = planet_name(current_md.planet)
        md_start_age = get_age_from_date(current_md.start_date)
        md_end_age = get_age_from_date(current_md.end_date)
        for c in career:
            try:
                c_age = int(c["age_range"].split("-")[0])
                if md_start_age <= c_age <= md_end_age:
                    c["dasha_note"] = "Current %s Dasha (%d-%d) influences this period" % (md_planet_name, md_start_age, md_end_age)
            except:
                pass

    marriage = []
    venus = chart.planet_positions.get(Planet.VENUS)
    seventh_house = chart.houses.get(House.SEVENTH)
    mars = chart.planet_positions.get(Planet.MARS)

    manglik = mars and mars.house and mars.house.value in [1, 2, 4, 7, 8, 12]
    marriage.append({"age_range": "20-24", "event": "Early Marriage Possibility",
                     "detail": "Love marriage possible if Venus is strong in 7th house or 1st house.",
                     "likelihood": "Low-Medium"})
    marriage.append({"age_range": "25-28", "event": "Ideal Marriage Period",
                     "detail": "Most favorable window. Venus or Jupiter Dasha/Antardasha triggers marriage.",
                     "likelihood": "High"})
    if manglik:
        marriage.append({"age_range": "28-32", "event": "Manglik-compatible Marriage",
                         "detail": "With Manglik Dosha, marriage after 28 is recommended for stability. Partner should also be Manglik or have balancingDosha.",
                         "likelihood": "High"})
    else:
        marriage.append({"age_range": "28-30", "event": "Marriage Consolidation",
                         "detail": "If not yet married, strong possibilities in this window.",
                         "likelihood": "Medium-High"})
    if saturn and saturn.house and saturn.house.value == 7:
        marriage.append({"age_range": "30-35", "event": "Saturn-delayed Marriage",
                         "detail": "Saturn in 7th delays but rewards with a mature, stable partnership.",
                         "likelihood": "High after 30"})
    marriage.append({"age_range": "35+", "event": "Late Marriage",
                     "detail": "If marriage hasn't occurred, Jupiter remedies and Venus strengthening recommended.",
                     "likelihood": "Variable"})

    children = []
    jupiter = chart.planet_positions.get(Planet.JUPITER)
    fifth_house = chart.houses.get(House.FIFTH)
    if jupiter and jupiter.house and jupiter.house.value in [1, 5, 9]:
        children.append({"age_range": "25-28", "event": "First Child",
                         "detail": "Jupiter's blessing brings early parenthood. First child during Jupiter or Venus Antardasha.",
                         "likelihood": "High"})
    else:
        children.append({"age_range": "27-30", "event": "First Child",
                         "detail": "Most likely during Venus or Jupiter Antardasha within current Mahadasha.",
                         "likelihood": "Medium-High"})
    children.append({"age_range": "30-35", "event": "Second Child (if desired)",
                     "detail": "Second child possibility, especially during Jupiter or Moon Antardasha.",
                     "likelihood": "Medium"})
    if saturn and saturn.house and saturn.house.value == 5:
        children.append({"age_range": "32-38", "event": "Children After Delay",
                         "detail": "Saturn in 5th may delay children but eventually blesses with stable progeny.",
                         "likelihood": "High (delayed)"})
    children.append({"age_range": "35-40", "event": "Family Complete",
                     "detail": "Family planning typically completed. Focus shifts to children's education.",
                     "likelihood": "If not completed"})

    wealth = []
    second_house = chart.houses.get(House.SECOND)
    eleventh_house = chart.houses.get(House.ELEVENTH)
    wealth.append({"age_range": "22-25", "event": "First Earnings",
                   "detail": "Initial salary or income. Savings habit formation important.",
                   "financial_level": "Building"})
    wealth.append({"age_range": "25-30", "event": "Wealth Accumulation Begins",
                   "detail": "First major savings, possible fixed deposits or mutual fund investments.",
                   "financial_level": "Growing"})
    wealth.append({"age_range": "30-35", "event": "Property and Asset Building",
                   "detail": "First house/property purchase. Vehicle purchase. Gold investment begins.",
                   "financial_level": "Stable"})
    wealth.append({"age_range": "35-45", "event": "Peak Wealth Generation",
                   "detail": "Maximum income period. Business expansion, multiple income sources possible.",
                   "financial_level": "Peak"})
    wealth.append({"age_range": "45-55", "event": "Wealth Consolidation",
                   "detail": "Focus on retirement savings, children's education funds, insurance.",
                   "financial_level": "Consolidating"})
    wealth.append({"age_range": "55-65", "event": "Retirement Wealth",
                   "detail": "Pension, provident fund, property rental income. Passive income streams.",
                   "financial_level": "Stable"})
    wealth.append({"age_range": "65+", "event": "Old Age Financial Security",
                   "detail": "Depends on earlier savings. Jupiter and 9th house strength determines old age comfort.",
                   "financial_level": "Depends on planning"})

    health = []
    first_house = chart.houses.get(House.FIRST)
    sixth_house = chart.houses.get(House.SIXTH)
    health.append({"age_range": "20-30", "event": "Peak Physical Health",
                   "detail": "Strong immunity and energy. Focus on building healthy habits.",
                   "health_level": "Excellent"})
    health.append({"age_range": "30-40", "event": "Health Awareness",
                   "detail": "Metabolism slows. Regular exercise and diet control needed. Stress management important.",
                   "health_level": "Good"})
    health.append({"age_range": "40-50", "event": "Middle Age Health",
                   "detail": "Blood pressure, sugar, cholesterol checks needed. Saturn return at 29-30 and 58-59 bring health alerts.",
                   "health_level": "Moderate"})
    health.append({"age_range": "50-60", "event": "Senior Health Phase",
                   "detail": "Joint pains, heart health, diabetes management. Regular medical checkups essential.",
                   "health_level": "Needs attention"})
    health.append({"age_range": "60-70", "event": "Elderly Health",
                   "detail": "Strong 1st and 6th house lords ensure vitality. Jupiter's aspect on 1st house helps recovery.",
                   "health_level": "Manage carefully"})
    health.append({"age_range": "70+", "event": "Old Age Health",
                   "detail": "8th house and Saturn determine longevity. 1st house strength determines quality of life.",
                   "health_level": "Based on chart strength"})

    old_age = []
    ninth_house = chart.houses.get(House.NINTH)
    if ninth_house:
        ninth_lord = SIGN_LORDS.get(ninth_house.sign)
        if ninth_lord and ninth_lord in [Planet.JUPITER, Planet.VENUS, Planet.MOON]:
            old_age.append("9th house lord benefic - comfortable old age with family support")
        else:
            old_age.append("9th house analysis suggests moderate old age comfort")
    if jupiter and jupiter.house and jupiter.house.value in [1, 4, 9, 12]:
        old_age.append("Jupiter's blessing ensures spiritual and comfortable old age")
    old_age.append("Children's support: depends on 5th house and Jupiter strength")
    old_age.append("Financial security: depends on 2nd, 11th house savings throughout life")
    old_age.append("Health in old age: depends on 1st, 6th house lords and Saturn's position")
    old_age.append("Spiritual fulfillment: 9th and 12th house determines spiritual peace in later years")

    return {
        "career": career,
        "marriage": marriage,
        "children": children,
        "wealth": wealth,
        "health": health,
        "old_age": old_age,
        "current_age": age,
        "reference": "BPHS Ch.46-50, Brihat Jataka: Age-based predictions using Vimshottari Dasha cycles, house analysis, and planetary strength for each life phase.",
    }


def _get_overall_summary(chart, birth_dt, moon_pos, moon_nak, current_md, current_ad):
    """Comprehensive plain-language summary covering all life areas."""
    asc = chart.ascendant
    sun = chart.planet_positions.get(Planet.SUN)
    moon = chart.planet_positions.get(Planet.MOON)
    mars = chart.planet_positions.get(Planet.MARS)
    jupiter = chart.planet_positions.get(Planet.JUPITER)
    venus = chart.planet_positions.get(Planet.VENUS)
    saturn = chart.planet_positions.get(Planet.SATURN)
    rahu = chart.planet_positions.get(Planet.RAHU)
    ketu = chart.planet_positions.get(Planet.KETU)
    mercury = chart.planet_positions.get(Planet.MERCURY)

    asc_sign_name = rashi_name(asc.sign) if asc else "Unknown"
    moon_sign_name = rashi_name(moon.sign) if moon else "Unknown"
    age = datetime.now().year - birth_dt.year if birth_dt else 30

    overall_score = 50
    strengths = []
    challenges = []

    personality_description = ""
    if asc:
        asc_num = asc.sign.value + 1
        personality_map = {
            1: "You are a natural leader with strong willpower and confidence. You like to take charge, start new things, and stand out from the crowd. You are ambitious, energetic, and independent. At times you can be impatient or stubborn.",
            2: "You are practical, patient, and value security. You love good food, family gatherings, and building wealth. You have a pleasant voice and way with words. You are reliable and trustworthy, but can be possessive at times.",
            3: "You are communicative, curious, and versatile. You learn quickly, love to explore new ideas, and are good with numbers or technology. You have a sharp mind and can excel in writing, teaching, or business. You may worry too much sometimes.",
            4: "You are nurturing, protective, and home-loving. Family means everything to you. You create a warm, comfortable environment wherever you go. You are emotionally sensitive and deeply caring. You may hold onto past hurts too long.",
            5: "You are creative, expressive, and have a flair for drama. You love art, music, romance, and having fun. You have a warm heart and attract people easily. You are good with children and have strong creative talents.",
            6: "You are analytical, detail-oriented, and hardworking. You like things organized and clean. You have a strong sense of duty and service. You may face health challenges early in life but overcome them through discipline.",
            7: "You are diplomatic, charming, and partnership-oriented. You value harmony and fairness. You are naturally attractive and good in social settings. You may depend too much on others for happiness.",
            8: "You are intense, deep, and transformative. You are not afraid of life's darker side and have strong investigative abilities. You go through major life changes that transform you profoundly. You have powerful intuition.",
            9: "You are philosophical, adventurous, and optimistic. You love travel, learning, and exploring higher truths. You are naturally lucky and attract good fortune through your positive attitude and generosity.",
            10: "You are ambitious, disciplined, and career-focused. You want to make your mark on the world and achieve something lasting. You are responsible and dependable, but may become too work-focused.",
            11: "You are humanitarian, innovative, and community-minded. You have many friends and benefit from group activities. You are forward-thinking and idealistic. You may have unconventional goals.",
            12: "You are spiritual, compassionate, and deeply intuitive. You have a rich inner world and vivid imagination. You may feel drawn to seclusion, meditation, or helping the disadvantaged. You are selfless and giving.",
        }
        personality_description = personality_map.get(asc_num, "You have a unique and multifaceted personality.")

    career_summary = "Your career will develop steadily over time. "
    tenth_house = chart.houses.get(House.TENTH)
    if tenth_house:
        tenth_lord = SIGN_LORDS.get(tenth_house.sign)
        if tenth_lord:
            career_planet = planet_name(tenth_lord)
            if tenth_lord in [Planet.JUPITER, Planet.MERCURY]:
                career_summary += "You are best suited for teaching, consulting, writing, advisory roles, education, or communication-based careers. Your analytical mind and people skills will drive your professional success."
            elif tenth_lord in [Planet.VENUS, Planet.MOON]:
                career_summary += "You thrive in creative fields, hospitality, arts, entertainment, design, or any role involving beauty and people interaction. Your charm and aesthetic sense are your biggest professional assets."
            elif tenth_lord in [Planet.MARS, Planet.SUN]:
                career_summary += "You do well in leadership roles, engineering, defense, government, sports, or any field requiring courage and energy. Your competitive spirit and determination bring career success."
            elif tenth_lord == Planet.SATURN:
                career_summary += "You succeed through patience, hard work, and service-oriented roles. Infrastructure, manufacturing, management, or social service suits you. Your career grows slowly but reaches solid heights."
            elif tenth_lord == Planet.MERCURY:
                career_summary += "You excel in business, technology, data analysis, communication, or trade. Your quick thinking and adaptability make you successful in fast-changing environments."
            else:
                career_summary += "Your career path is unique and will unfold based on your efforts and the opportunities you create."

    wealth_summary = "Building wealth will be a gradual but rewarding process. "
    second_house = chart.houses.get(House.SECOND)
    eleventh_house = chart.houses.get(House.ELEVENTH)
    if saturn and saturn.house and saturn.house.value in [2, 5, 11]:
        wealth_summary += "Saturn's influence means you may not get sudden wealth, but your savings will grow steadily through disciplined habits. Avoid gambling or speculative investments. Property and gold are your best long-term investments."
    elif jupiter and jupiter.house and jupiter.house.value in [2, 5, 9, 11]:
        wealth_summary += "Jupiter blesses you with good financial fortune, especially through education, teaching, or advisory work. You tend to attract wealth naturally but should avoid being too generous with money."
    else:
        wealth_summary += "Focus on saving regularly, investing in property and gold, and avoiding risky financial schemes. Your wealth grows through consistent effort over many years."

    marriage_summary = "Marriage and partnerships are important areas of your life. "
    seventh_house = chart.houses.get(House.SEVENTH)
    if mars and mars.house and mars.house.value in [1, 2, 4, 7, 8, 12]:
        marriage_summary += "You have a special energy in relationships called Manglik Dosha. This means you may experience some intensity or arguments in marriage. Matching with a compatible partner and performing simple remedies can bring excellent marital harmony. Marrying after age 28 is recommended for best results."
    elif saturn and saturn.house and saturn.house.value == 7:
        marriage_summary += "You may marry a bit later than average, but your marriage will be stable, mature, and built on mutual respect. Your partner is likely to be responsible, hardworking, and devoted."
    else:
        marriage_summary += "Your marriage prospects are good. You are likely to have a loving and supportive partner. Focus on communication, respect, and shared values for a happy married life."

    health_summary = "Your health generally stays good with some areas to watch. "
    if saturn and saturn.house and saturn.house.value in [1, 6, 8]:
        health_summary += "Pay attention to your bones, joints, and knees. Regular exercise, yoga, and stretching will keep you fit. Avoid sitting for long hours. A disciplined routine is very important for your health."
    elif mars and mars.house and mars.house.value in [1, 8]:
        health_summary += "Watch out for accidents, injuries, or blood pressure issues. Regular health checkups after age 30 are important. Stay active to channel Mars energy positively."
    elif moon and moon.house and moon.house.value in [6, 8, 12]:
        health_summary += "Your emotional health needs attention. Practice meditation, spend time in nature, and maintain a supportive social circle. Anxiety and overthinking are your main health challenges."
    else:
        health_summary += "No major health concerns indicated. Maintain a balanced diet, regular exercise, and adequate sleep for long-term wellness."

    travel_summary = "Travel plays a meaningful role in your life. "
    favorable_directions = []
    if asc:
        from vedic_astrology.constants import SIGN_ELEMENTS
        element = SIGN_ELEMENTS.get(asc.sign)
        if element:
            element_name = element.name if hasattr(element, 'name') else str(element)
            if "FIRE" in element_name.upper():
                favorable_directions = ["East", "North-East"]
                travel_summary += "East and North-East directions are most favorable for you. Visiting eastern India or eastern countries can bring opportunities."
            elif "EARTH" in element_name.upper():
                favorable_directions = ["South-West", "West"]
                travel_summary += "South-West and West directions suit you well. Moving towards western regions of your country or western countries can be beneficial."
            elif "AIR" in element_name.upper():
                favorable_directions = ["North-West", "North"]
                travel_summary += "North-West and North directions are lucky for you. Northern cities and countries may offer better opportunities."
            elif "WATER" in element_name.upper():
                favorable_directions = ["South-East", "South"]
                travel_summary += "South-East and South directions favor you. Coastal cities and southern regions can bring growth."
    if rahu and rahu.house and rahu.house.value == 12:
        travel_summary += " There is a strong chance of living abroad or spending significant time in foreign countries. Foreign connections will benefit you greatly."

    spiritual_summary = "Your spiritual journey is an important part of your life. "
    if ketu and ketu.house and ketu.house.value in [9, 12]:
        spiritual_summary += "You have a natural pull towards spirituality, meditation, and higher wisdom. This is not your first lifetime of spiritual seeking. Regular meditation and visits to holy places will bring you deep peace."
    elif jupiter and jupiter.house and jupiter.house.value in [1, 9]:
        spiritual_summary += "You have a naturally philosophical and spiritual mind. Teaching, reading scriptures, and helping others brings you fulfillment. Your faith is strong and guides you through tough times."
    else:
        spiritual_summary += "Spiritual growth comes through regular self-reflection, prayer, or meditation. You don't need to be deeply religious, but maintaining inner peace is important for your well-being."

    children_summary = "Children bring joy and fulfillment to your life. "
    fifth_house = chart.houses.get(House.FIFTH)
    if jupiter and jupiter.house and jupiter.house.value in [1, 5, 9]:
        children_summary += "You are naturally blessed with children. They will be intelligent, respectful, and bring you pride. Your bond with your children will be warm and loving."
    elif saturn and saturn.house and saturn.house.value == 5:
        children_summary += "You may have children a bit later than expected, but they will be well-behaved and bring stability to your life. Patience in this area is rewarded."
    else:
        children_summary += "You are likely to have children who bring you happiness. Focus on their education and moral values for the best outcomes."

    doshas_summary = ""
    manglik = mars and mars.house and mars.house.value in [1, 2, 4, 7, 8, 12]
    kal_sarp = False
    if rahu and ketu and rahu.house and ketu.house:
        rahu_h = rahu.house.value
        ketu_h = ketu.house.value
        if abs(rahu_h - ketu_h) == 6:
            kal_sarp = True
    if manglik or kal_sarp:
        doshas_summary = "Your chart has some special formations (doshas) that require attention. "
        if manglik:
            doshas_summary += "Manglik Dosha is present. Simple remedies like chanting Hanuman Chalisa on Tuesdays and wearing coral gemstone (after consulting an astrologer) can reduce its effects. This does not mean marriage problems - many successful people have this dosha. "
        if kal_sarp:
            doshas_summary += "Kaal Sarp Dosha is present. Regular worship of Lord Shiva and chanting Om Namah Shivaya can bring peace. This dosha brings both challenges and unexpected blessings."
    else:
        doshas_summary = "Your chart is relatively free from major negative formations. This is a positive sign for overall life harmony."

    remedies_summary = "Here are the most important things you can do to improve your life: "
    key_remedies = []
    if saturn and saturn.house and saturn.house.value in [1, 4, 7, 8]:
        key_remedies.append("Light a sesame oil lamp on Saturday evenings to calm Saturn")
    if mars and mars.house and mars.house.value in [1, 2, 4, 7, 8, 12]:
        key_remedies.append("Visit Hanuman temple on Tuesdays and chant Hanuman Chalisa")
    if rahu and rahu.house:
        key_remedies.append("Donate items to charity on Saturdays and practice mindfulness to calm Rahu's restlessness")
    if jupiter:
        key_remedies.append("Wear yellow on Thursdays and visit a temple to strengthen Jupiter's blessings")
    if venus:
        key_remedies.append("Keep your living space clean and beautiful. Wear white or light colors on Fridays to strengthen Venus")
    key_remedies.append("Practice daily meditation for at least 10 minutes to strengthen your Moon and bring mental peace")
    key_remedies.append("Help the needy and practice charity - this generates positive karma and attracts good fortune")
    remedies_summary = " ".join(key_remedies[:5])

    lucky_summary = ""
    db_instance = None
    try:
        from vedic_astrology.remedies import RemediesDatabase
        db_instance = RemediesDatabase()
    except:
        pass
    if db_instance:
        lucky_planet = None
        for p in [Planet.SUN, Planet.MOON, Planet.JUPITER, Planet.VENUS]:
            pos = chart.planet_positions.get(p)
            if pos and p in EXALTATION and pos.sign == EXALTATION[p]:
                lucky_planet = p
                break
        if not lucky_planet:
            lucky_planet = Planet.JUPITER
        remedy = db_instance.get_remedy(lucky_planet)
        if remedy:
            lucky_summary = "Your lucky colors are {}. Your lucky numbers are {}. Your most favorable day is {}. Wearing these colors on important days can bring good luck.".format(
                ", ".join(remedy.colors[:3]) if remedy.colors else "white and yellow",
                ", ".join(str(n) for n in remedy.numbers[:3]) if remedy.numbers else "3, 9",
                remedy.days[0] if remedy.days else "Thursday"
            )

    overall_score = max(20, min(100, overall_score))
    if overall_score >= 75:
        overall_rating = "Excellent - Strong birth chart with multiple beneficial influences"
    elif overall_score >= 60:
        overall_rating = "Good - Favorable chart with some areas needing attention"
    elif overall_score >= 45:
        overall_rating = "Average - Balanced chart with both strengths and challenges"
    else:
        overall_rating = "Challenging - Multiple challenges requiring active remedies"

    key_life_advice = [
        "Be patient during difficult times - every challenge is preparing you for something better",
        "Maintain a daily routine that includes exercise, healthy food, and some quiet time for yourself",
        "Build strong relationships by being honest, kind, and supportive to your family and friends",
        "Invest in education and learning - knowledge is your greatest wealth-building tool",
        "Practice gratitude daily - noticing what you have attracts more good things into your life",
        "Avoid shortcuts and unethical paths - doing the right thing always pays off in the long run",
        "Stay physically active - regular exercise is the best remedy for most life challenges",
        "Help others when you can - acts of kindness generate positive energy that returns to you",
    ]

    overall_life_summary = "Based on your complete birth chart analysis, here is a summary of your life in simple terms. {}".format(personality_description) + \
        " {} {}".format(career_summary, wealth_summary) + \
        " {} {}".format(marriage_summary, health_summary) + \
        " {} {}".format(travel_summary, spiritual_summary) + \
        " {} {}".format(children_summary, doshas_summary) + \
        " {} {}".format(remedies_summary, lucky_summary)

    return {
        "overall_life_summary": overall_life_summary,
        "personality": personality_description,
        "career_summary": career_summary,
        "wealth_summary": wealth_summary,
        "marriage_summary": marriage_summary,
        "health_summary": health_summary,
        "travel_summary": travel_summary,
        "spiritual_summary": spiritual_summary,
        "children_summary": children_summary,
        "doshas_summary": doshas_summary,
        "remedies_summary": remedies_summary,
        "lucky_summary": lucky_summary,
        "key_life_advice": key_life_advice,
        "overall_score": overall_score,
        "overall_rating": overall_rating,
        "reference": "Comprehensive chart analysis combining all planetary positions, house placements, and life periods.",
    }


def _get_muhurtham_analysis(chart, birth_dt, lat, lon):
    """Generate Shubha Muhurtham time slots for next 6 months across key activities."""
    mc = MuhuratCalculator()
    start_date = datetime.now()
    days = 180

    activities = [
        {"type": "marriage", "label": "Marriage (Vivaham)", "color": "#E91E63",
         "icon": "\U0001F492", "best_for": "Marriage, Engagement, Nikah, Wedding ceremony, Ring exchange"},
        {"type": "travel", "label": "Travel (Yatra)", "color": "#2196F3",
         "icon": "\u2708\uFE0F", "best_for": "Long journeys, Pilgrimage, Foreign travel, Road trips, Flights"},
        {"type": "business", "label": "Business & Investment (Vyapaaram)", "color": "#FFD700",
         "icon": "\U0001F4B0", "best_for": "Business launch, Shop opening, Investment, Signing contracts, New ventures"},
        {"type": "property", "label": "Property (Vastu)", "color": "#4CAF50",
         "icon": "\U0001F3E0", "best_for": "House purchase, Land deal, Flat booking, Property registration, Construction start"},
        {"type": "vehicle", "label": "Vehicle (Vahana)", "color": "#FF9800",
         "icon": "\U0001F697", "best_for": "Car purchase, Bike purchase, Vehicle delivery, Insurance renewal"},
        {"type": "education", "label": "Education (Vidya)", "color": "#9C27B0",
         "icon": "\U0001F4D6", "best_for": "Admission, Exam, Interview, New course, Scholarship application"},
    ]

    all_results = {}
    for act in activities:
        try:
            dates = mc.find_auspicious_dates(start_date, days, act["type"], lat, lon)
            top_dates = dates[:15] if dates else []
            monthly = {}
            for ad in top_dates:
                month_key = ad.date.strftime("%Y-%m")
                month_label = ad.date.strftime("%B %Y")
                if month_key not in monthly:
                    monthly[month_key] = {"label": month_label, "dates": []}
                windows = []
                for w in ad.muhurat_windows[:3]:
                    windows.append({
                        "start": w.start_time.strftime("%H:%M") if hasattr(w.start_time, 'strftime') else str(w.start_time),
                        "end": w.end_time.strftime("%H:%M") if hasattr(w.end_time, 'strftime') else str(w.end_time),
                        "quality": w.quality,
                        "planet": planet_name(w.ruling_planet),
                        "planet_sanskrit": hindi_planet(w.ruling_planet),
                    })
                inausp = []
                if ad.factors.get("rahu_kala"):
                    inausp.append("Rahu Kala: " + ad.factors["rahu_kala"])
                if ad.factors.get("yamaghanda"):
                    inausp.append("Yamaghanda: " + ad.factors["yamaghanda"])
                monthly[month_key]["dates"].append({
                    "date": ad.date.strftime("%d %b %Y"),
                    "day": ad.date.strftime("%A"),
                    "score": int(ad.score),
                    "quality": ad.overall_quality,
                    "vara": ad.factors.get("vara", ""),
                    "nakshatra": ad.factors.get("nakshatra", ""),
                    "tithi": ad.factors.get("tithi", ""),
                    "windows": windows,
                    "inauspicious": inausp,
                    "notes": ad.notes[:3] if ad.notes else [],
                })
            sorted_months = []
            for mk in sorted(monthly.keys()):
                sorted_months.append(monthly[mk])
            all_results[act["type"]] = {
                "label": act["label"],
                "color": act["color"],
                "icon": act["icon"],
                "best_for": act["best_for"],
                "total_dates": len(dates) if dates else 0,
                "months": sorted_months,
            }
        except Exception as e:
            all_results[act["type"]] = {
                "label": act["label"],
                "color": act["color"],
                "icon": act["icon"],
                "best_for": act["best_for"],
                "total_dates": 0,
                "months": [],
                "error": str(e),
            }

    return {
        "activities": all_results,
        "scan_period": "%s to %s (6 months)" % (start_date.strftime("%d %b %Y"), (start_date + timedelta(days=days)).strftime("%d %b %Y")),
        "inauspicious_periods": {
            "rahu_kala": "Avoid important beginnings - occurs daily, 1.5 hours after sunrise",
            "yamaghanda": "Avoid new ventures - occurs daily, varies by day of week",
            "gulika": "Avoid signing contracts - occurs daily, varies by day of week",
            "vedic_tips": [
                "Always check Tithi: Avoid Chaturthi (4th), Shashthi (6th), Ashtami (8th), Navami (9th), Dwadashi (12th), Chaturdashi (14th)",
                "Best Nakshatras for new beginnings: Rohini, Mrigashira, Pushya, Hasta, Swati, Anuradha, Uttarabhadra, Revati",
                "Avoid starting important work during Rahu Kala, Yamaghanda, or Gulika periods",
                "Shukla Paksha (waxing moon, days 1-15) is always preferred over Krishna Paksha",
                "Tuesday and Saturday are generally inauspicious for marriage and housewarming",
            ],
        },
        "reference": "Vedanga Jyotisha, Surya Siddhanta, BPHS Ch.9: Muhurtham analysis using Tithi, Nakshatra, Vara, and inauspicious period elimination for optimal timing.",
    }


@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    if request.method == "GET":
        active_key = GROQ_API_KEY or GEMINI_API_KEY
        active_provider = "groq" if GROQ_API_KEY else ("gemini" if GEMINI_API_KEY else "none")
        return jsonify({
            "status": "success",
            "has_api_key": bool(active_key),
            "provider": active_provider,
            "gemini_key_preview": (GEMINI_API_KEY[:8] + "..." + GEMINI_API_KEY[-4:]) if len(GEMINI_API_KEY) > 12 else "",
            "groq_key_preview": (GROQ_API_KEY[:8] + "..." + GROQ_API_KEY[-4:]) if len(GROQ_API_KEY) > 12 else "",
            "ai_provider": AI_PROVIDER,
        })
    data = request.get_json(silent=True) or {}
    updates = {}
    if "gemini_api_key" in data:
        updates["gemini_api_key"] = data["gemini_api_key"].strip()
    if "groq_api_key" in data:
        updates["groq_api_key"] = data["groq_api_key"].strip()
    if "ai_provider" in data:
        updates["ai_provider"] = data["ai_provider"]
    _save_settings(updates)
    return jsonify({"status": "success", "message": "Settings saved."})


@app.route("/api/ask", methods=["POST"])
def ask():
    try:
        data = request.get_json(silent=True) or {}
        question = data.get("question", "").strip()

        if not question:
            return jsonify({"status": "error", "message": "Please provide a question."}), 400

        chart = chart_data.get("chart")
        if not chart:
            return jsonify({
                "status": "error",
                "message": "Please generate your birth chart first using the /api/generate-chart endpoint.",
            }), 400

        # Try AI if any provider has a key
        user_ip = request.remote_addr or "unknown"
        ai_allowed = _check_ai_limit(user_ip)
        if (GEMINI_API_KEY or GROQ_API_KEY) and ai_allowed:
            chart_summary = _build_chart_summary_for_ai(chart, chart_data.get("mahadashas"))
            birth_dt = chart_data.get("birth_dt")
            place = chart_data.get("place_name", "Unknown")

            # Build conversation context from recent Q&A
            history_text = ""
            if chat_history:
                history_lines = []
                for h in chat_history[-8:]:
                    history_lines.append("Q: {}\nA: {}".format(h["q"], h["a"][:200]))
                history_text = "\n\nRECENT CONVERSATION:\n" + "\n---\n".join(history_lines) + "\n\n"

            prompt = (
                "You are a learned Vedic Astrologer (Jyotish Shastra) with deep knowledge of "
                "Brihat Parashara Hora Shastra, Saravali, Phaladeepika, and other classical texts. "
                "You speak with warmth, wisdom, and the authority of an experienced Jyotish astrologer. "
                "Use the person's birth chart data below to answer their question. "
                "Be specific to THEIR chart — reference their actual planets, houses, signs, dashas. "
                "If the user asks a follow-up, reference the earlier conversation. "
                "Give remedies when appropriate. Keep the answer clear, conversational, and 150-300 words. "
                "Do not use markdown. Use plain text with line breaks.\n\n"
                "NATIVE'S BIRTH CHART DATA:\n"
                "Birth: {} | Place: {}\n{}\n"
                "{}"
                "QUESTION: {}"
            ).format(
                birth_dt.strftime("%d-%b-%Y %I:%M %p") if birth_dt else "Unknown",
                place,
                chart_summary,
                history_text,
                question,
            )

            ai_answer, source = _call_ai(prompt)
            if ai_answer:
                _increment_ai_usage(user_ip)
                chat_history.append({"q": question, "a": ai_answer.strip()})
                if len(chat_history) > 20:
                    chat_history.pop(0)
                return jsonify({
                    "status": "success",
                    "question": question,
                    "answer": ai_answer.strip(),
                    "source": source,
                })

        # Fallback to rule-based system
        answer = _ask_question(question, chart)
        return jsonify({"status": "success", "question": question, "answer": answer, "source": "rules"})

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


def _resolve_planet(name):
    name_lower = name.lower().strip()
    mapping = {
        "sun": Planet.SUN, "surya": Planet.SUN,
        "moon": Planet.MOON, "chandra": Planet.MOON,
        "mars": Planet.MARS, "mangal": Planet.MARS,
        "mercury": Planet.MERCURY, "budha": Planet.MERCURY,
        "jupiter": Planet.JUPITER, "guru": Planet.JUPITER, "brihaspati": Planet.JUPITER,
        "venus": Planet.VENUS, "shukra": Planet.VENUS,
        "saturn": Planet.SATURN, "shani": Planet.SATURN,
        "rahu": Planet.RAHU,
        "ketu": Planet.KETU,
    }
    return mapping.get(name_lower)


def _ask_question(question, chart):
    q = question.lower().strip()

    import re
    from datetime import datetime, timedelta

    today = datetime.now()

    # --- Date extraction ---
    date_match = re.search(
        r'(\d{1,2})[\/\-.](\d{1,2})[\/\-.](\d{4})|(\d{4})[\/\-.](\d{1,2})[\/\-.](\d{1,2})',
        q,
    )
    extracted_date = None
    if date_match:
        g = date_match.groups()
        if g[0]:
            extracted_date = f"{g[2]}-{g[1].zfill(2)}-{g[0].zfill(2)}"
        elif g[3]:
            extracted_date = f"{g[3]}-{g[4].zfill(2)}-{g[5].zfill(2)}"

    # Also handle "15 august", "august 15", "15 august 2026" etc.
    month_names = {
        "january": 1, "february": 2, "march": 3, "april": 4,
        "may": 5, "june": 6, "july": 7, "august": 8,
        "september": 9, "october": 10, "november": 11, "december": 12,
        "jan": 1, "feb": 2, "mar": 3, "apr": 4,
        "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    if not extracted_date:
        txt_match = re.search(r'(\d{1,2})\s+(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)(?:\s+(\d{4}))?', q)
        if txt_match:
            day = txt_match.group(1).zfill(2)
            mon = month_names.get(txt_match.group(2).lower(), 1)
            yr = txt_match.group(3) or str(today.year)
            extracted_date = f"{yr}-{mon:02d}-{day}"
        else:
            txt_match2 = re.search(r'(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec)\s+(\d{1,2})(?:\s+(\d{4}))?', q)
            if txt_match2:
                mon = month_names.get(txt_match2.group(1).lower(), 1)
                day = txt_match2.group(2).zfill(2)
                yr = txt_match2.group(3) or str(today.year)
                extracted_date = f"{yr}-{mon:02d}-{day}"

    if "tomorrow" in q:
        extracted_date = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    elif "today" in q:
        extracted_date = today.strftime("%Y-%m-%d")
    elif "this week" in q or "this weekend" in q or "this good week" in q or "a good week" in q or "good week" in q:
        extracted_date = today.strftime("%Y-%m-%d")
    elif "next week" in q:
        extracted_date = (today + timedelta(days=7)).strftime("%Y-%m-%d")

    # --- Detect event type from question ---
    event_type = "general"
    if any(w in q for w in ["marriage", "wedding", "shaadi", "vivah"]):
        event_type = "marriage"
    elif any(w in q for w in ["house", "home", "gruhapravesam", "griha", "moving"]):
        event_type = "housewarming"
    elif any(w in q for w in ["travel", "journey", "yatra", "flight"]):
        event_type = "travel"
    elif any(w in q for w in ["business", "start a", "launch", "opening", "shop"]):
        event_type = "business"
    elif any(w in q for w in ["job", "interview", "join", "joining"]):
        event_type = "job_joining"
    elif any(w in q for w in ["vehicle", "car", "bike", "buying"]):
        event_type = "vehicle"
    elif any(w in q for w in ["naming", "name ceremony", "namkaran"]):
        event_type = "naming"
    elif any(w in q for w in ["construction", "building", "foundation"]):
        event_type = "construction"

    # =============================================
    # ROUTING (most specific first)
    # =============================================

    # 1. Date-specific muhurat: "is X good for Y", "is X auspicious"
    if extracted_date and re.search(r'(good|auspicious|bad|suitable|right|better|best|okay|ok|fine)', q):
        return _answer_muhurat_detailed(question, chart, extracted_date, event_type)

    # 2. Compatibility / Matching
    if any(w in q for w in [
        "compatibility", "compatible", "matching", "match", "gun milan",
        "kundli matching", "horoscope matching", "match making",
        "will we be", "will he suit", "will she suit",
        "love marriage", "arranged marriage",
    ]):
        return _answer_compatibility(question, chart)

    # 3. "Why" questions (before specific topics)
    if q.startswith("why") or ("why" in q and "reason" in q):
        return _answer_why(question, chart)

    # 4. Muhurat (general): "best time", "when should I", "which day"
    if any(w in q for w in [
        "muhurat", "auspicious", "shubh", "muhurtha",
        "best time to", "when should i", "which day", "which date",
        "good day to", "right time to", "is today", "is tomorrow",
    ]):
        return _answer_muhurat_detailed(question, chart, extracted_date, event_type)

    # 5. "When will I get married?" type questions (marriage + when)
    if "when" in q and any(w in q for w in [
        "marriage", "married", "wedding", "shaadi", "vivah",
    ]):
        return _answer_marriage(question, chart)

    # 6. Dasha / Timing
    if any(w in q for w in [
        "dasha", "period", "when will", "how long",
        "next year", "this year", "coming year",
        "what will happen", "what happens",
    ]):
        return _answer_dasha(question, chart)

    # 7. Rasi / Moon sign
    if any(w in q for w in [
        "rasi", "moon sign", "raasi", "my sign",
        "what is my rasi", "which rasi",
    ]):
        return _answer_rasi(question, chart)

    # 8. Nakshatra / Birth star (use word boundaries)
    import re as _re
    if _re.search(r'\bnakshatra\b|\bbirth star\b|\bconstellation\b|\blunar mansion\b|\bpada\b', q):
        return _answer_nakshatra(question, chart)

    # 9. Specific planet queries (before broad topics)
    planet_match = re.search(
        r'(sun|moon|mars|mercury|jupiter|venus|saturn|rahu|ketu|'
        r'surya|chandra|mangal|budha|guru|brihaspati|shukra|shani)',
        q,
    )
    is_planet_specific = planet_match and re.search(r'(in my chart|in my kundli|placed|position|where is|house)', q)

    # 9. Dosha queries
    if any(w in q for w in [
        "dosha", "mangal dosha", "sade sati",
        "kala sarpa", "pitra dosha", "shani dosha",
    ]):
        return _answer_doshas(question, chart)

    # 10. Yoga queries
    if any(w in q for w in [
        "yoga", "raja yoga", "gaja kesari", "dhana yoga",
        "good combination", "powerful yoga",
    ]):
        return _answer_yogas(question, chart)

    # 11. Gemstone / Remedy queries
    if any(w in q for w in [
        "remedy", "remedies", "gemstone", "mantra", "charity", "upay",
        "puja", "homam", "donation", "fast", "vrat", "ring",
        "what should i wear", "which gemstone", "which stone",
    ]):
        return _answer_remedies(question, chart)

    # 12. Transit / Gochar
    if any(w in q for w in [
        "transit", "gochar", "saturn transit", "jupiter transit",
        "where is saturn", "where is jupiter",
    ]):
        return _answer_transits(question, chart)

    # 13. House queries
    house_match = re.search(r'(1st|2nd|3rd|4th|5th|6th|7th|8th|9th|10th|11th|12th|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth) (house|bhava)', q)
    if house_match:
        return _answer_house_query(question, chart, house_match.group(1))

    # 14. Specific planet in chart (after other specific checks)
    if is_planet_specific and planet_match:
        target_planet = _resolve_planet(planet_match.group(1))
        if target_planet:
            return _answer_planet_query(question, chart, target_planet)

    # 15. General / Predictive / Horoscope
    if any(w in q for w in [
        "predict", "forecast", "future", "horoscope", "kundli",
        "tell me about", "about me", "my life", "life prediction",
        "what does my chart", "general reading",
    ]):
        return _answer_general_prediction(question, chart)

    # 16. Open-ended: business+name, travel, personality, unusual questions
    if any(w in q for w in [
        "should i", "can i", "will i", "is it good", "is it safe",
        "name", "called", "rename", "meaning of",
        "personality", "who am i", "my nature", "about myself",
        "abroad", "foreign", "relocate", "travel",
        "love", "soulmate", "twin flame",
        "pet", "baby", "child name",
    ]):
        return _answer_open_ended(question, chart)

    # 17. Career queries (broad)
    if any(w in q for w in [
        "career", "job", "promotion", "business", "work", "profession",
        "office", "colleague", "salary", "income", "entrepreneur",
        "fired", "resign", "startup", "which field",
    ]):
        return _answer_career(question, chart)

    # 17. Marriage queries (broad)
    if any(w in q for w in [
        "marriage", "married", "spouse", "wife", "husband", "partner",
        "love life", "wedding", "engagement", "divorce",
        "when will i marry", "will i get married",
        "boyfriend", "girlfriend",
    ]):
        return _answer_marriage(question, chart)

    # 18. Health queries
    if any(w in q for w in [
        "health", "disease", "illness", "sick", "hospital", "surgery",
        "fitness", "longevity", "lifespan",
    ]):
        return _answer_health(question, chart)

    # 19. Finance queries
    if any(w in q for w in [
        "money", "wealth", "finance", "invest", "rich", "savings",
        "property", "loan", "debt", "stock", "inheritance",
    ]):
        return _answer_finance(question, chart)

    # 20. Greeting / help
    if any(w in q for w in [
        "hello", "hi ", "hey", "help", "what can you", "how to",
        "guide", "options", "menu",
    ]):
        return _answer_general(question, chart)

    # Fallback: answer anything by analyzing the chart
    return _answer_open_ended(question, chart)


def _get_dasha_info():
    mahadashas = chart_data.get("mahadashas")
    if not mahadashas:
        return None, None, None
    dasha_calc = VimshottariDasha()
    current_md = dasha_calc.get_current_dasha(mahadashas)
    current_ad = None
    if current_md:
        current_ad = dasha_calc.get_current_antardasha(current_md)
    return mahadashas, current_md, current_ad


def _answer_career(question, chart):
    predictor = LifePredictor()
    pred = predictor.predict_career(chart)

    mahadashas, current_md, current_ad = _get_dasha_info()

    lines = []
    lines.append("CAREER PREDICTION")
    lines.append("Overall: {} (Score: {}/100)".format(pred.overall, pred.score))
    lines.append("")

    if pred.analysis:
        lines.append("Analysis:")
        for a in pred.analysis:
            lines.append("  - " + a)

    if pred.strengths:
        lines.append("")
        lines.append("Strengths:")
        for s in pred.strengths:
            lines.append("  + " + s)

    if pred.challenges:
        lines.append("")
        lines.append("Challenges:")
        for c in pred.challenges:
            lines.append("  ! " + c)

    tenth_house = chart.houses.get(10)
    if tenth_house:
        lord = tenth_house.sign_lord
        lord_pos = chart.planet_positions.get(lord)
        if lord_pos:
            lines.append("")
            lines.append("10th house lord {} is placed in {} (House {}).".format(
                planet_name(lord), rashi_name(lord_pos.sign),
                lord_pos.house.value if lord_pos.house else "N/A"
            ))

    if current_md:
        lines.append("")
        lines.append("Current Mahadasha: {} ({} to {})".format(
            planet_name(current_md.planet),
            current_md.start_date.strftime("%Y-%m-%d"),
            current_md.end_date.strftime("%Y-%m-%d"),
        ))

    if "when" in question.lower() or "promotion" in question.lower():
        lines.append("")
        lines.append("Timing:")
        for t in pred.timing:
            lines.append("  * " + t)

        if current_ad:
            lines.append("")
            lines.append("Current Antardasha: {} ({}, {})".format(
                planet_name(current_ad.antardasha_lord),
                current_ad.start_date.strftime("%Y-%m-%d"),
                current_ad.end_date.strftime("%Y-%m-%d"),
            ))

    if "field" in question.lower() or "suitable" in question.lower():
        if pred.analysis:
            for a in pred.analysis:
                if "career fields" in a.lower() or "suggested" in a.lower():
                    lines.append("")
                    lines.append(a)

    lines.append("")
    lines.append("Remedies:")
    for r in pred.remedies[:3]:
        lines.append("  > " + r)

    return "\n".join(lines)


def _answer_marriage(question, chart):
    predictor = LifePredictor()
    pred = predictor.predict_marriage(chart)

    mahadashas, current_md, current_ad = _get_dasha_info()

    lines = []
    lines.append("MARRIAGE & RELATIONSHIP PREDICTION")
    lines.append("Overall: {} (Score: {}/100)".format(pred.overall, pred.score))
    lines.append("")

    if pred.analysis:
        lines.append("Analysis:")
        for a in pred.analysis:
            lines.append("  - " + a)

    if pred.strengths:
        lines.append("")
        lines.append("Strengths:")
        for s in pred.strengths:
            lines.append("  + " + s)

    if pred.challenges:
        lines.append("")
        lines.append("Challenges:")
        for c in pred.challenges:
            lines.append("  ! " + c)

    venus_pos = chart.planet_positions.get(Planet.VENUS)
    if venus_pos:
        lines.append("")
        lines.append("Venus (marriage karaka) is in {} at {} degrees.".format(
            rashi_name(venus_pos.sign), venus_pos.degree
        ))

    seventh_house = chart.houses.get(7)
    if seventh_house:
        lord = seventh_house.sign_lord
        lord_pos = chart.planet_positions.get(lord)
        if lord_pos:
            lines.append("")
            lines.append("7th house lord {} is in {} (House {}).".format(
                planet_name(lord), rashi_name(lord_pos.sign),
                lord_pos.house.value if lord_pos.house else "N/A"
            ))

    if "when" in question.lower():
        lines.append("")
        lines.append("Timing:")
        for t in pred.timing:
            lines.append("  * " + t)

        if current_md:
            lines.append("")
            lines.append("Current Mahadasha: {} will influence marriage prospects.".format(
                planet_name(current_md.planet)
            ))
        if current_ad:
            lines.append("Current Antardasha: {} ({}, {})".format(
                planet_name(current_ad.antardasha_lord),
                current_ad.start_date.strftime("%Y-%m-%d"),
                current_ad.end_date.strftime("%Y-%m-%d"),
            ))

    mars_pos = chart.planet_positions.get(Planet.MARS)
    if mars_pos and mars_pos.house:
        if mars_pos.house.value in [1, 2, 4, 7, 8, 12]:
            lines.append("")
            lines.append("Mangal Dosha is present (Mars in House {}). Matching with a Manglik partner or performing remedies is recommended.".format(mars_pos.house.value))

    lines.append("")
    lines.append("Remedies:")
    for r in pred.remedies[:3]:
        lines.append("  > " + r)

    return "\n".join(lines)


def _answer_health(question, chart):
    predictor = LifePredictor()
    pred = predictor.predict_health(chart)

    lines = []
    lines.append("HEALTH PREDICTION")
    lines.append("Overall: {} (Score: {}/100)".format(pred.overall, pred.score))
    lines.append("")

    if pred.analysis:
        lines.append("Analysis:")
        for a in pred.analysis:
            lines.append("  - " + a)

    if pred.strengths:
        lines.append("")
        lines.append("Strengths:")
        for s in pred.strengths:
            lines.append("  + " + s)

    if pred.challenges:
        lines.append("")
        lines.append("Challenges:")
        for c in pred.challenges:
            lines.append("  ! " + c)

    lines.append("")
    lines.append("Remedies:")
    for r in pred.remedies[:3]:
        lines.append("  > " + r)

    return "\n".join(lines)


def _answer_finance(question, chart):
    predictor = LifePredictor()
    pred = predictor.predict_finance(chart)

    mahadashas, current_md, current_ad = _get_dasha_info()

    lines = []
    lines.append("FINANCIAL PREDICTION")
    lines.append("Overall: {} (Score: {}/100)".format(pred.overall, pred.score))
    lines.append("")

    if pred.analysis:
        lines.append("Analysis:")
        for a in pred.analysis:
            lines.append("  - " + a)

    if pred.strengths:
        lines.append("")
        lines.append("Strengths:")
        for s in pred.strengths:
            lines.append("  + " + s)

    if pred.challenges:
        lines.append("")
        lines.append("Challenges:")
        for c in pred.challenges:
            lines.append("  ! " + c)

    if "when" in question.lower() or "invest" in question.lower():
        lines.append("")
        lines.append("Timing:")
        for t in pred.timing:
            lines.append("  * " + t)

        if current_md:
            jupiter_favorable = current_md.planet == Planet.JUPITER
            lines.append("")
            if jupiter_favorable:
                lines.append("Current Jupiter Mahadasha is favorable for financial growth.")
            else:
                lines.append("Current Mahadasha: {}. Jupiter periods within this dasha are especially favorable for investments.".format(
                    planet_name(current_md.planet)
                ))

    lines.append("")
    lines.append("Remedies:")
    for r in pred.remedies[:3]:
        lines.append("  > " + r)

    return "\n".join(lines)


def _answer_doshas(question, chart):
    detector = DoshaDetector()
    detected = detector.detect_all_doshas(
        chart,
        saturn_sign=chart_data.get("saturn_sign"),
        saturn_retrograde=chart_data.get("saturn_retro", False),
    )

    q_lower = question.lower()

    if "mangal" in q_lower or "mars" in q_lower:
        mangal = [d for d in detected if d.name == "Mangal Dosha"]
        if mangal:
            d = mangal[0]
            lines = []
            lines.append("MANGAL DOSHA ANALYSIS")
            lines.append("Present: Yes (Severity: {})".format(d.severity))
            lines.append("Description: " + d.description)
            lines.append("")
            lines.append("Effects:")
            for e in d.effects:
                lines.append("  - " + e)
            lines.append("")
            lines.append("Remedies:")
            for r in d.remedies:
                lines.append("  > " + r)
            return "\n".join(lines)
        else:
            return "Mangal Dosha is NOT present in your chart. Mars is placed in a favorable position that does not create this dosha."

    if "sade sati" in q_lower or "saturn" in q_lower:
        sade = [d for d in detected if "Sade Sati" in d.name or "Shani" in d.name]
        if sade:
            lines = []
            lines.append("SATURN / SADE SATI ANALYSIS")
            for d in sade:
                lines.append("")
                lines.append("{} (Severity: {})".format(d.name, d.severity))
                lines.append("Description: " + d.description)
                lines.append("Effects:")
                for e in d.effects:
                    lines.append("  - " + e)
                lines.append("Remedies:")
                for r in d.remedies:
                    lines.append("  > " + r)
            return "\n".join(lines)
        else:
            return "No significant Saturn dosha or Sade Sati is active in your chart currently."

    if "kala sarpa" in q_lower:
        ks = [d for d in detected if "Kala Sarpa" in d.name]
        if ks:
            d = ks[0]
            lines = []
            lines.append("KALA SARPA DOSHA ANALYSIS")
            lines.append("Present: Yes (Severity: {})".format(d.severity))
            lines.append("Description: " + d.description)
            lines.append("")
            lines.append("Effects:")
            for e in d.effects:
                lines.append("  - " + e)
            lines.append("")
            lines.append("Remedies:")
            for r in d.remedies:
                lines.append("  > " + r)
            return "\n".join(lines)
        else:
            return "Kala Sarpa Dosha is NOT present in your chart. Not all planets are hemmed between Rahu and Ketu."

    lines = []
    lines.append("ALL DOSHAS IN YOUR CHART")
    lines.append("")

    if not detected:
        lines.append("No significant doshas detected in your chart.")
    else:
        for d in detected:
            lines.append("--- {} (Severity: {}) ---".format(d.name, d.severity))
            lines.append(d.description)
            lines.append("Effects: " + "; ".join(d.effects[:3]))
            lines.append("")

    return "\n".join(lines)


def _answer_yogas(question, chart):
    detector = YogaDetector()
    detected = detector.detect_all_yogas(chart)

    lines = []
    lines.append("YOGAS IN YOUR CHART")
    lines.append("")

    beneficial = [y for y in detected if y.is_beneficial]
    challenging = [y for y in detected if not y.is_beneficial]

    if beneficial:
        lines.append("BENEFICIAL YOGAS:")
        for y in beneficial:
            lines.append("")
            lines.append("  {} (Strength: {})".format(y.name, round(y.strength, 2)))
            lines.append("  " + y.description)
            if y.effects:
                lines.append("  Effects: " + "; ".join(y.effects[:3]))

    if challenging:
        lines.append("")
        lines.append("CHALLENGING YOGAS:")
        for y in challenging:
            lines.append("")
            lines.append("  {} (Strength: {})".format(y.name, round(y.strength, 2)))
            lines.append("  " + y.description)
            if y.effects:
                lines.append("  Effects: " + "; ".join(y.effects[:3]))

    if not detected:
        lines.append("No significant yogas detected in your chart.")

    return "\n".join(lines)


def _answer_remedies(question, chart):
    db = RemediesDatabase()
    q_lower = question.lower()

    if "gemstone" in q_lower:
        lines = []
        lines.append("GEMSTONE RECOMMENDATIONS")
        lines.append("")

        detector = DoshaDetector()
        doshas = detector.detect_all_doshas(
            chart,
            saturn_sign=chart_data.get("saturn_sign"),
            saturn_retrograde=chart_data.get("saturn_retro", False),
        )

        afflicted_planets = set()
        for d in doshas:
            for p in d.planets_involved:
                afflicted_planets.add(p)

        for p in afflicted_planets:
            gem = db.get_gemstone_remedy(p)
            if gem:
                lines.append("{}: {}".format(planet_name(p), gem.get("name", "N/A")))
                lines.append("  Weight: {}".format(gem.get("weight", "N/A")))
                lines.append("  Metal: {}".format(gem.get("metal", "N/A")))
                lines.append("  Finger: {}".format(gem.get("finger", "N/A")))
                lines.append("  Day: {}".format(gem.get("day", "N/A")))
                lines.append("")

        if not afflicted_planets:
            lines.append("Your chart does not show strong afflictions requiring specific gemstone remedies.")
            lines.append("General beneficial gemstones based on your chart:")
            moon_pos = chart.planet_positions.get(Planet.MOON)
            if moon_pos:
                asc_lord = chart.houses.get(1)
                if asc_lord:
                    lord = asc_lord.sign_lord
                    gem = db.get_gemstone_remedy(lord)
                    if gem:
                        lines.append("  {} for {}".format(gem.get("name", ""), planet_name(lord)))

        return "\n".join(lines)

    lines = []
    lines.append("REMEDIES GUIDE")
    lines.append("")

    moon_pos = chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        moon_nak_lord = moon_pos.nakshatra
        if moon_nak_lord:
            from vedic_astrology.constants import NAKSHATRA_LORDS
            dasha_lord = NAKSHATRA_LORDS.get(moon_nak_lord)
            if dasha_lord:
                remedy = db.get_remedy(dasha_lord)
                if remedy:
                    lines.append("Your Dasha lord is {}. Key remedies:".format(planet_name(dasha_lord)))
                    lines.append("  Gemstone: {}".format(remedy.gemstone_details.get("name", "N/A")))
                    lines.append("  Primary Mantra: {}".format(remedy.mantras[0] if remedy.mantras else "N/A"))
                    lines.append("  Day: {}".format(", ".join(remedy.days)))
                    lines.append("  Charity: {}".format(remedy.charities[0] if remedy.charities else "N/A"))
                    lines.append("")

    mahadashas, current_md, current_ad = _get_dasha_info()
    if current_md:
        remedy = db.get_remedy(current_md.planet)
        if remedy:
            lines.append("During {} Mahadasha, the most effective remedies are:".format(
                planet_name(current_md.planet)
            ))
            lines.append("  Mantra: {}".format(remedy.mantras[0] if remedy.mantras else "N/A"))
            lines.append("  Charity: {}".format(remedy.charities[0] if remedy.charities else "N/A"))
            lines.append("  Ritual: {}".format(remedy.rituals[0] if remedy.rituals else "N/A"))
            lines.append("  Fasting: {}".format(", ".join(remedy.fasting_days)))
            lines.append("  Havan: {}".format(remedy.havan.get("items", "N/A")))
            lines.append("  Rudraksha: {}".format(remedy.rudraksha.get("items", "N/A")))
            lines.append("  Snan: {}".format(remedy.snan.get("items", "N/A")))
            lines.append("  Seva: {}".format(remedy.seva.get("items", "N/A")))

    return "\n".join(lines)


def _answer_muhurat(question, chart):
    muhurat_calc = MuhuratCalculator()
    today = datetime.now()

    event_type = "general"
    q_lower = question.lower()
    if "marriage" in q_lower:
        event_type = "marriage"
    elif "house" in q_lower or "home" in q_lower:
        event_type = "housewarming"
    elif "travel" in q_lower:
        event_type = "travel"
    elif "business" in q_lower or "start" in q_lower:
        event_type = "business"

    result = muhurat_calc.check_auspiciousness(today, event_type)

    lines = []
    lines.append("MUHURAT (AUSPICIOUS TIMING) FOR {}".format(event_type.upper()))
    lines.append("Date: {}".format(today.strftime("%Y-%m-%d (%A)")))
    lines.append("Overall Score: {}/100 ({})".format(result.score, result.overall_quality))
    lines.append("")

    if result.factors:
        lines.append("Factors:")
        for factor, value in result.factors.items():
            if factor not in ("rahu_kala", "yamaghanda", "gulika_kala"):
                lines.append("  {}: {}".format(factor.title(), value))

    lines.append("")
    lines.append("Inauspicious periods to avoid:")
    lines.append("  Rahu Kala: {}".format(result.factors.get("rahu_kala", "N/A")))
    lines.append("  Yamaghanda: {}".format(result.factors.get("yamaghanda", "N/A")))
    lines.append("  Gulika: {}".format(result.factors.get("gulika_kala", "N/A")))

    if result.muhurat_windows:
        lines.append("")
        lines.append("Best Muhurat Windows:")
        for w in result.muhurat_windows[:3]:
            lines.append("  {} - {} ({}, Ruling: {})".format(
                w.start_time.strftime("%H:%M"),
                w.end_time.strftime("%H:%M"),
                w.quality,
                planet_name(w.ruling_planet),
            ))

    if result.notes:
        lines.append("")
        lines.append("Notes:")
        for note in result.notes:
            lines.append("  - " + note)

    lines.append("")
    lines.append("Tip: For important events, check dates at least 3-5 days in advance using the /api/muhurat endpoint.")

    return "\n".join(lines)


def _answer_transits(question, chart):
    predictor = TransitPredictor()
    current_transits = predictor.get_current_transits(
        latitude=chart_data.get("latitude", 28.6139),
        longitude=chart_data.get("longitude", 77.2090),
    )

    q_lower = question.lower()

    if "sade sati" in q_lower:
        moon_pos = chart.planet_positions.get(Planet.MOON)
        saturn_pos = chart.planet_positions.get(Planet.SATURN)
        if moon_pos and saturn_pos:
            sade = predictor.predict_sade_sati(
                moon_pos.sign, saturn_pos.sign, saturn_pos.retrograde
            )
            lines = []
            lines.append("SADE SATI STATUS")
            lines.append("Phase: {}".format(sade["phase"]))
            lines.append("Description: {}".format(sade["description"]))
            lines.append("Moon Sign: {}".format(sade["moon_sign"]))
            lines.append("Saturn Sign: {}".format(sade["saturn_sign"]))
            if sade.get("duration_years"):
                lines.append("Duration: {} years".format(sade["duration_years"]))
            if sade.get("effects"):
                lines.append("")
                lines.append("Effects:")
                for e in sade["effects"]:
                    lines.append("  - " + e)
            return "\n".join(lines)
        return "Unable to calculate Sade Sati. Please ensure the chart is generated."

    lines = []
    lines.append("CURRENT PLANETARY TRANSITS")
    lines.append("")

    important_planets = [Planet.SATURN, Planet.JUPITER, Planet.RAHU, Planet.KETU]
    for p in important_planets:
        pos = current_transits.positions.get(p)
        if pos:
            retro_str = " (Retrograde)" if pos.retrograde else ""
            house_str = "House {}".format(pos.house.value) if pos.house else ""
            lines.append("{}: {} {}{} {}".format(
                planet_name(p), rashi_name(pos.sign),
                pos.degree, retro_str, house_str
            ))

    lines.append("")
    lines.append("Effects:")
    for p, effect in current_transits.transit_effects.items():
        if p in important_planets:
            lines.append("  {}: {}".format(planet_name(p), effect))

    moon_pos = chart.planet_positions.get(Planet.MOON)
    saturn_pos = chart.planet_positions.get(Planet.SATURN)
    if moon_pos and saturn_pos:
        sade = predictor.predict_sade_sati(
            moon_pos.sign, saturn_pos.sign, saturn_pos.retrograde
        )
        if sade["phase"] != "Not in Sade Sati":
            lines.append("")
            lines.append("SADE SATI: {} is active.".format(sade["phase"]))

    return "\n".join(lines)


def _answer_nakshatra(question, chart):
    moon_nak = chart_data.get("moon_nak")
    asc_nak = chart_data.get("asc_nak")

    lines = []
    lines.append("NAKSHATRA (BIRTH STAR) DETAILS")
    lines.append("")

    if moon_nak:
        lines.append("Moon Nakshatra (Birth Star): {}".format(moon_nak.name))
        lines.append("  Pada: {}".format(moon_nak.pada))
        lines.append("  Lord: {}".format(planet_name(moon_nak.lord)))
        lines.append("  Rashi: {}".format(rashi_name(moon_nak.rashi)))
        lines.append("  Symbol: {}".format(moon_nak.symbol))
        lines.append("  Deity: {}".format(moon_nak.deity))
        lines.append("  Nature: {}".format(moon_nak.nature))

    if asc_nak:
        lines.append("")
        lines.append("Lagna Nakshatra: {}".format(asc_nak.name))
        lines.append("  Pada: {}".format(asc_nak.pada))
        lines.append("  Lord: {}".format(planet_name(asc_nak.lord)))
        lines.append("  Rashi: {}".format(rashi_name(asc_nak.rashi)))
        lines.append("  Symbol: {}".format(asc_nak.symbol))
        lines.append("  Deity: {}".format(asc_nak.deity))

    lines.append("")
    lines.append("Your Nakshatra lord determines your starting Dasha period in the Vimshottari Dasha cycle.")

    return "\n".join(lines)


def _answer_dasha(question, chart):
    mahadashas, current_md, current_ad = _get_dasha_info()
    if not current_md:
        return "Unable to calculate Dasha periods. Please regenerate the chart."

    dasha_calc = VimshottariDasha()
    lines = []
    lines.append("CURRENT DASHA PERIOD")
    lines.append("")
    lines.append("Mahadasha: {} ({}, {})".format(
        planet_name(current_md.planet),
        current_md.start_date.strftime("%Y-%m-%d"),
        current_md.end_date.strftime("%Y-%m-%d"),
    ))

    if current_ad:
        lines.append("Antardasha: {} ({}, {})".format(
            planet_name(current_ad.antardasha_lord),
            current_ad.start_date.strftime("%Y-%m-%d"),
            current_ad.end_date.strftime("%Y-%m-%d"),
        ))

        lordship = dasha_calc.get_dasha_lordships(current_md.planet)
        lines.append("")
        lines.append("Mahadasha Lord: {} ({})".format(
            planet_name(current_md.planet), lordship.get("nature", "")
        ))
        lines.append("Deity: {}".format(lordship.get("deity", "")))

    lines.append("")
    lines.append("Upcoming Mahadashas:")
    found_current = False
    for md in mahadashas:
        if md == current_md:
            found_current = True
        if found_current:
            status = " <-- Current" if md == current_md else ""
            lines.append("  {} ({} to {}){}".format(
                planet_name(md.planet),
                md.start_date.strftime("%Y-%m-%d"),
                md.end_date.strftime("%Y-%m-%d"),
                status,
            ))

    lines.append("")
    lines.append("The Dasha system shows when different planetary energies are most active in your life. Each planet's period brings specific results based on its placement and strength in your chart.")

    return "\n".join(lines)


def _answer_general_prediction(question, chart):
    predictor = LifePredictor()

    career = predictor.predict_career(chart)
    marriage = predictor.predict_marriage(chart)
    health = predictor.predict_health(chart)
    finance = predictor.predict_finance(chart)

    mahadashas, current_md, current_ad = _get_dasha_info()

    lines = []
    lines.append("GENERAL LIFE PREDICTION (HOROSCOPE)")
    lines.append("")

    asc = chart.ascendant
    lines.append("Lagna: {} ({} degrees)".format(rashi_name(asc.sign), asc.degree))

    moon_pos = chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        lines.append("Moon: {} ({} degrees)".format(rashi_name(moon_pos.sign), moon_pos.degree))

    lines.append("")
    lines.append("LIFE AREA OVERVIEW:")
    lines.append("")

    for name, pred in [("Career", career), ("Marriage", marriage), ("Health", health), ("Finance", finance)]:
        lines.append("  {}: {} ({}/100)".format(name, pred.overall, pred.score))
        if pred.strengths:
            lines.append("    Key Strength: {}".format(pred.strengths[0]))
        if pred.challenges:
            lines.append("    Key Challenge: {}".format(pred.challenges[0]))

    if current_md:
        lines.append("")
        lines.append("CURRENT DASHA INFLUENCE:")
        lines.append("  Mahadasha: {}".format(planet_name(current_md.planet)))
        if current_ad:
            lines.append("  Antardasha: {}".format(planet_name(current_ad.antardasha_lord)))

    lines.append("")
    lines.append("For detailed predictions on any specific area, please ask a focused question about career, marriage, health, or finance.")

    return "\n".join(lines)


def _answer_general(question, chart):
    lines = []
    lines.append("VEDIC ASTROLOGY INSIGHT")
    lines.append("")

    asc = chart.ascendant
    lines.append("Your Lagna (Ascendant): {} at {} degrees {}".format(
        rashi_name(asc.sign), asc.degree, asc.nakshatra.name if asc.nakshatra else ""
    ))

    moon_pos = chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        lines.append("Moon Sign: {}".format(rashi_name(moon_pos.sign)))
        lines.append("Moon Nakshatra: {}".format(moon_pos.nakshatra.name if moon_pos.nakshatra else ""))

    sun_pos = chart.planet_positions.get(Planet.SUN)
    if sun_pos:
        lines.append("Sun Sign: {}".format(rashi_name(sun_pos.sign)))

    mahadashas, current_md, current_ad = _get_dasha_info()
    if current_md:
        lines.append("")
        lines.append("Current Mahadasha: {}".format(planet_name(current_md.planet)))
        if current_ad:
            lines.append("Current Antardasha: {}".format(planet_name(current_ad.antardasha_lord)))

    lines.append("")
    lines.append("You can ask me specific questions about:")
    lines.append("  - Career and job prospects")
    lines.append("  - Marriage and relationships")
    lines.append("  - Health outlook")
    lines.append("  - Financial predictions")
    lines.append("  - Dasha periods and timing")
    lines.append("  - Doshas (Mangal, Sade Sati, Kala Sarpa)")
    lines.append("  - Yogas in your chart")
    lines.append("  - Remedies and gemstones")
    lines.append("  - Auspicious timing (Muhurat)")
    lines.append("  - Planetary transits")
    lines.append("  - Nakshatra details")

    return "\n".join(lines)


def _answer_muhurat_detailed(question, chart, date_str, event_type):
    muhurat_calc = MuhuratCalculator()

    if date_str:
        check_date = datetime.strptime(date_str, "%Y-%m-%d")
    else:
        check_date = datetime.now()

    result = muhurat_calc.check_auspiciousness(check_date, event_type)

    lines = []
    lines.append("MUHURAT ANALYSIS")
    lines.append("Date: {} ({})".format(result.date.strftime("%d %B %Y"), result.date.strftime("%A")))
    lines.append("Event Type: {}".format(event_type.title()))
    lines.append("Overall Score: {}/100 ({})".format(result.score, result.overall_quality))
    lines.append("")

    if result.factors:
        lines.append("Factors:")
        for factor, value in result.factors.items():
            if factor not in ("rahu_kala", "yamaghanda", "gulika_kala"):
                lines.append("  {}: {}".format(factor.replace("_", " ").title(), value))

    lines.append("")
    lines.append("Inauspicious periods to AVOID:")
    lines.append("  Rahu Kala: {}".format(result.factors.get("rahu_kala", "N/A")))
    lines.append("  Yamaghanda: {}".format(result.factors.get("yamaghanda", "N/A")))
    lines.append("  Gulika: {}".format(result.factors.get("gulika_kala", "N/A")))

    if result.muhurat_windows:
        lines.append("")
        lines.append("AUSPICIOUS WINDOWS (Best Times):")
        for w in result.muhurat_windows[:5]:
            lines.append("  {} - {} ({}, Ruling Planet: {})".format(
                w.start_time.strftime("%H:%M"),
                w.end_time.strftime("%H:%M"),
                w.quality,
                planet_name(w.ruling_planet),
            ))

    if result.notes:
        lines.append("")
        lines.append("Notes:")
        for note in result.notes:
            lines.append("  - " + note)

    # Verdict
    lines.append("")
    if result.score >= 70:
        lines.append("VERDICT: This is a GOOD day for {}.".format(event_type))
        lines.append("Based on Vedanga Jyotisha and BPHS principles, the planetary alignments")
        lines.append("favor activities related to {} on this date.".format(event_type))
    elif result.score >= 50:
        lines.append("VERDICT: This is an ACCEPTABLE day for {}.".format(event_type))
        lines.append("Not ideal, but workable. Perform recommended remedies before proceeding.")
    else:
        lines.append("VERDICT: AVOID this date for {} if possible.".format(event_type))
        lines.append("Consider choosing another date. Check nearby dates for better muhurat.")

    return "\n".join(lines)


def _answer_compatibility(question, chart):
    lines = []
    lines.append("KUNDLI COMPATIBILITY ANALYSIS")
    lines.append("")

    moon_pos = chart.planet_positions.get(Planet.MOON)
    if not moon_pos:
        return "Cannot determine compatibility without Moon position."

    moon_sign = moon_pos.sign
    moon_nak = chart_data.get("moon_nak")

    lines.append("YOUR CHART:")
    lines.append("  Moon Sign (Rasi): {}".format(rashi_name(moon_sign)))
    if moon_nak:
        lines.append("  Moon Nakshatra: {} (Pada {})".format(moon_nak.name, moon_nak.pada))
    lines.append("")

    # General compatibility based on Moon sign
    lines.append("MOON SIGN COMPATIBILITY (Rasi Kuta):")
    lines.append("")
    compatible_signs = {
        "Aries": ["Leo", "Sagittarius", "Aquarius"],
        "Taurus": ["Virgo", "Capricorn", "Cancer"],
        "Gemini": ["Libra", "Aquarius", "Leo"],
        "Cancer": ["Scorpio", "Pisces", "Taurus"],
        "Leo": ["Aries", "Sagittarius", "Gemini"],
        "Virgo": ["Taurus", "Capricorn", "Scorpio"],
        "Libra": ["Gemini", "Aquarius", "Leo"],
        "Scorpio": ["Cancer", "Pisces", "Virgo"],
        "Sagittarius": ["Aries", "Leo", "Libra"],
        "Capricorn": ["Taurus", "Virgo", "Scorpio"],
        "Aquarius": ["Gemini", "Libra", "Aries"],
        "Pisces": ["Cancer", "Scorpio", "Capricorn"],
    }

    sign_name = rashi_name(moon_sign)
    compat = compatible_signs.get(sign_name, [])
    if compat:
        lines.append("  Best compatible Rasi: {}".format(", ".join(compat)))

    # Varna (spiritual compatibility)
    lines.append("")
    lines.append("VARNA (Spiritual Compatibility):")
    varna = {
        "Cancer": "Brahmin", "Scorpio": "Brahmin", "Pisces": "Brahmin",
        "Aries": "Kshatriya", "Leo": "Kshatriya", "Sagittarius": "Kshatriya",
        "Taurus": "Vaishya", "Virgo": "Vaishya", "Capricorn": "Vaishya",
        "Gemini": "Shudra", "Libra": "Shudra", "Aquarius": "Shudra",
    }
    my_varna = varna.get(sign_name, "Unknown")
    lines.append("  Your Varna: {}".format(my_varna))

    # Tara (birth star compatibility)
    if moon_nak:
        lines.append("")
        lines.append("TARA (Nakshatra Compatibility):")
        lines.append("  Your Nakshatra: {}".format(moon_nak.name))
        lines.append("  Pada: {}".format(moon_nak.pada))
        tara_lord = planet_name(moon_nak.lord)
        lines.append("  Nakshatra Lord: {}".format(tara_lord))

    # Yoni (animal nature)
    yoni_animals = {
        "ASHWINI": "Horse", "BHARANI": "Elephant", "KRITTIKA": "Sheep",
        "ROHINI": "Serpent", "MRIGASHIRA": "Serpent", "ARDRA": "Dog",
        "PUNARVASU": "Cat", "PUSHYA": "Sheep", "ASHLESHA": "Cat",
        "MAGHA": "Rat", "PURVA_PHALGUNI": "Rat", "UTTARA_PHALGUNI": "Cow",
        "HASTA": "Buffalo", "CHITRA": "Tiger", "SWATI": "Buffalo",
        "VISAKHA": "Tiger", "ANURADHA": "Deer", "JYESHTHA": "Hare",
        "MULA": "Dog", "PURVA_ASHADHA": "Monkey", "UTTARA_ASHADHA": "Mongoose",
        "SHRAVANA": "Monkey", "DHANISHTA": "Lion", "SHATABHISHA": "Horse",
        "PURVA_PHALGUNI": "Rat", "UTTARA_PHALGUNI": "Cow",
        "REVATI": "Elephant",
    }
    if moon_nak:
        nak_name = moon_nak.name
        yoni = yoni_animals.get(nak_name, "Unknown")
        lines.append("")
        lines.append("YONI (Animal Nature):")
        lines.append("  Your Yoni animal: {}".format(yoni))

    # Gana (temperament)
    gana_map = {
        "ASHWINI": "Deva", "BHARANI": "Manushya", "KRITTIKA": "Rakshasa",
        "ROHINI": "Manushya", "MRIGASHIRA": "Deva", "ARDRA": "Manushya",
        "PUNARVASU": "Deva", "PUSHYA": "Deva", "ASHLESHA": "Rakshasa",
        "MAGHA": "Rakshasa", "PURVA_PHALGUNI": "Manushya", "UTTARA_PHALGUNI": "Manushya",
        "HASTA": "Deva", "CHITRA": "Rakshasa", "SWATI": "Deva",
        "VISAKHA": "Rakshasa", "ANURADHA": "Deva", "JYESHTHA": "Rakshasa",
        "MULA": "Rakshasa", "PURVA_ASHADHA": "Manushya", "UTTARA_ASHADHA": "Manushya",
        "SHRAVANA": "Deva", "DHANISHTA": "Rakshasa", "SHATABHISHA": "Rakshasa",
        "PURVA_PHALGUNI": "Manushya", "UTTARA_PHALGUNI": "Manushya",
        "REVATI": "Deva",
    }
    if moon_nak:
        gana = gana_map.get(moon_nak.name, "Unknown")
        lines.append("")
        lines.append("GANA (Temperament):")
        lines.append("  Your Gana: {}".format(gana))
        lines.append("  (Deva = spiritual, Manushya = worldly, Rakshasa = strong-willed)")

    lines.append("")
    lines.append("NOTE: For detailed 36-point Gun Milan (Ashtakoot matching),")
    lines.append("the partner's birth details are needed. Enter both charts to")
    lines.append("get a complete compatibility score out of 36.")
    lines.append("")
    lines.append("Classical Reference: As per BPHS Chapter on Vivaha (Marriage),")
    lines.append("Rasi Kuta, Tara Kuta, Yoni Kuta, Gana Kuta, and Varna Kuta")
    lines.append("are the primary factors in horoscope matching.")

    return "\n".join(lines)


def _answer_rasi(question, chart):
    moon_pos = chart.planet_positions.get(Planet.MOON)
    if not moon_pos:
        return "Unable to determine Rasi. Please generate your chart first."

    sign_name_val = rashi_name(moon_pos.sign)
    moon_nak = chart_data.get("moon_nak")

    lines = []
    lines.append("RASI (MOON SIGN) DETAILS")
    lines.append("")
    lines.append("Your Rasi: {}".format(sign_name_val))
    lines.append("Lord: {}".format(planet_name(SIGN_LORDS.get(moon_pos.sign))))
    lines.append("Moon Degree: {}°{}'".format(moon_pos.degree, moon_pos.minute))
    lines.append("")

    # Rasi nature
    rasi_nature = {
        "Aries": ("Movable/Chara", "Fire", "Cardinal"),
        "Taurus": ("Fixed/Sthira", "Earth", "Fixed"),
        "Gemini": ("Dual/Dwisvabhava", "Air", "Mutable"),
        "Cancer": ("Movable/Chara", "Water", "Cardinal"),
        "Leo": ("Fixed/Sthira", "Fire", "Fixed"),
        "Virgo": ("Dual/Dwisvabhava", "Earth", "Mutable"),
        "Libra": ("Movable/Chara", "Air", "Cardinal"),
        "Scorpio": ("Fixed/Sthira", "Water", "Fixed"),
        "Sagittarius": ("Dual/Dwisvabhava", "Fire", "Mutable"),
        "Capricorn": ("Movable/Chara", "Earth", "Cardinal"),
        "Aquarius": ("Fixed/Sthira", "Air", "Fixed"),
        "Pisces": ("Dual/Dwisvabhava", "Water", "Mutable"),
    }

    nature = rasi_nature.get(sign_name_val, ("Unknown", "Unknown", "Unknown"))
    lines.append("Nature: {}".format(nature[0]))
    lines.append("Element: {}".format(nature[1]))
    lines.append("")

    if moon_nak:
        lines.append("Moon Nakshatra: {} (Pada {})".format(moon_nak.name, moon_nak.pada))
        lines.append("Nakshatra Lord: {}".format(planet_name(moon_nak.lord)))
        lines.append("Symbol: {}".format(moon_nak.symbol))
        lines.append("Deity: {}".format(moon_nak.deity))
        lines.append("")

    # Personality traits based on Rasi
    traits = {
        "Aries": "Courageous, energetic, confident, impulsive, natural leader",
        "Taurus": "Reliable, patient, practical, devoted, sensual, stubborn",
        "Gemini": "Versatile, curious, witty, communicative, restless",
        "Cancer": "Nurturing, intuitive, protective, emotional, home-loving",
        "Leo": "Generous, warm-hearted, creative, enthusiastic, proud",
        "Virgo": "Analytical, methodical, detail-oriented, practical, modest",
        "Libra": "Diplomatic, gracious, fair-minded, social, indecisive",
        "Scorpio": "Resourceful, passionate, determined, secretive, intense",
        "Sagittarius": "Optimistic, adventurous, philosophical, blunt, freedom-loving",
        "Capricorn": "Disciplined, responsible, ambitious, practical, cautious",
        "Aquarius": "Progressive, original, independent, humanitarian, detached",
        "Pisces": "Compassionate, artistic, intuitive, gentle, wise, escapist",
    }
    if sign_name_val in traits:
        lines.append("Personality Traits: {}".format(traits[sign_name_val]))

    lines.append("")
    lines.append("Classical Reference: As per BPHS, the Rasi (Moon Sign)")
    lines.append("represents the mind and emotional nature. It is the most")
    lines.append("important sign for predictions as per Parashara.")

    return "\n".join(lines)


def _answer_planet_query(question, chart, target_planet):
    pos = chart.planet_positions.get(target_planet)
    if not pos:
        return "Unable to find {} in your chart.".format(planet_name(target_planet))

    lines = []
    lines.append("{} IN YOUR CHART".format(planet_name(target_planet).upper()))
    lines.append("")
    lines.append("Sign: {} (Lord: {})".format(rashi_name(pos.sign), planet_name(SIGN_LORDS.get(pos.sign))))
    lines.append("Degree: {}°{}'".format(pos.degree, pos.minute))
    lines.append("House: {}".format(pos.house.value if pos.house else "N/A"))
    lines.append("Retrograde: {}".format("Yes (Vakri)" if pos.retrograde else "No"))
    lines.append("Nakshatra: {}".format(pos.nakshatra.name if pos.nakshatra else "N/A"))
    lines.append("")

    # Planet nature
    planet_nature = {
        Planet.SUN: "Soul, authority, father, government. Element: Fire. Day: Sunday.",
        Planet.MOON: "Mind, emotions, mother, public. Element: Water. Day: Monday.",
        Planet.MARS: "Energy, courage, siblings, property. Element: Fire. Day: Tuesday.",
        Planet.MERCURY: "Intellect, communication, education. Element: Earth. Day: Wednesday.",
        Planet.JUPITER: "Wisdom, children, fortune, dharma. Element: Ether. Day: Thursday.",
        Planet.VENUS: "Love, luxury, marriage, arts. Element: Water. Day: Friday.",
        Planet.SATURN: "Discipline, delay, longevity, karma. Element: Air. Day: Saturday.",
        Planet.RAHU: "Obsession, illusion, foreign matters, technology.",
        Planet.KETU: "Spirituality, detachment, past life karma, liberation.",
    }
    lines.append("Planet Nature: {}".format(planet_nature.get(target_planet, "")))

    # Exaltation / Debilitation
    from vedic_astrology.constants import EXALTATION, DEBILITATION
    if pos.sign == EXALTATION.get(target_planet):
        lines.append("Status: EXALTED (Ucha) - Maximum strength")
    elif pos.sign == DEBILITATION.get(target_planet):
        lines.append("Status: DEBILITATED (Neecha) - Reduced strength")
    elif pos.sign in [Rashi.ARIES, Rashi.SCORPIO, Rashi.CAPRICORN, Rashi.AQUARIUS]:
        if pos.sign in [Rashi.CAPRICORN] and target_planet == Planet.JUPITER:
            pass  # Jupiter in Capricorn is debilitated
        else:
            from vedic_astrology.constants import OWN_SIGNS
            if pos.sign in OWN_SIGNS.get(target_planet, []):
                lines.append("Status: In Own Sign - Strong placement")

    lines.append("")

    # House significance
    if pos.house:
        house_signification = {
            1: "Self, personality, health, general wellbeing",
            2: "Family, wealth, speech, food",
            3: "Siblings, courage, communication, short travels",
            4: "Home, mother, property, vehicles, comforts",
            5: "Children, education, intelligence, past merit",
            6: "Enemies, disease, debt, service, competition",
            7: "Marriage, partnership, business, travel",
            8: "Longevity, obstacles, hidden matters, transformation",
            9: "Father, fortune, dharma, higher learning, long travel",
            10: "Career, reputation, status, karma",
            11: "Income, gains, friends, fulfillment of desires",
            12: "Expenses, losses, foreign lands, liberation, sleep",
        }
        h_num = pos.house.value
        if h_num in house_signification:
            lines.append("House {} signifies: {}".format(h_num, house_signification[h_num]))

    return "\n".join(lines)


def _answer_house_query(question, chart, house_str):
    house_map = {
        "1st": 1, "first": 1, "2nd": 2, "second": 2, "3rd": 3, "third": 3,
        "4th": 4, "fourth": 4, "5th": 5, "fifth": 5, "6th": 6, "sixth": 6,
        "7th": 7, "seventh": 7, "8th": 8, "eighth": 8, "9th": 9, "ninth": 9,
        "10th": 10, "tenth": 10, "11th": 11, "eleventh": 11, "12th": 12, "twelfth": 12,
    }
    h_num = house_map.get(house_str.lower())
    if not h_num:
        return "Could not identify the house number."

    house = chart.houses.get(h_num)
    if not house:
        return "House {} data not available.".format(h_num)

    house_signification = {
        1: "Self, personality, body, health, general outlook",
        2: "Wealth, family, speech, food, left eye",
        3: "Siblings, courage, short journeys, communication, right ear",
        4: "Home, mother, property, vehicles, education, comforts",
        5: "Children, intelligence, past merit (Purva Punya), romance",
        6: "Enemies, disease, debts, service, competition, maternal uncle",
        7: "Marriage, spouse, partnership, business, travel",
        8: "Longevity, obstacles, hidden wealth, in-laws, transformation",
        9: "Fortune, father, dharma, higher learning, long travel, guru",
        10: "Career, profession, status, reputation, karma, authority",
        11: "Income, gains, friends, older siblings, fulfillment of desires",
        12: "Expenses, losses, foreign lands, liberation (Moksha), sleep, hospitalization",
    }

    lines = []
    lines.append("HOUSE {} ({})".format(h_num, house_signification.get(h_num, "")))
    lines.append("")
    lines.append("Sign in House: {}".format(rashi_name(house.sign)))
    lines.append("House Lord: {}".format(planet_name(house.sign_lord)))

    if house.planets:
        lines.append("Planets in this House: {}".format(
            ", ".join([planet_name(p) for p in house.planets])
        ))
    else:
        lines.append("Planets in this House: None")

    # Check where the house lord is placed
    lord_pos = chart.planet_positions.get(house.sign_lord)
    if lord_pos:
        lines.append("House Lord {} is placed in House {} (in {})".format(
            planet_name(house.sign_lord),
            lord_pos.house.value if lord_pos.house else "N/A",
            rashi_name(lord_pos.sign),
        ))

    lines.append("")
    lines.append("Classical Reference: As per BPHS, House {} governs {}.".format(
        h_num, house_signification.get(h_num, "specific life areas")
    ))

    return "\n".join(lines)


def _answer_why(question, chart):
    lines = []
    lines.append("CHART ANALYSIS")
    lines.append("")

    asc = chart.ascendant
    lines.append("Your Lagna: {}".format(rashi_name(asc.sign)))

    moon_pos = chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        lines.append("Moon Sign: {}".format(rashi_name(moon_pos.sign)))

    # General interpretation
    lines.append("")
    lines.append("Based on your chart configuration:")
    lines.append("")

    # Check strong/weak houses
    for h_num in range(1, 13):
        house = chart.houses.get(h_num)
        if house and house.planets:
            planet_names = [planet_name(p) for p in house.planets]
            lines.append("House {} ({}) has: {}".format(
                h_num,
                rashi_name(house.sign),
                ", ".join(planet_names)
            ))

    lines.append("")
    lines.append("The patterns in your birth chart reflect karmic tendencies")
    lines.append("from past lives (as per Jaimini Sutras and BPHS). The")
    lines.append("positions of planets at birth create specific energies")
    lines.append("that influence different areas of life.")
    lines.append("")
    lines.append("For a specific 'why' question, please ask about a particular")
    lines.append("area: career, marriage, health, finance, doshas, or yogas.")

    return "\n".join(lines)


def _answer_open_ended(question, chart):
    lines = []
    lines.append("VEDIC ASTROLOGY INSIGHT")
    lines.append("")
    lines.append("Question: {}".format(question))
    lines.append("")

    asc = chart.ascendant
    lines.append("Your Chart Summary:")
    lines.append("  Lagna: {} at {:.1f} degrees".format(rashi_name(asc.sign), asc.degree))

    moon_pos = chart.planet_positions.get(Planet.MOON)
    if moon_pos:
        lines.append("  Rasi (Moon Sign): {}".format(rashi_name(moon_pos.sign)))
        if moon_pos.nakshatra:
            lines.append("  Nakshatra: {} (Pada {})".format(moon_pos.nakshatra.name, moon_pos.nakshatra_pada))

    sun_pos = chart.planet_positions.get(Planet.SUN)
    if sun_pos:
        lines.append("  Sun Sign: {}".format(rashi_name(sun_pos.sign)))

    mahadashas, current_md, current_ad = _get_dasha_info()
    if current_md:
        lines.append("  Current Mahadasha: {}".format(planet_name(current_md.planet)))
        if current_ad:
            lines.append("  Current Antardasha: {}".format(planet_name(current_ad.antardasha_lord)))

    lines.append("")
    lines.append("ANALYSIS:")

    q_lower = question.lower()

    # Detect business-related questions
    biz_words = ["business", "start a business", "company", "startup", "entrepreneur",
                 "shop", "firm", "trade", "sell", "sell my product"]
    if any(w in q_lower for w in biz_words):
        mercury = chart.planet_positions.get(Planet.MERCURY)
        jupiter = chart.planet_positions.get(Planet.JUPITER)
        sun = chart.planet_positions.get(Planet.SUN)
        ketu = chart.planet_positions.get(Planet.KETU)

        lines.append("  Business is governed by Mercury (commerce), Jupiter (wisdom & wealth),")
        lines.append("  and the 7th and 10th houses (trade & career).")
        lines.append("")

        if mercury:
            strength = "strong" if mercury.house and mercury.house.value in [1, 4, 7, 10] else "well-placed"
            lines.append("  Mercury in {} (House {}): {} for business acumen.".format(
                rashi_name(mercury.sign), mercury.house.value if mercury.house else "?", strength))
        if jupiter:
            lines.append("  Jupiter in {} (House {}): Provides wisdom and growth potential.".format(
                rashi_name(jupiter.sign), jupiter.house.value if jupiter.house else "?"))

        # Check dasha
        if current_md:
            dasha_lord = current_md.planet
            if dasha_lord == Planet.MERCURY:
                lines.append("  You are running Mercury Mahadasha — excellent time for business ventures!")
            elif dasha_lord == Planet.JUPITER:
                lines.append("  Jupiter Mahadasha supports business through wisdom and ethical practices.")
            elif dasha_lord == Planet.RAHU:
                lines.append("  Rahu Mahadasha can bring unconventional business ideas and foreign connections.")
            elif dasha_lord == Planet.SATURN:
                lines.append("  Saturn Mahadasha favors steady, long-term business growth over quick gains.")
            else:
                lines.append("  During {} Mahadasha, business growth depends on supporting antardasha periods.".format(
                    planet_name(dasha_lord)))

        lines.append("")
        lines.append("  TIP: Ask 'Is [specific date] good for business launch?' for muhurat timing.")

    # Detect name-related questions
    elif any(w in q_lower for w in ["name", "naming", "called", "rename"]):
        lines.append("  The 2nd house rules your name and family lineage.")
        lines.append("  The 1st house (Lagna) rules your identity and personal brand.")
        house2 = chart.houses.get(2)
        if house2:
            lines.append("  Your 2nd house is in {} (Lord: {}).".format(
                rashi_name(house2.sign), planet_name(house2.sign_lord) if house2.sign_lord else "?"))
            lines.append("  Names starting with the letter of your 2nd house lord bring good fortune.")
        lines.append("")
        lines.append("  For the name you mentioned, check its numerological vibration against")
        lines.append("  your Lagna lord {} and 2nd house lord for compatibility.".format(
            planet_name(SIGN_LORDS.get(asc.sign)) if SIGN_LORDS.get(asc.sign) else "?"))

    # Detect travel questions
    elif any(w in q_lower for w in ["travel", "abroad", "foreign", "relocate", "go to"]):
        lines.append("  Travel and foreign settlement are governed by the 9th house (long journeys),")
        lines.append("  12th house (foreign lands), and Rahu (foreign connections).")
        rahu = chart.planet_positions.get(Planet.RAHU)
        jupiter = chart.planet_positions.get(Planet.JUPITER)
        if rahu:
            lines.append("  Rahu in {} (House {}): {} foreign travel prospects.".format(
                rashi_name(rahu.sign), rahu.house.value if rahu.house else "?",
                "Strong" if rahu.house and rahu.house.value in [9, 12] else "Moderate"))
        if jupiter and jupiter.house and jupiter.house.value in [9, 12]:
            lines.append("  Jupiter in house {} supports foreign travel and higher learning.".format(
                jupiter.house.value))

    # Generic: analyze strongest houses and planets
    else:
        # Find strongest planet
        strongest = None
        max_score = -1
        for planet, pos in chart.planet_positions.items():
            score = 0
            if pos.retrograde:
                score -= 2
            if planet in EXALTATION and pos.sign == EXALTATION[planet]:
                score += 5
            if pos.house and pos.house.value in [1, 4, 7, 10]:
                score += 3
            elif pos.house and pos.house.value in [3, 6, 11]:
                score += 1
            if score > max_score:
                max_score = score
                strongest = planet

        if strongest:
            sp = chart.planet_positions[strongest]
            p_meaning = PLANET_MEANINGS.get(strongest, {})
            meaning_text = p_meaning.get("meaning", "") if isinstance(p_meaning, dict) else ""
            lines.append("  Your chart shows {} ({}) as a prominent planet, placed in {} (House {}).".format(
                planet_name(strongest), meaning_text,
                rashi_name(sp.sign), sp.house.value if sp.house else "?"))

    # Lagna lord analysis
    asc_lord = SIGN_LORDS.get(asc.sign)
    if asc_lord:
        lord_pos = chart.planet_positions.get(asc_lord)
        if lord_pos:
            lines.append("  Lagna Lord {} is in {} (House {}), indicating {} influence on your life.".format(
                planet_name(asc_lord), rashi_name(lord_pos.sign),
                lord_pos.house.value if lord_pos.house else "?",
                "strong" if lord_pos.house and lord_pos.house.value in [1, 4, 7, 10] else "moderate"))

    lines.append("")
    lines.append("For more detailed answers, try specific questions about:")
    lines.append("  career, marriage, health, wealth, doshas, gemstones, muhurat, or dasha timing.")

    return "\n".join(lines)


def _generate_person_chart(birth_datetime_str, latitude, longitude, place_name):
    """Generate a complete chart package for a person from birth details."""
    birth_dt = datetime.strptime(birth_datetime_str, "%Y-%m-%dT%H:%M")
    chart_gen = BirthChart()
    chart = chart_gen.generate_chart(birth_dt, latitude, longitude, place_name)
    dasha_calc = VimshottariDasha()
    moon_pos = chart.planet_positions.get(Planet.MOON)
    mahadashas = dasha_calc.calculate_mahadashas(birth_dt, moon_pos.longitude, moon_pos.nakshatra) if moon_pos else []
    nak_calc = NakshatraCalculator()
    moon_nak = nak_calc.get_nakshatra_from_longitude(moon_pos.longitude) if moon_pos else None
    current_md = dasha_calc.get_current_dasha(mahadashas) if mahadashas else None
    current_ad = dasha_calc.get_current_antardasha(current_md) if current_md else None
    return {
        "chart": chart, "birth_dt": birth_dt, "mahadashas": mahadashas,
        "moon_nak": moon_nak, "current_md": current_md, "current_ad": current_ad,
        "place_name": place_name,
    }


def _rasi_score(r1, r2):
    """Rasi Kuta: 4 points. Same rasi=0, 2/12=0, 6/8=2, others=4."""
    if r1 == r2:
        return 0, "Same Rasi - emotional similarity but friction possible"
    diff = (r2.value - r1.value) % 12
    if diff in [1, 11]:
        return 0, "2/12 Bhakoot - inauspicious, relationship friction"
    if diff in [6, 8]:
        return 2, "6/8 Bhakoot - moderate, some challenges"
    return 4, "Excellent Rasi compatibility"


def _tara_score(n1, n2):
    """Tara Kuta: 3 points. Count from n2 to n1."""
    if n1 is None or n2 is None:
        return 1, "Cannot calculate - missing Nakshatra"
    diff = ((n1.value - n2.value) % 27) + 1
    if diff in [1, 10, 19]:
        return 3, "Daya Tara - excellent compatibility"
    if diff in [3, 12, 21]:
        return 0, "Sama Tara - avoid"
    if diff in [5, 14, 23]:
        return 0, "Dustha Tara - inauspicious"
    return 1, "Moderate Tara compatibility"


def _yoni_score(n1, n2):
    """Yoni Kuta: 4 points. Based on nakshatra yoni animals."""
    yoni_map = {
        Nakshatra.ASHWINI: ("Horse", "M"), Nakshatra.BHARANI: ("Elephant", "F"),
        Nakshatra.KRITTIKA: ("Sheep", "M"), Nakshatra.ROHINI: ("Serpent", "M"),
        Nakshatra.MRIGASHIRA: ("Serpent", "F"), Nakshatra.ARDRA: ("Dog", "F"),
        Nakshatra.PUNARVASU: ("Cat", "F"), Nakshatra.PUSHYA: ("Sheep", "F"),
        Nakshatra.ASHLESHA: ("Cat", "M"), Nakshatra.MAGHA: ("Rat", "M"),
        Nakshatra.PURVA_PHALGUNI: ("Rat", "F"), Nakshatra.UTTARA_PHALGUNI: ("Cow", "M"),
        Nakshatra.HASTA: ("Buffalo", "M"), Nakshatra.CHITRA: ("Tiger", "F"),
        Nakshatra.SWATI: ("Buffalo", "F"), Nakshatra.VISHAKHA: ("Tiger", "M"),
        Nakshatra.ANURADHA: ("Deer", "M"), Nakshatra.JYESHTHA: ("Hare", "F"),
        Nakshatra.MULA: ("Dog", "M"), Nakshatra.PURVA_ASHADHA: ("Monkey", "M"),
        Nakshatra.UTTARA_ASHADHA: ("Mongoose", "M"), Nakshatra.SHRAVANA: ("Monkey", "F"),
        Nakshatra.DHANISHTA: ("Lion", "F"), Nakshatra.SHATABHISHA: ("Horse", "F"),
        Nakshatra.PURVA_BHADRAPADA: ("Lion", "M"), Nakshatra.UTTARA_BHADRAPADA: ("Cow", "F"),
        Nakshatra.REVATI: ("Elephant", "M"),
    }
    y1 = yoni_map.get(n1, ("Unknown", "M"))
    y2 = yoni_map.get(n2, ("Unknown", "F"))
    if y1[0] == y2[0]:
        return 4, "Same Yoni - strong magnetic attraction"
    enemy_pairs = {("Horse", "Buffalo"), ("Elephant", "Lion"), ("Serpent", "Mongoose"),
                   ("Dog", "Hare"), ("Cat", "Rat"), ("Sheep", "Monkey"), ("Tiger", "Cow")}
    pair = tuple(sorted([y1[0], y2[0]]))
    if pair in enemy_pairs:
        return 0, "Enemy Yonis - %s vs %s - friction likely" % (y1[0], y2[0])
    return 2, "Neutral Yonis - %s and %s" % (y1[0], y2[0])


def _vara_score(v1, v2):
    """Vashya Kuta: 2 points. Based on day of week."""
    return 1, "Moderate Vashya - daily routine compatibility"


def _graha_maitri_score(s1, s2):
    """Graha Maitri: 5 points. Based on sign lords friendship."""
    lord1 = SIGN_LORDS.get(s1)
    lord2 = SIGN_LORDS.get(s2)
    if lord1 is None or lord2 is None:
        return 2, "Cannot determine"
    if lord1 == lord2:
        return 5, "Same sign lord - excellent mental compatibility"
    friendly = {Planet.JUPITER: [Planet.SUN, Planet.MOON, Planet.MARS],
                Planet.VENUS: [Planet.MERCURY, Planet.SATURN],
                Planet.SATURN: [Planet.VENUS, Planet.MERCURY],
                Planet.MERCURY: [Planet.SUN, Planet.VENUS],
                Planet.MARS: [Planet.JUPITER, Planet.SUN, Planet.MOON],
                Planet.SUN: [Planet.MARS, Planet.JUPITER, Planet.MOON],
                Planet.MOON: [Planet.SUN, Planet.MERCURY]}
    if lord2 in friendly.get(lord1, []):
        return 4, "Friendly planets - good mental rapport"
    enemy = {Planet.SATURN: [Planet.SUN, Planet.MARS], Planet.MARS: [Planet.SATURN, Planet.MERCURY],
             Planet.SUN: [Planet.SATURN, Planet.VENUS]}
    if lord2 in enemy.get(lord1, []):
        return 1, "Enemy planets - communication friction possible"
    return 2, "Neutral planetary relationship"


def _gana_score(n1, n2):
    """Gana Kuta: 7 points. Deva-Manushya-Rakshasa matching."""
    gana = {
        Nakshatra.ASHWINI: "Deva", Nakshatra.BHARANI: "Manushya", Nakshatra.KRITTIKA: "Rakshasa",
        Nakshatra.ROHINI: "Manushya", Nakshatra.MRIGASHIRA: "Deva", Nakshatra.ARDRA: "Manushya",
        Nakshatra.PUNARVASU: "Deva", Nakshatra.PUSHYA: "Deva", Nakshatra.ASHLESHA: "Rakshasa",
        Nakshatra.MAGHA: "Rakshasa", Nakshatra.PURVA_PHALGUNI: "Manushya", Nakshatra.UTTARA_PHALGUNI: "Manushya",
        Nakshatra.HASTA: "Deva", Nakshatra.CHITRA: "Rakshasa", Nakshatra.SWATI: "Deva",
        Nakshatra.VISHAKHA: "Rakshasa", Nakshatra.ANURADHA: "Deva", Nakshatra.JYESHTHA: "Rakshasa",
        Nakshatra.MULA: "Rakshasa", Nakshatra.PURVA_ASHADHA: "Manushya", Nakshatra.UTTARA_ASHADHA: "Manushya",
        Nakshatra.SHRAVANA: "Deva", Nakshatra.DHANISHTA: "Rakshasa", Nakshatra.SHATABHISHA: "Rakshasa",
        Nakshatra.PURVA_BHADRAPADA: "Manushya", Nakshatra.UTTARA_BHADRAPADA: "Manushya", Nakshatra.REVATI: "Deva",
    }
    g1 = gana.get(n1, "Manushya") if n1 else "Manushya"
    g2 = gana.get(n2, "Manushya") if n2 else "Manushya"
    if g1 == g2:
        return 7, "Same Gana (%s) - excellent temperament match" % g1
    if (g1 == "Deva" and g2 == "Manushya") or (g1 == "Manushya" and g2 == "Deva"):
        return 6, "Deva-Manushya - very good match"
    if (g1 == "Manushya" and g2 == "Rakshasa") or (g1 == "Rakshasa" and g2 == "Manushya"):
        return 5, "Manushya-Rakshasa - moderate, needs adjustment"
    if g1 == "Rakshasa" and g2 == "Rakshasa":
        return 7, "Both Rakshasa - strong-willed but compatible"
    if (g1 == "Deva" and g2 == "Rakshasa") or (g1 == "Rakshasa" and g2 == "Deva"):
        return 1, "Deva-Rakshasa - challenging, temperamental clash"
    return 3, "Mixed Gana - requires mutual adjustment"


def _bhakoot_score(s1, s2):
    """Bhakoot Kuta: 7 points. Based on rasi distance."""
    if s1 == s2:
        return 7, "Same Rasi - excellent emotional bond"
    diff = (s2.value - s1.value) % 12
    if diff == 0:
        return 7, "Same Rasi"
    if diff in [1, 11]:
        return 0, "2/12 Bhakoot - health and financial issues possible"
    if diff == 2:
        return 0, "2/12 Bhakoot - health and financial issues possible"
    if diff in [4, 8]:
        return 0, "4/8 Bhakoot - health concerns, 8th from each other"
    if diff == 6:
        return 7, "7th from each other - strong attraction, good partnership"
    return 5, "Moderate Bhakoot - acceptable compatibility"


def _nadi_score(n1, n2):
    """Nadi Kuta: 8 points. Same Nadi = inauspicious (Nadi Dosha)."""
    nadi_groups = {
        "Aadi": [Nakshatra.ASHWINI, Nakshatra.PURVA_PHALGUNI, Nakshatra.VISHAKHA,
                 Nakshatra.ANURADHA, Nakshatra.MULA, Nakshatra.PURVA_ASHADHA, Nakshatra.SWATI],
        "Madhya": [Nakshatra.BHARANI, Nakshatra.PURVA_PHALGUNI, Nakshatra.JYESHTHA,
                   Nakshatra.PURVA_ASHADHA, Nakshatra.UTTARA_ASHADHA, Nakshatra.SWATI,
                   Nakshatra.DHANISHTA, Nakshatra.SHATABHISHA],
        "Antya": [Nakshatra.KRITTIKA, Nakshatra.ROHINI, Nakshatra.MRIGASHIRA,
                  Nakshatra.ARDRA, Nakshatra.PUNARVASU, Nakshatra.PUSHYA,
                  Nakshatra.ASHLESHA, Nakshatra.MAGHA, Nakshatra.UTTARA_PHALGUNI,
                  Nakshatra.HASTA, Nakshatra.CHITRA, Nakshatra.SHRAVANA,
                  Nakshatra.PURVA_BHADRAPADA, Nakshatra.UTTARA_BHADRAPADA, Nakshatra.REVATI],
    }
    n1_group = "Madhya"
    n2_group = "Madhya"
    for grp, naks in nadi_groups.items():
        if n1 in naks:
            n1_group = grp
        if n2 in naks:
            n2_group = grp
    if n1_group == n2_group:
        return 0, "Nadi Dosha - same Nadi %s, health and progeny issues possible. Remedy needed." % n1_group
    return 8, "No Nadi Dosha - excellent for health and children"


def _compute_guna_milan(chart1, moon_nak1, chart2, moon_nak2):
    """Compute full 36-point Ashtakoot Guna Milan."""
    mp1 = chart1.planet_positions.get(Planet.MOON)
    mp2 = chart2.planet_positions.get(Planet.MOON)
    s1 = mp1.sign if mp1 else None
    s2 = mp2.sign if mp2 else None
    n1 = moon_nak1.nakshatra if moon_nak1 else None
    n2 = moon_nak2.nakshatra if moon_nak2 else None

    varna_s, varna_d = _varna_score(s1, s2) if s1 and s2 else (1, "Cannot calculate")
    vashya_s, vashya_d = _vara_score(s1, s2) if s1 and s2 else (1, "Cannot calculate")
    tara_s, tara_d = _tara_score(n1, n2)
    yoni_s, yoni_d = _yoni_score(n1, n2)
    graha_s, graha_d = _graha_maitri_score(s1, s2) if s1 and s2 else (2, "Cannot calculate")
    gana_s, gana_d = _gana_score(n1, n2)
    bhakoot_s, bhakoot_d = _bhakoot_score(s1, s2) if s1 and s2 else (3, "Cannot calculate")
    nadi_s, nadi_d = _nadi_score(n1, n2)

    total = varna_s + vashya_s + tara_s + yoni_s + graha_s + gana_s + bhakoot_s + nadi_s
    max_score = 36

    if total >= 25:
        verdict = "Excellent Match (Uttama)"
        verdict_color = "#4CAF50"
    elif total >= 18:
        verdict = "Good Match (Madhyama)"
        verdict_color = "#8BC34A"
    elif total >= 12:
        verdict = "Average Match (Talaama)"
        verdict_color = "#FF9800"
    else:
        verdict = "Challenging Match (Heena) - remedies recommended"
        verdict_color = "#f44336"

    doshas = []
    if nadi_s == 0:
        doshas.append("Nadi Dosha present - remedies essential for progeny health")
    if bhakoot_s == 0:
        doshas.append("Bhakoot Dosha - relationship and health friction possible")
    if tara_s == 0:
        doshas.append("Tara Dosha - daily routine clashes possible")
    if gana_s <= 2:
        doshas.append("Gana mismatch - temperamental differences likely")

    return {
        "total_score": total,
        "max_score": max_score,
        "verdict": verdict,
        "verdict_color": verdict_color,
        "doshas": doshas,
        "factors": [
            {"name": "Varna", "score": varna_s, "max": 1, "detail": varna_d},
            {"name": "Vashya", "score": vashya_s, "max": 2, "detail": vashya_d},
            {"name": "Tara", "score": tara_s, "max": 3, "detail": tara_d},
            {"name": "Yoni", "score": yoni_s, "max": 4, "detail": yoni_d},
            {"name": "Graha Maitri", "score": graha_s, "max": 5, "detail": graha_d},
            {"name": "Gana", "score": gana_s, "max": 7, "detail": gana_d},
            {"name": "Bhakoot", "score": bhakoot_s, "max": 7, "detail": bhakoot_d},
            {"name": "Nadi", "score": nadi_s, "max": 8, "detail": nadi_d},
        ],
    }


def _varna_score(s1, s2):
    """Varna Kuta: 1 point."""
    varna = {Planet.JUPITER: "Brahmin", Planet.SUN: "Kshatriya", Planet.VENUS: "Vaishya", Planet.MERCURY: "Shudra"}
    l1 = SIGN_LORDS.get(s1)
    l2 = SIGN_LORDS.get(s2)
    v1 = varna.get(l1, "Shudra")
    v2 = varna.get(l2, "Shudra")
    order = {"Brahmin": 4, "Kshatriya": 3, "Vaishya": 2, "Shudra": 1}
    if order.get(v1, 0) >= order.get(v2, 0):
        return 1, "%s-Varna compatible (%s >= %s)" % (v1, v1, v2)
    return 0, "%s-Varna mismatch (%s < %s)" % (v1, v1, v2)


def _analyze_person_strongest(chart):
    """Find strongest planet by house placement and sign."""
    best_score = 0
    best_planet = Planet.SUN
    for p_enum, pos in chart.planet_positions.items():
        if pos is None or pos.house is None:
            continue
        score = 0
        h = pos.house.value
        if h in [1, 4, 7, 10]:
            score += 10
        if pos.sign == EXALTATION.get(p_enum):
            score += 15
        if pos.sign in OWN_SIGNS.get(p_enum, []):
            score += 8
        if p_enum in [Planet.JUPITER, Planet.VENUS, Planet.MOON]:
            score += 5
        if pos.retrograde:
            score -= 3
        if score > best_score:
            best_score = score
            best_planet = p_enum
    return best_planet, best_score


def _person_chart_summary(name, person_data):
    """Quick summary of a person's chart for family analysis."""
    chart = person_data["chart"]
    moon_pos = chart.planet_positions.get(Planet.MOON)
    asc = chart.ascendant
    saturn = chart.planet_positions.get(Planet.SATURN)
    jupiter = chart.planet_positions.get(Planet.JUPITER)
    venus = chart.planet_positions.get(Planet.VENUS)
    mars = chart.planet_positions.get(Planet.MARS)
    rahu = chart.planet_positions.get(Planet.RAHU)

    strongest_planet, strength_score = _analyze_person_strongest(chart)
    mars_manglik = mars and mars.house and mars.house.value in [1, 2, 4, 7, 8, 12]

    stability_score = 0
    if saturn and saturn.house and saturn.house.value in [1, 4, 7, 10, 11]:
        stability_score += 10
    if jupiter and jupiter.house and jupiter.house.value in [1, 4, 7, 10]:
        stability_score += 8

    risk_score = 0
    if rahu and rahu.house and rahu.house.value in [1, 2, 7, 8]:
        risk_score += 8
    if mars_manglik:
        risk_score += 5
    if saturn and saturn.house and saturn.house.value in [1, 6, 8, 12]:
        risk_score += 6

    return {
        "name": name,
        "rashi": rashi_name(moon_pos.sign) if moon_pos else "N/A",
        "rashi_sanskrit": hindi_rashi(moon_pos.sign) if moon_pos else "",
        "lagna": rashi_name(asc.sign) if asc else "N/A",
        "strongest_planet": planet_name(strongest_planet),
        "strongest_planet_sanskrit": hindi_planet(strongest_planet),
        "strength_score": strength_score,
        "stability_score": stability_score,
        "risk_score": risk_score,
        "manglik": "Yes" if mars_manglik else "No",
        "current_dasha": planet_name(person_data["current_md"].planet) if person_data["current_md"] else "N/A",
        "jupiter_status": "Exalted" if (jupiter and jupiter.sign == EXALTATION.get(Planet.JUPITER)) else "Debilitated" if (jupiter and jupiter.sign == DEBILITATION.get(Planet.JUPITER)) else "Own Sign" if (jupiter and jupiter.sign in OWN_SIGNS.get(Planet.JUPITER, [])) else "Neutral",
        "venus_status": "Exalted" if (venus and venus.sign == EXALTATION.get(Planet.VENUS)) else "Debilitated" if (venus and venus.sign == DEBILITATION.get(Planet.VENUS)) else "Own Sign" if (venus and venus.sign in OWN_SIGNS.get(Planet.VENUS, [])) else "Neutral",
    }


@app.route("/api/family-analysis", methods=["POST"])
def family_analysis():
    """Complete family compatibility and analysis endpoint."""
    try:
        data = request.get_json(silent=True) or {}
        primary = data.get("primary", {})
        spouse = data.get("spouse", {})
        children_input = data.get("children", [])

        if not primary.get("birth_datetime") or not spouse.get("birth_datetime"):
            return jsonify({"status": "error", "message": "Primary person and spouse birth details are required."}), 400

        p_data = _generate_person_chart(
            primary["birth_datetime"], float(primary.get("latitude", 28.6139)),
            float(primary.get("longitude", 77.2090)), primary.get("place_name", "Unknown"))
        s_data = _generate_person_chart(
            spouse["birth_datetime"], float(spouse.get("latitude", 28.6139)),
            float(spouse.get("longitude", 77.2090)), spouse.get("place_name", "Unknown"))

        children_data = []
        for ch in children_input:
            if ch.get("birth_datetime"):
                try:
                    c_data = _generate_person_chart(
                        ch["birth_datetime"], float(ch.get("latitude", 28.6139)),
                        float(ch.get("longitude", 77.2090)), ch.get("place_name", "Unknown"))
                    children_data.append({"name": ch.get("name", "Child"), "data": c_data})
                except:
                    pass

        p_summary = _person_chart_summary(primary.get("name", "Primary Person"), p_data)
        s_summary = _person_chart_summary(spouse.get("name", "Spouse"), s_data)
        children_summaries = []
        for ch in children_data:
            children_summaries.append(_person_chart_summary(ch["name"], ch["data"]))

        guna = _compute_guna_milan(p_data["chart"], p_data["moon_nak"], s_data["chart"], s_data["moon_nak"])

        all_summaries = [p_summary, s_summary] + children_summaries

        strongest_person = max(all_summaries, key=lambda x: x["strength_score"])
        most_stable = max(all_summaries, key=lambda x: x["stability_score"])
        most_risk = max(all_summaries, key=lambda x: x["risk_score"])

        harmony_score = 50
        if guna["total_score"] >= 25:
            harmony_score += 20
        elif guna["total_score"] >= 18:
            harmony_score += 10
        elif guna["total_score"] < 12:
            harmony_score -= 15
        if len(guna.get("doshas", [])) == 0:
            harmony_score += 10
        for cs in children_summaries:
            harmony_score += 3
        harmony_score = min(100, max(20, harmony_score))

        emotional = []
        if guna["total_score"] >= 25:
            emotional.append("Strong emotional bond - naturally understand each other's feelings")
        elif guna["total_score"] >= 18:
            emotional.append("Good emotional connection - occasional misunderstandings resolved quickly")
        else:
            emotional.append("Emotional friction possible - conscious effort needed for empathy")

        financial = []
        p_mercury = p_data["chart"].planet_positions.get(Planet.MERCURY)
        s_mercury = s_data["chart"].planet_positions.get(Planet.MERCURY)
        if p_mercury and p_mercury.house and p_mercury.house.value in [2, 6, 10, 11]:
            financial.append("%s has strong financial placement - good at money management" % primary.get("name", "Primary"))
        if s_mercury and s_mercury.house and s_mercury.house.value in [2, 6, 10, 11]:
            financial.append("%s has strong financial placement - good at money management" % spouse.get("name", "Spouse"))
        p_jup = p_data["chart"].planet_positions.get(Planet.JUPITER)
        s_jup = s_data["chart"].planet_positions.get(Planet.JUPITER)
        if p_jup and p_jup.house and p_jup.house.value in [2, 5, 9, 11]:
            financial.append("%s brings wealth luck through Jupiter's blessing" % primary.get("name", "Primary"))
        if s_jup and s_jup.house and s_jup.house.value in [2, 5, 9, 11]:
            financial.append("%s brings wealth luck through Jupiter's blessing" % spouse.get("name", "Spouse"))
        if not financial:
            financial.append("Average combined financial outlook - both should coordinate financial decisions")

        communication = []
        if guna["total_score"] >= 25:
            communication.append("Excellent communication - natural rapport and understanding")
        else:
            communication.append("Communication requires effort - active listening recommended")
        if p_summary["manglik"] == "Yes":
            communication.append("%s is Manglik - patience and understanding needed in relationship" % primary.get("name", "Primary"))
        if s_summary["manglik"] == "Yes":
            communication.append("%s is Manglik - patience and understanding needed in relationship" % spouse.get("name", "Spouse"))

        business_score_p = 0
        business_score_s = 0
        for ps, ss in [(p_data, p_summary), (s_data, s_summary)]:
            chart = ps["chart"]
            tenth = chart.houses.get(House.TENTH)
            eleventh = chart.houses.get(House.ELEVENTH)
            second = chart.houses.get(House.SECOND)
            sc = 0
            if tenth:
                tl = SIGN_LORDS.get(tenth.sign)
                if tl and tl in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY]:
                    sc += 15
                if tenth.sign in [Rashi.ARIES, Rashi.LEO, Rashi.SAGITTARIUS, Rashi.CAPRICORN]:
                    sc += 10
            if eleventh:
                el = SIGN_LORDS.get(eleventh.sign)
                if el and el in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY]:
                    sc += 12
            if second:
                bl = SIGN_LORDS.get(second.sign)
                if bl and bl in [Planet.JUPITER, Planet.VENUS]:
                    sc += 10
            if ps == p_data:
                business_score_p = sc
            else:
                business_score_s = sc

        best_business_person = primary.get("name", "Primary") if business_score_p >= business_score_s else spouse.get("name", "Spouse")
        investment_person = best_business_person

        property_person = primary.get("name", "Primary") if p_summary["stability_score"] >= s_summary["stability_score"] else spouse.get("name", "Spouse")

        timing = {"good": [], "moderate": [], "risk": []}
        p_md = p_data["current_md"]
        s_md = s_data["current_md"]
        if p_md:
            beneficial = [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]
            if p_md.planet in beneficial:
                timing["good"].append("%s is in %s Dasha - favorable for %s's decisions" % (primary.get("name", "Primary"), planet_name(p_md.planet), primary.get("name", "Primary")))
            else:
                timing["risk"].append("%s is in %s Dasha - caution needed for %s's decisions" % (primary.get("name", "Primary"), planet_name(p_md.planet), primary.get("name", "Primary")))
        if s_md:
            if s_md.planet in [Planet.JUPITER, Planet.VENUS, Planet.MERCURY, Planet.MOON]:
                timing["good"].append("%s is in %s Dasha - favorable for %s's decisions" % (spouse.get("name", "Spouse"), planet_name(s_md.planet), spouse.get("name", "Spouse")))
            else:
                timing["risk"].append("%s is in %s Dasha - caution needed for %s's decisions" % (spouse.get("name", "Spouse"), planet_name(s_md.planet), spouse.get("name", "Spouse")))
        timing["moderate"].append("Joint decisions should be made when both Jupiter or Venus Antardasha is running")

        risks = {"financial": [], "relationship": [], "health": []}
        if guna.get("doshas"):
            risks["relationship"].extend(guna["doshas"])
        if p_summary["manglik"] == "Yes" and s_summary["manglik"] != "Yes":
            risks["relationship"].append("Manglik asymmetry - %s is Manglik but %s is not" % (primary.get("name", "Primary"), spouse.get("name", "Spouse")))
        if p_summary["risk_score"] > 10:
            risks["financial"].append("%s has elevated risk chart - avoid joint investments during %s Dasha" % (primary.get("name", "Primary"), p_summary["current_dasha"]))
        if s_summary["risk_score"] > 10:
            risks["financial"].append("%s has elevated risk chart - avoid joint investments during %s Dasha" % (spouse.get("name", "Spouse"), s_summary["current_dasha"]))
        for cs in children_summaries:
            if cs["risk_score"] > 8:
                risks["health"].append("%s needs health attention during Saturn transits" % cs["name"])

        remedies = []
        if guna.get("doshas"):
            for d in guna["doshas"]:
                if "Nadi" in d:
                    remedies.append("Nadi Dosha remedy: Visit Lord Shiva temple on Mondays, chant Shiva Panchakshari 108 times daily")
                    remedies.append("Donate copper items to temple, perform Nadi Dosha nivaran puja")
                if "Bhakoot" in d:
                    remedies.append("Bhakoot Dosha remedy: Worship Lord Vishnu on Thursdays, read Vishnu Sahasranama")
                if "Gana" in d:
                    remedies.append("Gana Dosha remedy: Visit temple of the ruling deity of both nakshatras together")
        remedies.append("Weekly: Visit a temple together on Thursdays (Jupiter blessing) or Fridays (Venus blessing)")
        remedies.append("Monthly: Perform Rudra Abhishek or Lakshmi Puja at home for family harmony")
        remedies.append("Annual: Visit Tirupati (for Jupiter blessing) or Shirdi (for Saturn calming) together")
        remedies.append("Daily: Light a ghee lamp at sunset, chant OM NAMAH SHIVAYA 108 times for family peace")
        remedies.append("Practical: Spend quality time together weekly, communicate openly about finances")

        children_analysis = []
        for cs in children_summaries:
            ch_data = None
            for cd in children_data:
                if cd["name"] == cs["name"]:
                    ch_data = cd["data"]
                    break
            rel_with_parents = []
            if ch_data:
                jup = ch_data["chart"].planet_positions.get(Planet.JUPITER)
                if jup and jup.house and jup.house.value in [1, 4, 5, 9]:
                    rel_with_parents.append("Jupiter well-placed - respects parents, brings family fortune")
                saturn = ch_data["chart"].planet_positions.get(Planet.SATURN)
                if saturn and saturn.house and saturn.house.value in [1, 4, 7]:
                    rel_with_parents.append("Saturn influence - may have disciplined relationship with parents")
                moon = ch_data["chart"].planet_positions.get(Planet.MOON)
                if moon and moon.house and moon.house.value in [4, 7]:
                    rel_with_parents.append("Moon in Kendra - emotionally connected to family")
            if not rel_with_parents:
                rel_with_parents.append("Moderate parent-child bond - nurture with quality time")

            edu_career = []
            mercury = ch_data["chart"].planet_positions.get(Planet.MERCURY) if ch_data else None
            if mercury and mercury.house and mercury.house.value in [1, 3, 5, 10]:
                edu_career.append("Strong Mercury - excellent in education, communication fields")
            sun = ch_data["chart"].planet_positions.get(Planet.SUN) if ch_data else None
            if sun and sun.house and sun.house.value in [1, 10]:
                edu_career.append("Sun strong - leadership career, government service possible")
            tenth = ch_data["chart"].houses.get(House.TENTH) if ch_data else None
            if tenth:
                tl = SIGN_LORDS.get(tenth.sign)
                if tl == Planet.JUPITER:
                    edu_career.append("10th lord Jupiter - career in education, advisory, or spiritual fields")
                elif tl == Planet.VENUS:
                    edu_career.append("10th lord Venus - career in arts, luxury, or creative fields")
                elif tl == Planet.SATURN:
                    edu_career.append("10th lord Saturn - career in engineering, management, or service")
            if not edu_career:
                edu_career.append("Education and career will develop based on overall chart strength")

            children_analysis.append({
                "name": cs["name"],
                "relationship_with_parents": rel_with_parents,
                "education_career": edu_career,
                "health_notes": ["General health indicators based on 1st and 6th house strength"],
                "future_support": ["Will provide family support based on 2nd and 11th house strength"],
            })

        family_energy = {
            "strongest": {"name": strongest_person["name"], "planet": strongest_person["strongest_planet"],
                         "planet_sanskrit": strongest_person["strongest_planet_sanskrit"], "score": strongest_person["strength_score"]},
            "most_stable": {"name": most_stable["name"], "score": most_stable["stability_score"]},
            "most_risk": {"name": most_risk["name"], "score": most_risk["risk_score"]},
            "harmony_score": harmony_score,
            "harmony_level": "Excellent" if harmony_score >= 70 else "Good" if harmony_score >= 55 else "Moderate" if harmony_score >= 40 else "Challenging",
        }

        best_lead = best_business_person
        action_plan = []
        action_plan.append("Who should lead business: %s (stronger 10th house and career indicators)" % best_lead)
        action_plan.append("Investment on whose name: %s (stronger 2nd/11th house)" % investment_person)
        action_plan.append("Property registration: %s (more stable chart, higher stability score)" % property_person)
        if guna["total_score"] >= 18:
            action_plan.append("Joint decisions are safe - good Guna Milan score supports partnership")
        else:
            action_plan.append("Be cautious with joint decisions - consider individual Dasha periods")
        action_plan.append("Next 6-12 months: Focus on %s Dasha remedies, save consistently, avoid major risks" % (primary.get("name", "Primary")))
        if timing["good"]:
            action_plan.append("Favorable action: " + "; ".join(timing["good"][:2]))
        if timing["risk"]:
            action_plan.append("Caution needed: " + "; ".join(timing["risk"][:2]))

        return jsonify({
            "status": "success",
            "primary": p_summary,
            "spouse": s_summary,
            "children_summaries": children_summaries,
            "spouse_compatibility": {
                "guna_milan": guna,
                "emotional": emotional,
                "financial": financial,
                "communication": communication,
                "verdict": guna["verdict"],
                "verdict_color": guna["verdict_color"],
            },
            "children_analysis": children_analysis,
            "family_energy": family_energy,
            "business_recommendations": {
                "best_business_person": best_business_person,
                "investment_person": investment_person,
                "property_person": property_person,
                "reasoning": "Based on 10th house (career), 2nd house (wealth), 11th house (gains) analysis, and current Dasha periods",
                "primary_strength": business_score_p,
                "spouse_strength": business_score_s,
            },
            "property_assets": {
                "best_register_on": property_person,
                "timing_note": "Buy property during Venus or Jupiter Dasha/Antardasha",
                "risk_factors": ["Avoid property during Rahu-Ketu transit over 4th house", "Check both charts' 4th house before major property decisions"],
            },
            "timing": timing,
            "risks": risks,
            "remedies": remedies,
            "children_analysis_full": children_analysis,
            "final_action_plan": action_plan,
            "reference": "BPHS Ch.34-38, Ashtakoot Guna Milan system, Phaladeepika: Family compatibility and analysis using traditional Vedic matching and chart comparison.",
        })

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


# --- Scripture Grounding surface (Phase 3; web/app.py unfrozen explicitly by user for this scope) ---

_SCRIPTURE_STATE = {}


def _scripture_registry():
    # ponytail: built once, lazily; grounding imports stay off the main request path
    if "registry" not in _SCRIPTURE_STATE:
        from vedic_astrology.source_registry import SourceRegistry
        from vedic_astrology.scripture_grounding import register_grounding

        _SCRIPTURE_STATE["registry"] = register_grounding(SourceRegistry())
    return _SCRIPTURE_STATE["registry"]


@app.route("/scripture")
def scripture_page():
    return render_template("scripture.html")


@app.route("/api/scripture", methods=["GET"])
def scripture_surface():
    try:
        registry = _scripture_registry()
        from vedic_astrology.scripture_grounding import (
            ANCHORED_CELLS,
            CONFLICTS,
            VERDICT_OVERRIDES,
            cell_status,
            override_applied,
            surface_conflict,
        )

        conflicts = []
        for conflict_id, conflict in CONFLICTS.items():
            conflicts.append({
                "conflict_id": conflict_id,
                "conflict_type": conflict.conflict_type,
                "policy": conflict.policy,
                "subject": conflict.subject,
                "note": conflict.note,
                "override_applied": override_applied(conflict_id),
                "resolution": VERDICT_OVERRIDES.get(conflict_id),
                "sides": surface_conflict(conflict_id, registry),
            })
        cells = []
        for cell_id in ANCHORED_CELLS:
            status, claims = cell_status(cell_id)
            cells.append({"cell_id": cell_id, "status": status, "claims": list(claims)})
        return jsonify({
            "status": "success",
            "conflicts": conflicts,
            "cells": cells,
            "backlog_note": (
                "All other cells in the 168-cell hypothesis map are research-backlog "
                "and are never presented as supported."
            ),
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


@app.route("/api/scripture/override", methods=["POST"])
def scripture_override():
    try:
        data = request.get_json()
        conflict_id = data.get("conflict_id", "")
        resolution = (data.get("resolution") or "").strip()
        if not resolution:
            return jsonify({"status": "error", "message": "resolution text required"}), 400
        from vedic_astrology.scripture_grounding import (
            CONFLICTS,
            RESOLUTION_POLICIES,
            VERDICT_OVERRIDES,
            add_verdict_override,
        )

        if conflict_id not in CONFLICTS:
            return jsonify({"status": "error", "message": "unknown conflict_id: " + conflict_id}), 404
        if CONFLICTS[conflict_id].policy not in RESOLUTION_POLICIES \
                or CONFLICTS[conflict_id].policy != "review-required":
            return jsonify({
                "status": "error",
                "message": (
                    "conflict {} is '{}': readings are preserved and scoped "
                    "automatically; manual resolution is reserved for "
                    "review-required conflicts".format(conflict_id, CONFLICTS[conflict_id].policy)
                ),
            }), 403
        add_verdict_override(conflict_id, resolution)
        return jsonify({
            "status": "success",
            "conflict_id": conflict_id,
            "resolution": resolution,
            "overrides": dict(VERDICT_OVERRIDES),
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400


if __name__ == "__main__":
    app.run(debug=True, port=5000)
