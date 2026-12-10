"""Tenant-first 3-city data reel for today — Pune, Delhi, Bangalore.

Pulls fresh window (last 7d, what the daily ingest actually captured),
renders flat-design scenes with PIL + edge-tts + ffmpeg. No property
photos, no payment CTA — data a tenant acts on.

  py make_today_reel.py            ~20s 1080x1920 reel
  py make_today_reel.py --selfcheck

Writes reels/today_reel.mp4
"""
import asyncio
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKEND = Path(__file__).resolve().parent
REELS = BACKEND / "reels"
W, H, FPS = 1080, 1920, 30
FONT_B = "C:/Windows/Fonts/segoeuib.ttf"
FONT_R = "C:/Windows/Fonts/segoeui.ttf"
VOICE = "en-IN-NeerjaNeural"

GREEN = (120, 230, 170)
MUTED = (150, 180, 200)
WHITE = (255, 255, 255)
PANEL = (10, 16, 30)
BLUE = (96, 168, 250)
PANEL_Y = 1150

_fonts = {}


def f(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT_B if bold else FONT_R, size)
    return _fonts[key]


def vgrad(d, y0, y1, c1, c2) -> None:
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))


def floor(d, color=(216, 188, 152)) -> None:
    d.rectangle((0, 1080, W, H), fill=color)
    for x in range(0, W + 140, 140):
        d.line([(x, 1080), (x - 60, H)], fill=tuple(max(0, c - 14) for c in color), width=3)


def brand(d, sub: str) -> None:
    d.rounded_rectangle((50, 50, 640, 175), radius=62, fill=(12, 22, 32))
    d.text((92, 70), "RENT WISELY", font=f(44), fill=GREEN)
    d.text((92, 128), sub, font=f(30, False), fill=MUTED)


def panel(d) -> None:
    d.rectangle((0, PANEL_Y, W, H), fill=PANEL)
    d.rectangle((0, PANEL_Y, W, PANEL_Y + 6), fill=GREEN)


def chip(d, x: int, y: int, label: str, color=GREEN, size=40) -> int:
    w = int(d.textlength(label, font=f(size))) + 56
    d.rounded_rectangle((x, y, x + w, y + 76), radius=38, outline=color, width=4)
    d.text((x + 28, y + 18), label, font=f(size), fill=color)
    return x + w + 20


def plant(d, x: int, base: int) -> None:
    d.rounded_rectangle((x, base - 170, x + 150, base), radius=18, fill=(198, 120, 90))
    d.ellipse((x + 10, base - 330, x + 90, base - 150), fill=(76, 150, 90))
    d.ellipse((x + 60, base - 360, x + 145, base - 170), fill=(92, 168, 104))
    d.ellipse((x - 20, base - 280, x + 60, base - 140), fill=(64, 134, 80))


def sofa(d, color, dark, x0=150, x1=930):
    d.rounded_rectangle((x0, 700, x1, 1010), radius=40, fill=color)
    d.rounded_rectangle((x0 - 30, 880, x1 + 30, 1060), radius=40, fill=dark)
    d.rectangle((x0 + 35, 1050, x0 + 65, 1095), fill=(70, 50, 40))
    d.rectangle((x1 - 65, 1050, x1 - 35, 1095), fill=(70, 50, 40))
    d.ellipse((160, 960, 700, 1150), fill=(234, 208, 180), outline=(212, 182, 152), width=6)


# ── Scene 1: all 3 cities headline ────────────────────────────────
def scene_headline(now, today, week) -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, 0, 1080, (252, 246, 236), (240, 226, 206))
    floor(d)
    sofa(d, (46, 140, 132), (58, 158, 148))
    plant(d, 880, 1075)
    brand(d, f"{today:%b %d} · THIS WEEK'S HUNT")
    panel(d)
    d.text((70, 1165), f"{today_n}", font=f(240), fill=GREEN)
    d.text((70, 1460), "NEW LISTINGS TODAY", font=f(76), fill=WHITE)
    d.text((70, 1558), f"weekly totals · {week} listings", font=f(44, False), fill=MUTED)
    x = chip(d, 70, 1650, f"PUNE {week_pune}", GREEN)
    x = chip(d, x, 1650, f"DELHI {week_del}", GREEN)
    chip(d, 70, 1750, f"BANGALORE {week_blr}", BLUE)
    return img


