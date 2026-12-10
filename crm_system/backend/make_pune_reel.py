"""Pune fresh-week data reel — 3 flat-design scenes, voice + music.

  py make_pune_reel.py            ~20s 1080x1920 reel
  py make_pune_reel.py --selfcheck

Writes reels/pune_week_reel.mp4
Backgrounds are original PIL flat-design art (no photos, no rights issues).
"""
import asyncio
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKEND = Path(__file__).resolve().parent
REELS = BACKEND / "reels"
W, H, FPS = 1080, 1920, 30
FLOOR_Y = 1080
FONT_B = "C:/Windows/Fonts/segoeuib.ttf"
FONT_R = "C:/Windows/Fonts/segoeui.ttf"
VOICE = "en-IN-NeerjaNeural"

GREEN = (120, 230, 170)
MUTED = (150, 180, 200)
WHITE = (255, 255, 255)
PANEL = (10, 16, 30)
BLUE = (96, 168, 250)
PANEL_Y = 1150

_fonts: dict = {}


def f(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT_B if bold else FONT_R, size)
    return _fonts[key]


def vgrad(d: ImageDraw.ImageDraw, y0: int, y1: int, c1, c2) -> None:
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(c1, c2)))


def floor(d: ImageDraw.ImageDraw, color=(216, 188, 152)) -> None:
    d.rectangle((0, FLOOR_Y, W, H), fill=color)
    for x in range(0, W + 140, 140):
        d.line([(x, FLOOR_Y), (x - 60, H)], fill=tuple(max(0, c - 14) for c in color), width=3)


def brand(d: ImageDraw.ImageDraw, sub: str) -> None:
    d.rounded_rectangle((50, 50, 640, 175), radius=62, fill=(12, 22, 32))
    d.text((92, 70), "RENT WISELY", font=f(44), fill=GREEN)
    d.text((92, 128), sub, font=f(30, False), fill=MUTED)


def panel(d: ImageDraw.ImageDraw) -> None:
    d.rectangle((0, PANEL_Y, W, H), fill=PANEL)
    d.rectangle((0, PANEL_Y, W, PANEL_Y + 6), fill=GREEN)


def chip(d: ImageDraw.ImageDraw, x: int, y: int, label: str, color=GREEN, size=40) -> int:
    w = int(d.textlength(label, font=f(size))) + 56
    d.rounded_rectangle((x, y, x + w, y + 76), radius=38, outline=color, width=4)
    d.text((x + 28, y + 18), label, font=f(size), fill=color)
    return x + w + 20


def bust(d: ImageDraw.ImageDraw, cx: int, head_cy: int, skin, cloth, r=52) -> None:
    d.rounded_rectangle((cx - 70, head_cy + r - 12, cx + 70, 990), radius=44, fill=cloth)
    d.ellipse((cx - r, head_cy - r, cx + r, head_cy + r), fill=skin)


def figure(d: ImageDraw.ImageDraw, cx: int, base: int, skin, cloth, bun=False, dress=False) -> None:
    hr, head_cy = 56, base - 340
    if dress:
        d.polygon([(cx - 66, head_cy + 44), (cx + 66, head_cy + 44),
                   (cx + 100, base), (cx - 100, base)], fill=cloth)
    else:
        d.rounded_rectangle((cx - 68, head_cy + 40, cx + 68, base), radius=40, fill=cloth)
    if bun:
        d.ellipse((cx + 34, head_cy - 74, cx + 96, head_cy - 12), fill=(52, 38, 34))
    d.ellipse((cx - hr, head_cy - hr, cx + hr, head_cy + hr), fill=skin)


def plant(d: ImageDraw.ImageDraw, x: int, base: int) -> None:
    d.rounded_rectangle((x, base - 170, x + 150, base), radius=18, fill=(198, 120, 90))
    d.ellipse((x + 10, base - 330, x + 90, base - 150), fill=(76, 150, 90))
    d.ellipse((x + 60, base - 360, x + 145, base - 170), fill=(92, 168, 104))
    d.ellipse((x - 20, base - 280, x + 60, base - 140), fill=(64, 134, 80))


def frames_art(d: ImageDraw.ImageDraw, boxes) -> None:
    for bx in boxes:
        d.rectangle(bx, fill=(246, 238, 224), outline=(90, 70, 55), width=10)
        x0, y0, x1, y1 = bx
        d.ellipse((x0 + 30, y0 + 30, x1 - 30, y1 - 30), fill=(226, 158, 120))


