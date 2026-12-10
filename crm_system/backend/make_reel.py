"""Build a 1080x1920 rental reel from a listing row: photo + text + voiceover.

  py make_reel.py 299                 one listing by id
  py make_reel.py 299 --music bed.mp3  add a royalty-free bed at 12% volume
  py make_reel.py --selfcheck          layout maths only, no network/ffmpeg

Needs: ffmpeg on PATH, Pillow, edge-tts. Writes reels/reel_<id>.mp4.
"""
import asyncio
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BACKEND = Path(__file__).resolve().parent
REELS = BACKEND / "reels"
W, H, FPS, SECONDS = 1080, 1920, 30, 15
FONT = Path("C:/Windows/Fonts/segoeuib.ttf")
FONT_REG = Path("C:/Windows/Fonts/segoeui.ttf")
VOICE = "en-IN-NeerjaNeural"  # free Edge voice, Indian English


def wrap(draw, text, font, width):
    """Greedy word wrap to a pixel width."""
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def cover(img: Image.Image) -> Image.Image:
    """Crop to 9:16 without distortion."""
    scale = max(W / img.width, H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    left, top = (img.width - W) // 2, (img.height - H) // 2
    return img.crop((left, top, left + W, top + H))


def frame(row: dict, photo: Path) -> tuple[Image.Image, Image.Image]:
    """Returns (photo, text layer). Two layers so the zoom never crops the words."""
    img = cover(Image.open(photo).convert("RGB"))

    # darken the bottom half so white text stays readable on any photo
    text = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shade = Image.new("L", (1, H))
    for y in range(H):
        shade.putpixel((0, y), int(235 * max(0.0, (y - H * 0.35) / (H * 0.65)) ** 1.2))
    text.paste(Image.new("RGB", (W, H), (8, 10, 14)), (0, 0), shade.resize((W, H)))

    d = ImageDraw.Draw(text)
    brand, city = ImageFont.truetype(str(FONT), 40), ImageFont.truetype(str(FONT_REG), 34)
    head, spec = ImageFont.truetype(str(FONT), 82), ImageFont.truetype(str(FONT_REG), 46)
    rent = ImageFont.truetype(str(FONT), 96)
    foot = ImageFont.truetype(str(FONT_REG), 36)
    pad = 70

    d.text((pad, 110), "RENT WISELY", font=brand, fill=(255, 255, 255))
    d.text((pad, 165), (row.get("city") or "").upper(), font=city, fill=(150, 220, 190))

    y = H - 780
    for line in wrap(d, row["headline"], head, W - pad * 2)[:3]:
        d.text((pad, y), line, font=head, fill=(255, 255, 255))
        y += 96

    y += 12
    d.text((pad, y), row["specs"], font=spec, fill=(200, 200, 205))
    y += 80
    if row.get("rent"):
        d.text((pad, y), f"\u20b9{row['rent']:,}", font=rent, fill=(120, 230, 170))
        d.text((pad + d.textlength(f"\u20b9{row['rent']:,}", font=rent) + 18, y + 40),
               "/ month", font=spec, fill=(160, 160, 165))
        y += 130

    d.text((pad, H - 150), row["footer"], font=foot, fill=(235, 235, 235))
    return img, text


def script_for(row: dict) -> str:
    bits = [row["headline"]]
    if row.get("rent"):
        bits.append(f"Rent {row['rent']} rupees per month")
    bits.append("Verified owner contacts on Rent Wisely. Message us with the word FLAT.")
    return ". ".join(b.rstrip(".") for b in bits) + "."


def tts(text: str, out: Path) -> None:
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, VOICE, rate="+8%").save(str(out)))


def render(still: Path, text_layer: Path, voice: Path, out: Path, music: Path | None) -> None:
    fade = f"fade=t=in:st=0:d=0.6,fade=t=out:st={SECONDS - 0.8}:d=0.8"
    vf = (f"[0:v]scale=2160:3840,zoompan=z='min(zoom+0.0006,1.16)':d={SECONDS * FPS}"
          f":s={W}x{H}:fps={FPS},format=rgba[bg];"
          f"[1:v]format=rgba[txt];[bg][txt]overlay=0:0,{fade},format=yuv420p[v]")
    cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(still), "-loop", "1", "-i", str(text_layer),
           "-i", str(voice)]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music)]
        af = ("[2:a]volume=1.0[v1];[3:a]volume=0.12[m];"
              "[v1][m]amix=inputs=2:duration=longest,apad[a]")
    else:
        af = "[2:a]apad[a]"
    cmd += ["-filter_complex", f"{vf};{af}", "-map", "[v]", "-map", "[a]",
            "-t", str(SECONDS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, capture_output=True)


def load(listing_id: int) -> tuple[dict, Path]:
    sys.path.insert(0, str(BACKEND))
    from dotenv import load_dotenv
    load_dotenv(BACKEND / ".env")
    from database import SessionLocal
    from models import RentalListing

    with SessionLocal() as db:
        r = db.get(RentalListing, listing_id)
        if not r or not r.media_path:
            raise SystemExit(f"listing {listing_id} has no photo")
        photo = BACKEND / r.media_path
        headline = r.locality or f"{r.bhk or 'Home'} in {(r.city or '').title()}"
        specs = " \u00b7 ".join(x for x in [
            r.bhk, (r.listing_type or "").title(), (r.furnishing or "").title()
            if r.furnishing not in (None, "unspecified") else None,
        ] if x)
        return {
            "city": r.city, "headline": headline, "specs": specs, "rent": r.rent,
            "footer": "Verified owner contacts \u00b7 DM \u201cFLAT\u201d",
        }, photo


def selfcheck() -> None:
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    f = ImageFont.truetype(str(FONT_REG), 40)
    assert wrap(d, "Cedarwood Meridian Park", f, 2000) == ["Cedarwood Meridian Park"]
    assert len(wrap(d, "a b c d e f g h", f, 30)) > 1
    assert cover(Image.new("RGB", (4000, 1000))).size == (W, H)
    assert cover(Image.new("RGB", (500, 500))).size == (W, H)
    s = script_for({"headline": "2 BHK in Whitefield", "rent": 28000})
    assert s.endswith(".") and "28000" in s, s
    print("selfcheck ok")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--selfcheck" in sys.argv:
        selfcheck()
        sys.exit()

    music = Path(sys.argv[sys.argv.index("--music") + 1]) if "--music" in sys.argv else None
    row, photo = load(int(args[0]))
    REELS.mkdir(exist_ok=True)
    still = REELS / f"frame_{args[0]}.png"
    text_layer = REELS / f"text_{args[0]}.png"
    voice = REELS / f"voice_{args[0]}.mp3"
    out = REELS / f"reel_{args[0]}.mp4"

    bg, txt = frame(row, photo)
    bg.save(still)
    txt.save(text_layer)
    print(f"frame: {still.name}  |  {row['headline']}  {row['specs']}  {row['rent']}")
    tts(script_for(row), voice)
    render(still, text_layer, voice, out, music)
    print(f"reel:  {out}  ({out.stat().st_size / 1e6:.1f} MB)")