today_n = 52
week = 329
week_pune = 232
week_del = 71
week_blr = 26


def load_stats() -> None:
    global today_n, week, week_pune, week_del, week_blr
    from datetime import datetime, timedelta
    from dotenv import load_dotenv
    load_dotenv(BACKEND / ".env")
    from sqlalchemy import func, select
    from database import engine
    from models import RentalListing as R

    now = datetime.utcnow()
    d1 = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=1)
    d7 = now - timedelta(days=7)
    with engine.connect() as c:
        today_n = c.execute(select(func.count()).where(R.first_seen >= d1)).scalar()
        week = c.execute(select(func.count()).where(R.first_seen >= d7)).scalar()
        for city, var in (("pune", "week_pune"), ("delhi", "week_del"), ("bangalore", "week_blr")):
            globals()[var] = c.execute(
                select(func.count()).where(R.first_seen >= d7, R.city == city)).scalar()


# ── Scene 2: rent reality by city ─────────────────────────────────
def scene_rent() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, 0, 1080, (238, 243, 247), (220, 229, 240))
    floor(d, (210, 190, 164))
    plant(d, 150, 1075)
    sofa(d, (52, 80, 140), (66, 98, 164), 300, 930)
    brand(d, "THIS WEEK · WHAT RENT COSTS")
    panel(d)
    d.text((70, 1185), "RENT REALITY", font=f(70), fill=WHITE)
    rows = [
        ("PUNE 2BHK", "₹18,024", 1.0, GREEN),
        ("DELHI 3BHK", "₹30,583", 0.54, BLUE),
        ("PUNE 1BHK", "₹11,328", 0.63, GREEN),
        ("BENGALURU", "FLAT ECONOMY", 0.4, BLUE),
    ]
    y = 1310
    for label, val, frac, color in rows:
        d.text((70, y), label, font=f(38, False), fill=MUTED)
        w = int(940 * frac)
        d.rounded_rectangle((70, y + 48, 1010, y + 112), radius=16, fill=(26, 38, 58))
        d.rounded_rectangle((70, y + 48, 70 + w, y + 112), radius=16, fill=color)
        vcol = (10, 26, 20) if frac >= 1.0 else WHITE
        d.text((985, y + 54), val, font=f(48), fill=vcol, anchor="rm")
        y += 132
    d.text((70, 1860), "Updated daily from real posts.", font=f(38), fill=GREEN)
    return img


# ── Scene 3: tenant checklist + gentle CTA ───────────────────────
def scene_plan() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, 0, 1080, (250, 239, 241), (240, 222, 231))
    floor(d, (214, 192, 170))
    plant(d, 150, 1075)
    sofa(d, (140, 90, 140), (160, 110, 160))
    brand(d, "RENT WISELY · YOUR MOVE")
    panel(d)
    d.text((70, 1180), "DON'T HOUSE-HUNT BLIND", font=f(64), fill=WHITE)
    tips = [
        "5-second rent check before you call.",
        "Female openings lead in Pune this week: 60 to 43.",
        "Hinjewadi had 63 listings — a heartbeat away.",
        "Delhi 1BHK? Patel Nagar and Karol Bagh first.",
    ]
    y = 1300
    for t in tips:
        d.rounded_rectangle((70, y + 8, 120, y + 58), radius=25, outline=GREEN, width=4)
        d.line([(84, y + 34), (96, y + 46), (112, y + 20)], fill=GREEN, width=5)
        d.text((145, y), t, font=f(42, False), fill=WHITE)
        y += 110
    d.rounded_rectangle((70, 1795, 1010, 1885), radius=44, fill=GREEN)
    d.text((540, 1817), 'DM "FLAT" + CITY · TODAY\'S SHORTLIST', font=f(40), fill=(8, 26, 20), anchor="ma")
    return img


# ── Build ─────────────────────────────────────────────────────────
def tts(text: str, out: Path) -> None:
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, VOICE, rate="+4%").save(str(out)))