# ── Scene 1: supply surge ────────────────────────────────────────
def scene_supply() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, 0, FLOOR_Y, (252, 246, 236), (240, 226, 206))
    floor(d)
    d.polygon([(110, FLOOR_Y), (500, FLOOR_Y), (620, 1420), (40, 1420)], fill=(232, 208, 172))
    # window + sunlight
    d.rounded_rectangle((110, 260, 470, 740), radius=24, fill=(186, 224, 240), outline=(90, 70, 55), width=14)
    d.ellipse((310, 320, 410, 420), fill=(255, 236, 170))
    d.ellipse((150, 390, 260, 450), fill=WHITE)
    d.ellipse((210, 365, 305, 425), fill=WHITE)
    d.line([(290, 260), (290, 740)], fill=(90, 70, 55), width=10)
    d.line([(110, 500), (470, 500)], fill=(90, 70, 55), width=10)
    d.rounded_rectangle((55, 235, 135, 790), radius=32, fill=(226, 158, 120))
    d.rounded_rectangle((445, 235, 525, 790), radius=32, fill=(226, 158, 120))
    # art above sofa
    frames_art(d, [(640, 300, 800, 480), (845, 350, 975, 480)])
    # sofa
    d.rounded_rectangle((580, 700, 1010, 1010), radius=40, fill=(46, 140, 132))
    d.rounded_rectangle((550, 880, 1040, 1060), radius=40, fill=(58, 158, 148))
    d.rounded_rectangle((615, 735, 780, 885), radius=28, fill=(96, 190, 178))
    d.rounded_rectangle((810, 735, 975, 885), radius=28, fill=(96, 190, 178))
    d.rectangle((585, 1050, 615, 1095), fill=(70, 50, 40))
    d.rectangle((975, 1050, 1005, 1095), fill=(70, 50, 40))
    # rug + plant
    d.ellipse((130, 960, 690, 1150), fill=(234, 208, 180), outline=(212, 182, 152), width=6)
    plant(d, 150, 1075)
    brand(d, "PUNE  ·  FRESH WEEK DATA  ·  NOV 27 – DEC 4")
    # panel
    panel(d)
    d.text((70, 1175), "219", font=f(300), fill=GREEN)
    d.text((70, 1450), "NEW RENTALS IN PUNE", font=f(76), fill=WHITE)
    d.text((70, 1552), "posted in the last 7 days", font=f(44, False), fill=MUTED)
    x = chip(d, 70, 1650, "80 FLATS", GREEN)
    chip(d, x, 1650, "111 FLATMATES", GREEN)
    x = chip(d, 70, 1750, "21 ROOMS", BLUE)
    chip(d, x, 1750, "7 PG", BLUE)
    return img


# ── Scene 2: flatmates beat flats ────────────────────────────────
def scene_flatmate() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, 0, FLOOR_Y, (238, 243, 247), (220, 229, 240))
    floor(d, (210, 190, 164))
    frames_art(d, [(140, 300, 300, 470), (345, 350, 475, 470)])
    plant(d, 880, 1075)
    # lamp
    d.line([(90, 640), (90, 1060)], fill=(70, 70, 80), width=12)
    d.polygon([(40, 640), (140, 640), (122, 520), (58, 520)], fill=(255, 214, 130))
    # sofa + 3 flatmates
    d.rounded_rectangle((520, 690, 1040, 1000), radius=40, fill=(52, 80, 140))
    bust(d, 645, 615, (236, 198, 168), (226, 110, 100))
    bust(d, 790, 595, (214, 170, 138), (240, 180, 90))
    bust(d, 935, 620, (240, 208, 180), (110, 170, 150))
    d.rounded_rectangle((500, 940, 1060, 1075), radius=44, fill=(66, 98, 164))
    d.rounded_rectangle((500, 940, 570, 1075), radius=34, fill=(52, 80, 140))
    d.rounded_rectangle((990, 940, 1060, 1075), radius=34, fill=(52, 80, 140))
    d.rectangle((530, 1065, 560, 1105), fill=(70, 50, 40))
    d.rectangle((1000, 1065, 1030, 1105), fill=(70, 50, 40))
    d.ellipse((150, 980, 660, 1150), fill=(226, 206, 186), outline=(206, 184, 164), width=6)
    brand(d, "PUNE  ·  FLATMATE CITY  ·  LAST 7 DAYS")
    # panel with bars
    panel(d)
    d.text((70, 1185), "FLATMATES BEAT FLATS", font=f(70), fill=WHITE)
    # bar 1
    d.text((70, 1310), "FLATMATE OPENINGS", font=f(38, False), fill=MUTED)
    d.rounded_rectangle((70, 1370, 1010, 1450), radius=16, fill=(26, 38, 58))
    d.rounded_rectangle((70, 1370, 1010, 1450), radius=16, fill=GREEN)
    d.text((985, 1382), "111", font=f(52), fill=(10, 26, 20), anchor="rm")
    # bar 2
    d.text((70, 1510), "FULL FLATS", font=f(38, False), fill=MUTED)
    w2 = int(940 * 80 / 111)
    d.rounded_rectangle((70, 1570, 1010, 1650), radius=16, fill=(26, 38, 58))
    d.rounded_rectangle((70, 1570, 70 + w2, 1650), radius=16, fill=BLUE)
    d.text((70 + w2 - 25, 1582), "80", font=f(52), fill=(10, 20, 34), anchor="rm")
    d.text((70, 1720), "More people want roommates than full flats.", font=f(42, False), fill=MUTED)
    d.text((70, 1790), "111 openings · 80 flats · 21 rooms · 7 PG", font=f(38), fill=GREEN)
    return img


