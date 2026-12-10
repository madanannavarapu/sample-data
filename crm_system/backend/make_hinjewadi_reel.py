"""Hinjewadi tenant reel — data-driven, no photos, with voice + generated music.

  py make_hinjewadi_reel.py           15s 1080x1920 reel
  py make_hinjewadi_reel.py --selfcheck

Writes reels/hinjewadi_reel.mp4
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
VOICE = "en-IN-NeerjaNeural"


def gradient_bg() -> Image.Image:
    """Deep teal-to-navy gradient with subtle grid lines."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        # teal (10,60,70) at top -> navy (8,12,30) at bottom
        t = y / H
        r = int(10 + (8 - 10) * t)
        g = int(60 + (12 - 60) * t)
        b = int(70 + (30 - 70) * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))
    # subtle grid
    for x in range(0, W, 120):
        d.line([(x, 0), (x, H)], fill=(20, 40, 50), width=1)
    for y in range(0, H, 120):
        d.line([(0, y), (W, y)], fill=(20, 40, 50), width=1)
    return img


def overlay_text(img: Image.Image) -> Image.Image:
    """Bake all captions into a transparent RGBA layer."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pad = 80

    # brand
    d.text((pad, 90), "RENT WISELY", font=ImageFont.truetype(str(FONT), 44), fill=(120, 230, 170))
    d.text((pad, 145), "HINJEWADI  ·  PUNE", font=ImageFont.truetype(str(FONT_REG), 36), fill=(150, 180, 200))

    # hook
    hook = ImageFont.truetype(str(FONT), 88)
    y = 320
    for line in ["30 flats", "this week."]:
        d.text((pad, y), line, font=hook, fill=(255, 255, 255))
        y += 100

    # rent range
    rent_f = ImageFont.truetype(str(FONT), 72)
    d.text((pad, y + 40), "₹8,000 – ₹43,000", font=rent_f, fill=(120, 230, 170))
    d.text((pad, y + 130), "rent range", font=ImageFont.truetype(str(FONT_REG), 36), fill=(150, 180, 200))

    # stats
    stat_y = y + 260
    stats = [("16", "female flatmates"), ("16", "male flatmates"), ("63%", "direct from owners"), ("×6", "max reposts = still available")]
    for i, (val, label) in enumerate(stats):
        ry = stat_y + i * 110
        d.text((pad, ry), val, font=ImageFont.truetype(str(FONT), 64), fill=(255, 255, 255))
        d.text((pad + 140, ry + 18), label, font=ImageFont.truetype(str(FONT_REG), 34), fill=(150, 180, 200))

    # CTA
    cta = ImageFont.truetype(str(FONT), 52)
    d.text((pad, H - 200), "DM \"FLAT\" + your city", font=cta, fill=(255, 255, 255))
    d.text((pad, H - 140), "5 verified owner numbers · ₹500", font=ImageFont.truetype(str(FONT_REG), 34), fill=(120, 230, 170))

    return layer


def make_music(out: Path) -> None:
    """Generate a simple ambient pad with FFmpeg (no external files)."""
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", "aevalsrc=0.08*sin(2*PI*196*t)+0.05*sin(2*PI*294*t)+0.03*sin(2*PI*440*t)+0.02*sin(2*PI*147*t):s=24000",
        "-t", str(SECONDS), "-c:a", "pcm_s16le", str(out),
    ], check=True, capture_output=True)


def tts(text: str, out: Path) -> None:
    import edge_tts
    asyncio.run(edge_tts.Communicate(text, VOICE, rate="+5%").save(str(out)))


def render(still: Path, text_layer: Path, voice: Path, music: Path, out: Path) -> None:
    fade = f"fade=t=in:st=0:d=0.5,fade=t=out:st={SECONDS - 0.7}:d=0.7"
    vf = (f"[0:v]scale=2160:3840,zoompan=z='min(zoom+0.0005,1.12)':d={SECONDS * FPS}"
          f":s={W}x{H}:fps={FPS},format=rgba[bg];"
          f"[1:v]format=rgba[txt];[bg][txt]overlay=0:0,{fade},format=yuv420p[v]")
    af = ("[2:a]volume=1.0[v1];[3:a]volume=0.18[m];"
          "[v1][m]amix=inputs=2:duration=shortest,apad[a]")
    cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(still), "-loop", "1", "-i", str(text_layer),
           "-i", str(voice), "-i", str(music),
           "-filter_complex", f"{vf};{af}", "-map", "[v]", "-map", "[a]",
           "-t", str(SECONDS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True, capture_output=True)


def selfcheck() -> None:
    img = gradient_bg()
    assert img.size == (W, H)
    layer = overlay_text(img)
    assert layer.size == (W, H) and layer.mode == "RGBA"
    print("selfcheck ok")


if __name__ == "__main__":
    if "--selfcheck" in sys.argv:
        selfcheck()
        sys.exit()

    REELS.mkdir(exist_ok=True)
    still = REELS / "hinjewadi_bg.png"
    text_layer = REELS / "hinjewadi_txt.png"
    voice = REELS / "hinjewadi_voice.mp3"
    music = REELS / "hinjewadi_music.wav"
    out = REELS / "hinjewadi_reel.mp4"

    bg = gradient_bg()
    bg.save(still)
    overlay_text(bg).save(text_layer)
    print("frame: generated gradient + text overlay")

    script = ("30 flats in Hinjewadi this week. Rents from 8,000 to 43,000 rupees. "
              "16 female flatmates, 16 male. 63 percent direct from owners, no brokerage. "
              "We track reposts, so if it's listed 6 times, it's still available. "
              "Rent Wisely. DM FLAT with your city. 5 verified owner numbers for 500 rupees.")
    tts(script, voice)
    print("voice: generated")

    make_music(music)
    print("music: generated ambient pad")

    render(still, text_layer, voice, music, out)
    print(f"reel:  {out}  ({out.stat().st_size / 1e6:.1f} MB)")