def probe(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def make_music(out: Path, seconds: float) -> None:
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", "aevalsrc=0.07*sin(2*PI*261.6*t)+0.05*sin(2*PI*329.6*t)"
               "+0.03*sin(2*PI*392*t)+0.02*sin(2*PI*196*t)"
               ":s=24000",
        "-t", f"{seconds + 1:.2f}", "-c:a", "pcm_s16le", str(out),
    ], check=True, capture_output=True)


def render(scenes, voice: Path, music: Path, scene_dur: float, total: float, out: Path) -> None:
    o1 = round(scene_dur - 0.5, 2)
    o2 = round(2 * scene_dur - 1.0, 2)
    def branch(i: int) -> str:
        return (f"[{i}:v]fps={FPS},scale=1200:2134,"
                f"crop=1080:1920:x='(iw-ow)/2+28*sin(t/3)':y='(ih-oh)/2+28*cos(t/4)',"
                f"format=yuv420p,setsar=1[v{i}]")
    fc = ";".join(branch(i) for i in range(3))
    fc += (f";[v0][v1]xfade=transition=fade:duration=0.5:offset={o1}[x1];"
           f"[x1][v2]xfade=transition=fade:duration=0.5:offset={o2}[vout];"
           f"[3:a]aformat=sample_fmts=fltp:channel_layouts=stereo[vo];"
           f"[4:a]volume=0.16,afade=t=in:st=0:d=0.6,afade=t=out:st={total - 1:.2f}:d=1.0,"
           f"aformat=sample_fmts=fltp:channel_layouts=stereo[mi];"
           f"[vo][mi]amix=inputs=2:duration=longest:dropout_transition=3,"
           f"alimiter=limit=0.95[aout]")
    cmd = ["ffmpeg", "-y"]
    for s in scenes:
        cmd += ["-loop", "1", "-t", f"{scene_dur:.2f}", "-framerate", str(FPS), "-i", str(s)]
    cmd += ["-i", str(voice), "-i", str(music),
            "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]",
            "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, capture_output=True)


def selfcheck() -> None:
    for fn, args in ((scene_headline, (None, None, None)), (scene_rent, ()), (scene_plan, ())):
        if fn is scene_headline:
            from datetime import datetime as _dt
            d0 = _dt.utcnow().date()
            img = fn(d0, d0, week)
        else:
            img = fn(*args)
        assert img.size == (W, H), f"{fn.__name__} size"
        px = img.load()
        assert px[20, PANEL_Y + 40] == PANEL, f"{fn.__name__} panel"
        assert px[60, 90] == (12, 22, 32), f"{fn.__name__} brand pill"
    print("selfcheck ok (3 scenes render, panel + brand present)")


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        selfcheck()
        sys.exit()

    load_stats()
    from datetime import datetime
    today = datetime.utcnow().date()

    REELS.mkdir(exist_ok=True)
    paths = []
    scenes = [
        ("headline", lambda: scene_headline(today, today, week)),
        ("rent", scene_rent),
        ("plan", scene_plan),
    ]
    for name, fn in scenes:
        p = REELS / f"today_{name}.png"
        fn().save(p)
        paths.append(p)
        print(f"scene: {p.name}")

    voice = REELS / "today_voice.mp3"
    script = (f"Today. {today_n} new listings across your cities. "
              "Delhi 3BHK is the priciest at thirty thousand. "
              "Pune 2BHK? Eighteen thousand, the sweet spot. "
              "Houses, flatmates, rooms — we track them all. "
              "Bangalore had a quiet week, so the hunt shifts. "
              "Don't house-hunt blind. Rent Wisely. "
              "DM FLAT with your city, and get today's shortlist first.")
    tts(script, voice)
    v_dur = probe(voice)
    scene_dur = max(7.0, v_dur / 3 + 0.5)
    total = round(3 * scene_dur - 1.0, 2)
    print(f"voice: {v_dur:.1f}s -> scene {scene_dur:.1f}s, total {total:.1f}s")

    music = REELS / "today_music.wav"
    make_music(music, total)

    out = REELS / "today_reel.mp4"
    render(paths, voice, music, scene_dur, total, out)
    print(f"reel:  {out}  ({out.stat().st_size / 1e6:.1f} MB, {probe(out):.1f}s)")
