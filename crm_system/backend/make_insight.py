"""Data-only insight cards. No photos, no third-party assets — every number comes from the CRM.

  py make_insight.py rent 2BHK
  py make_insight.py flatmate pune
  py make_insight.py mix bangalore --story
  py make_insight.py owners delhi
  py make_insight.py --selfcheck

Writes cards/<name>.png at 1080x1350 (feed) or 1080x1920 (--story).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # ₹ in the console

BACKEND = Path(__file__).resolve().parent
CARDS = BACKEND / "cards"
FONT = Path("C:/Windows/Fonts/segoeuib.ttf")
FONT_REG = Path("C:/Windows/Fonts/segoeui.ttf")
INK, WHITE, GREY, MINT = (11, 15, 20), (255, 255, 255), (150, 158, 168), (120, 230, 170)
SIZES = {"feed": (1080, 1350), "story": (1080, 1920)}


def rows(sql: str, **params) -> list[tuple]:
    sys.path.insert(0, str(BACKEND))
    from dotenv import load_dotenv
    load_dotenv(BACKEND / ".env")
    from sqlalchemy import text
    from database import SessionLocal
    with SessionLocal() as db:
        return db.execute(text(sql), params).all()


def total() -> int:
    return rows("SELECT count(*) FROM rental_listings")[0][0]


def card_rent(bhk: str) -> dict:
    data = rows("""SELECT city, percentile_cont(0.5) WITHIN GROUP (ORDER BY rent)::int AS med,
                          count(*) AS n
                   FROM rental_listings
                   WHERE rent IS NOT NULL AND upper(bhk) = upper(:bhk)
                   GROUP BY city HAVING count(*) >= 5 ORDER BY med DESC""", bhk=bhk)
    return {
        "kicker": "RENT REALITY",
        "title": f"What a {bhk.upper()} actually costs",
        "sub": "Median asking rent, live listings",
        "rows": [(c.title(), f"\u20b9{m:,}", m) for c, m, _ in data],
    }


def card_flatmate(city: str) -> dict:
    data = rows("""SELECT gender_pref, count(*) FROM rental_listings
                   WHERE listing_type = 'flatmate' AND city = :city
                   GROUP BY gender_pref ORDER BY 2 DESC""", city=city)
    counts = dict(data)
    n = sum(counts.values()) or 1
    female_pct = round(100 * counts.get("female", 0) / n)
    return {
        "kicker": "FLATMATE SPLIT",
        "title": f"{city.title()}: {female_pct}% of flatmates are female",
        "sub": f"Who the rooms are advertised for \u00b7 {n} listings",
        "rows": [(g.title(), str(v), v) for g, v in data],
    }


def card_mix(city: str) -> dict:
    data = rows("""SELECT listing_type, count(*) FROM rental_listings
                   WHERE city = :city GROUP BY listing_type ORDER BY 2 DESC""", city=city)
    n = sum(v for _, v in data)
    return {
        "kicker": "SUPPLY MIX",
        "title": f"{city.title()}: what's actually available",
        "sub": f"{n} live listings by type",
        "rows": [(t.title(), str(v), v) for t, v in data],
    }


def card_owners(city: str) -> dict:
    data = rows("""SELECT posted_by, count(*) FROM rental_listings
                   WHERE city = :city GROUP BY posted_by ORDER BY 2 DESC""", city=city)
    known = [(k, v) for k, v in data if k != "unknown"]
    n = sum(v for _, v in known) or 1
    pct = round(100 * dict(known).get("owner", 0) / n)
    return {
        "kicker": "NO BROKERAGE",
        "title": f"{pct}% of {city.title()} listings are direct from owners",
        "sub": f"Broker vs owner posts \u00b7 {n} classified listings",
        "rows": [(k.title(), str(v), v) for k, v in data],
    }


def wrap(d, text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if d.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return lines + ([line] if line else [])


def render(card: dict, size: str = "feed") -> Image.Image:
    W, H = SIZES[size]
    pad = 84
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    kick = ImageFont.truetype(str(FONT), 34)
    title = ImageFont.truetype(str(FONT), 78)
    sub = ImageFont.truetype(str(FONT_REG), 38)
    label = ImageFont.truetype(str(FONT_REG), 46)
    value = ImageFont.truetype(str(FONT), 52)
    foot = ImageFont.truetype(str(FONT_REG), 30)

    d.rectangle((pad, 96, pad + 92, 106), fill=MINT)
    d.text((pad, 130), card["kicker"], font=kick, fill=MINT)

    y = 200
    for line in wrap(d, card["title"], title, W - pad * 2):
        d.text((pad, y), line, font=title, fill=WHITE)
        y += 92
    d.text((pad, y + 8), card["sub"], font=sub, fill=GREY)

    rows_ = card["rows"]
    top, bottom = max(int(H * 0.38), y + 110), H - 250
    step = (bottom - top) / max(len(rows_), 1)
    peak = max((v for _, _, v in rows_), default=1) or 1

    for i, (name, shown, v) in enumerate(rows_):
        ry = int(top + i * step)
        d.text((pad, ry), name, font=label, fill=WHITE)
        d.text((W - pad - d.textlength(shown, font=value), ry - 6), shown, font=value, fill=MINT)
        bar_w = max(10, int((W - pad * 2) * v / peak))
        d.rounded_rectangle((pad, ry + 62, pad + bar_w, ry + 78), radius=8, fill=MINT)
        d.rounded_rectangle((pad + bar_w, ry + 62, W - pad, ry + 78), radius=8,
                            fill=(28, 34, 42))

    d.text((pad, H - 150), f"Source: Rent Wisely CRM \u00b7 {total()} live listings", font=foot, fill=GREY)
    d.text((pad, H - 100), "rentwisely", font=foot, fill=MINT)
    return img


def selfcheck() -> None:
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f = ImageFont.truetype(str(FONT_REG), 40)
    assert wrap(d, "short", f, 900) == ["short"]
    assert len(wrap(d, "one two three four five six", f, 60)) > 1
    img = render({"kicker": "K", "title": "A fairly long headline that must wrap",
                  "sub": "s", "rows": [("a", "1", 1), ("b", "2", 2)]}, "feed")
    assert img.size == (1080, 1350)
    assert render({"kicker": "K", "title": "T", "sub": "s", "rows": [("a", "1", 1)]},
                  "story").size == (1080, 1920)
    print("selfcheck ok")


CARDS_BY_NAME = {
    "rent": lambda a: card_rent(a or "2BHK"),
    "flatmate": lambda a: card_flatmate(a or "pune"),
    "mix": lambda a: card_mix(a or "pune"),
    "owners": lambda a: card_owners(a or "bangalore"),
}

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--selfcheck" in sys.argv:
        selfcheck()
        sys.exit()
    if not args or args[0] not in CARDS_BY_NAME:
        raise SystemExit(__doc__)
    card = CARDS_BY_NAME[args[0]](args[1] if len(args) > 1 else None)
    CARDS.mkdir(exist_ok=True)
    name = "_".join(args)
    out = CARDS / f"{name}.png"
    render(card, "story" if "--story" in sys.argv else "feed").save(out)
    print(f"{out}  |  {card['title']}")
    for r in card["rows"]:
        print(f"   {r[0]:<14} {r[1]}")