# ── Scene 3: female wedge ────────────────────────────────────────
def scene_female() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    vgrad(d, 0, FLOOR_Y, (250, 239, 241), (240, 222, 231))
    floor(d, (214, 192, 170))
    frames_art(d, [(130, 310, 290, 480)])
    plant(d, 890, 1075)
    # two female flatmates with keys
    figure(d, 380, 1065, (240, 204, 176), (196, 96, 130), bun=True, dress=True)
    figure(d, 660, 1065, (226, 184, 152), (112, 140, 190), bun=True)
    # keys in hand
    d.ellipse((720, 810, 764, 854), outline=(240, 190, 60), width=8)
    d.rectangle((742, 828, 800, 846), fill=(240, 190, 60))
    d.rectangle((786, 846, 800, 864), fill=(240, 190, 60))
    d.ellipse((150, 980, 640, 1150), fill=(238, 214, 220), outline=(218, 192, 200), width=6)
    brand(d, "PUNE  ·  FEMALE FLATMATE DEMAND  ·  7 DAYS")
    # panel
    panel(d)
    d.text((70, 1180), "FEMALE OPENINGS DOMINATE", font=f(64), fill=WHITE)
    d.text((70, 1280), "58", font=f(180), fill=GREEN)
    w58 = d.textlength("58", font=f(180))
    d.text((95 + w58, 1385), "FEMALE", font=f(66), fill=GREEN)
    d.text((70, 1500), "36 MALE", font=f(66), fill=MUTED)
    x = chip(d, 560, 1290, "HINJEWADI 18", GREEN, 36)
    chip(d, 560, 1390, "KOTHRUD 10", GREEN, 36)
    d.text((70, 1640), "Hinjewadi alone has 18 female openings.", font=f(44, False), fill=MUTED)
    d.text((70, 1720), "Kothrud has 10. Both posted this week.", font=f(44, False), fill=MUTED)
    d.rounded_rectangle((70, 1795, 1010, 1885), radius=44, fill=GREEN)
    d.text((540, 1817), 'DM "FLAT" + CITY · 5 NUMBERS ₹500', font=f(44), fill=(8, 26, 20), anchor="ma")
    return img


# ── Build ────────────────────────────────────────────────────────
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


def render(scenes: list[Path], voice: Path, music: Path, scene_dur: float, total: float, out: Path) -> None:
    o1 = round(scene_dur - 0.5, 2)
    o2 = round(2 * scene_dur - 1.0, 2)
    # gentle pan per scene (fixed output size, safe for xfade)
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
    for fn in (scene_supply, scene_flatmate, scene_female):
        img = fn()
        assert img.size == (W, H), f"{fn.__name__} size"
        px = img.load()
        assert px[20, PANEL_Y + 40] == PANEL, f"{fn.__name__} panel"
        assert px[60, 90] == (12, 22, 32), f"{fn.__name__} brand pill"
    print("selfcheck ok (3 scenes render, panel + brand present)")


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        selfcheck()
        sys.exit()

    REELS.mkdir(exist_ok=True)
    paths = []
    for name, fn in [("supply", scene_supply), ("flatmate", scene_flatmate), ("female", scene_female)]:
        p = REELS / f"pune_{name}.png"
        fn().save(p)
        paths.append(p)
        print(f"scene: {p.name}")

    voice = REELS / "pune_voice.mp3"
    script = ("Pune had a monster week. Two hundred nineteen new rentals in seven days. "
              "Flatmates beat flats. One hundred eleven openings against eighty. "
              "Female openings led the way. Fifty eight against thirty six. "
              "Hinjewadi alone has eighteen. Kothrud has ten. "
              "Rent Wisely. DM flat with your city. "
              "Five verified owner numbers for five hundred rupees.")
    tts(script, voice)
    v_dur = probe(voice)
    scene_dur = max(7.0, v_dur / 3 + 0.5)
    total = round(3 * scene_dur - 1.0, 2)
    print(f"voice: {v_dur:.1f}s -> scene {scene_dur:.1f}s, total {total:.1f}s")

    music = REELS / "pune_music.wav"
    make_music(music, total)

    out = REELS / "pune_week_reel.mp4"
    render(paths, voice, music, scene_dur, total, out)
    print(f"reel:  {out}  ({out.stat().st_size / 1e6:.1f} MB, {probe(out):.1f}s)")
