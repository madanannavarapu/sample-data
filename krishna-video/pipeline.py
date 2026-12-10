#!/usr/bin/env py
"""
YouTube Video Pipeline — generate script → voiceover → video clips → music → final MP4.

Usage:
  py pipeline.py makhan_chor
  py pipeline.py govardhan_leela
  py pipeline.py kaliya_mardan
  py pipeline.py radha_krishna_prem
  py pipeline.py childhood_leela
  py pipeline.py universal_form

Requires: .env with API keys, ffmpeg on PATH, pip install requests edge-tts gTTS
"""
import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests

try:
    import edge_tts
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts"])
    import edge_tts

try:
    from gtts import gTTS
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "gTTS"])
    from gtts import gTTS

# ── Config ────────────────────────────────────────────────────────────────────

SCRIPT_DIR = Path(__file__).parent
ENV_FILE = SCRIPT_DIR / ".env"
OUTPUT_DIR = SCRIPT_DIR / "output"
FINAL_OUTPUT = SCRIPT_DIR / "final_video.mp4"
API_BASE = "https://api.acedata.cloud"
SHOT_PROMPTS_FILE = SCRIPT_DIR / "shot_prompts.json"
AUDIO_PROMPTS_FILE = SCRIPT_DIR / "audio_prompts.json"

def load_env():
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ[k.strip()] = v.strip()

load_env()

ELEVENLABS_KEY = os.environ.get("ELEVENLABS_API_KEY", "")
ACEDATA_TOKEN = os.environ.get("ACEDATA_TOKEN", "")
POLL_INTERVAL = 10
MAX_POLL_MIN = 5

# ── Load prompts ──────────────────────────────────────────────────────────────

def load_shot_prompts():
    if SHOT_PROMPTS_FILE.exists():
        return json.loads(SHOT_PROMPTS_FILE.read_text())
    return {}

def load_audio_prompts():
    if AUDIO_PROMPTS_FILE.exists():
        return json.loads(AUDIO_PROMPTS_FILE.read_text())
    return {}

# ── TTS: Three-tier fallback ──────────────────────────────────────────────────

def tts_elevenlabs(text, out_path):
    """Best quality. Returns True on success."""
    if not ELEVENLABS_KEY:
        return False
    print("    [TTS] Trying ElevenLabs...")
    try:
        voices_resp = requests.get(
            "https://api.elevenlabs.io/v1/voices",
            headers={"xi-api-key": ELEVENLABS_KEY},
        )
        voice_id = "21m00Tcm4TlvDq8ikWAM"  # default Rachel
        if voices_resp.status_code == 200:
            voices = voices_resp.json().get("voices", [])
            if voices:
                voice_id = voices[0]["id"]

        resp = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            headers={
                "xi-api-key": ELEVENLABS_KEY,
                "Content-Type": "application/json",
            },
            json={"text": text, "model_id": "eleven_turbo_v2_5"},
        )
        if resp.status_code == 200 and len(resp.content) > 1000:
            out_path.write_bytes(resp.content)
            print("    [TTS] ElevenLabs OK")
            return True
        err = resp.json().get("detail", {}).get("message", resp.status_code)
        print(f"    [TTS] ElevenLabs: {err} — falling back...")
    except Exception as e:
        print(f"    [TTS] ElevenLabs error: {e}")
    return False


def tts_edge(text, out_path):
    """Good quality, free, many voices."""
    print("    [TTS] Trying Edge TTS...")
    try:
        communicate = edge_tts.Communicate(text, voice="en-US-GuyNeural")
        asyncio.run(communicate.save(str(out_path)))
        if out_path.exists() and out_path.stat().st_size > 1000:
            print("    [TTS] Edge TTS OK")
            return True
    except Exception as e:
        print(f"    [TTS] Edge TTS error: {e}")
    return False


def tts_gtts(text, out_path):
    """Basic but reliable fallback."""
    print("    [TTS] Trying gTTS...")
    try:
        tts = gTTS(text=text, lang="en")
        tts.save(str(out_path))
        if out_path.exists() and out_path.stat().st_size > 1000:
            print("    [TTS] gTTS OK")
            return True
    except Exception as e:
        print(f"    [TTS] gTTS error: {e}")
    return False


def generate_voiceover(script_text, out_path):
    """Try ElevenLabs → Edge TTS → gTTS."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    if out_path.exists():
        print(f"  Voiceover exists: {out_path}")
        return True
    return tts_elevenlabs(script_text, out_path) or tts_edge(script_text, out_path) or tts_gtts(script_text, out_path)


# ── Video generation via Pika (AceData Cloud) ────────────────────────────────

def api_headers():
    return {
        "accept": "application/json",
        "authorization": f"Bearer {ACEDATA_TOKEN}",
        "content-type": "application/json",
    }


def poll_task(task_id, service="pika"):
    url = f"{API_BASE}/{service}/tasks"
    deadline = time.time() + MAX_POLL_MIN * 60
    while time.time() < deadline:
        resp = requests.post(url, json={"id": task_id, "action": "retrieve"}, headers=api_headers())
        resp.raise_for_status()
        data = resp.json()
        state = data.get("state") or data.get("status") or ""
        if state in ("complete", "succeeded", "completed"):
            return data
        if state in ("failed", "error"):
            raise RuntimeError(f"Task {task_id} failed: {data}")
        print(f"    [{service}] state={state}, waiting {POLL_INTERVAL}s...")
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"Task {task_id} timed out")


def download_file(url, dest):
    resp = requests.get(url, stream=True)
    resp.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in resp.iter_content(8192):
            f.write(chunk)


def generate_video_clip(prompt, out_path):
    """Generate one 5s clip via Pika API."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    if out_path.exists():
        print(f"  Clip exists: {out_path}")
        return True
    if not ACEDATA_TOKEN:
        print("  [VIDEO] No ACEDATA_TOKEN, skipping clip generation")
        return False

    print(f"  [VIDEO] Generating clip...")
    resp = requests.post(
        f"{API_BASE}/pika/videos",
        json={"action": "generate", "prompt": prompt, "model": "1.5"},
        headers=api_headers(),
    )
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        print(f"  [VIDEO] API error: {result}")
        return False

    task_id = result.get("task_id")
    if not task_id:
        videos = result.get("data", [])
        if videos and videos[0].get("video_url"):
            download_file(videos[0]["video_url"], out_path)
            return True
        return False

    print(f"    Task: {task_id}")
    completed = poll_task(task_id, "pika")
    video_url = completed.get("video_url")
    if not video_url:
        data_list = completed.get("data", [])
        if data_list:
            video_url = data_list[0].get("video_url")
    if not video_url:
        return False
    download_file(video_url, out_path)
    return True


# ── Music generation via Suno (AceData Cloud) ─────────────────────────────────

def generate_music(prompt, out_path):
    """Generate background music via Suno API."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    if out_path.exists():
        print(f"  Music exists: {out_path}")
        return True
    if not ACEDATA_TOKEN:
        print("  [MUSIC] No ACEDATA_TOKEN, skipping music generation")
        return False

    print(f"  [MUSIC] Generating music...")
    resp = requests.post(
        f"{API_BASE}/suno/audios",
        json={
            "action": "generate",
            "prompt": prompt,
            "model": "chirp-v5-5",
            "instrumental": True,
            "style": "soft Indian bansuri flute, gentle whimsical, raga-inspired, cinematic",
        },
        headers=api_headers(),
    )
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        print(f"  [MUSIC] API error: {result}")
        return False

    task_id = result.get("task_id")
    if not task_id:
        audios = result.get("data", [])
        if audios and audios[0].get("audio_url"):
            download_file(audios[0]["audio_url"], out_path)
            return True
        return False

    print(f"    Task: {task_id}")
    completed = poll_task(task_id, "suno")
    audio_url = completed.get("audio_url")
    if not audio_url:
        data_list = completed.get("data", [])
        if data_list:
            audio_url = data_list[0].get("audio_url")
    if not audio_url:
        return False
    download_file(audio_url, out_path)
    return True


# ── FFmpeg: stitch + merge ────────────────────────────────────────────────────

def get_duration(path):
    """Get media duration in seconds via ffprobe."""
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True,
    )
    return float(result.stdout.strip()) if result.stdout.strip() else 0


def repeat_clip_to_duration(clip_path, target_sec, out_path):
    """Loop a short clip to fill target duration."""
    dur = get_duration(clip_path)
    if dur <= 0:
        return False
    loops = int(target_sec / dur) + 1
    subprocess.run([
        "ffmpeg", "-y", "-stream_loop", str(loops), "-i", str(clip_path),
        "-t", str(target_sec), "-c:v", "libx264", "-an", "-r", "24",
        str(out_path),
    ], check=True, capture_output=True)
    return True


def stitch_clips(clip_paths, target_duration):
    """Stitch clips to match voiceover duration."""
    n = len(clip_paths)
    per_clip = target_duration / n
    extended = []

    for i, clip in enumerate(clip_paths):
        ext_path = OUTPUT_DIR / f"extended_{i:02d}.mp4"
        if repeat_clip_to_duration(clip, per_clip, ext_path):
            extended.append(ext_path)
        else:
            extended.append(clip)

    list_file = OUTPUT_DIR / "filelist.txt"
    with open(list_file, "w") as f:
        for p in extended:
            f.write(f"file '{p.resolve()}'\n")

    stitched = OUTPUT_DIR / "stitched.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file), "-c:v", "libx264", "-an", "-r", "24",
        str(stitched),
    ], check=True, capture_output=True)
    return stitched


def merge_all(video_path, voiceover_path, music_path, out_path):
    """Mix voiceover + music onto video."""
    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(voiceover_path),
        "-i", str(music_path),
        "-filter_complex",
        f"[2:a]volume=0.3[m];[1:a]volume=1.0[v];[v][m]amix=inputs=2:duration=first[aout]",
        "-map", "0:v", "-map", "[aout]",
        "-shortest", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        str(out_path),
    ], check=True, capture_output=True)
    return out_path


# ── Main pipeline ─────────────────────────────────────────────────────────────

def run_pipeline(shot_set_id):
    """Full pipeline for a shot set: voiceover → video → music → merge."""
    shot_data = load_shot_prompts()
    audio_data = load_audio_prompts()

    shots = None
    for s in shot_data.get("shot_sets", []):
        if s["id"] == shot_set_id:
            shots = s
            break

    if not shots:
        print(f"ERROR: Shot set '{shot_set_id}' not found")
        print(f"Available: {[s['id'] for s in shot_data.get('shot_sets', [])]}")
        return None

    audio_config = audio_data.get("audio_prompts", {}).get("shot_set_audio", {}).get(shot_set_id, {})
    narration_id = audio_config.get("voiceover_script", "")
    music_id = audio_config.get("music_prompt", "")

    narration = None
    for n in audio_data.get("voiceover_scripts", []):
        if n["id"] == narration_id:
            narration = n
            break

    music_prompt = None
    for m in audio_data.get("background_music_prompts", []):
        if m["id"] == music_id:
            music_prompt = m["description"]
            break

    if not narration:
        print(f"ERROR: Narration '{narration_id}' not found")
        return None

    print(f"\n{'='*50}")
    print(f"PIPELINE: {shots['project']}")
    print(f"{'='*50}\n")

    OUTPUT_DIR.mkdir(exist_ok=True)

    # 1. Voiceover
    print("Step 1: Generating voiceover...")
    voiceover_path = OUTPUT_DIR / "voiceover.mp3"
    if not generate_voiceover(narration["text"], voiceover_path):
        print("ERROR: All TTS engines failed")
        return None
    voice_dur = get_duration(voiceover_path)
    print(f"  Voiceover: {voice_dur:.1f}s\n")

    # 2. Video clips
    print("Step 2: Generating video clips...")
    clip_paths = []
    for shot in shots["shots"]:
        clip_path = OUTPUT_DIR / f"clip_{shot['id']:02d}.mp4"
        generate_video_clip(shot["prompt"], clip_path)
        clip_paths.append(clip_path)

    existing = [p for p in clip_paths if p.exists()]
    if len(existing) < len(clip_paths):
        missing = len(clip_paths) - len(existing)
        print(f"\n  {missing} clips missing. Generate them and re-run.")
        clip_paths = existing

    if not clip_paths:
        print("ERROR: No video clips available")
        return None

    # 3. Stitch clips to match voiceover duration
    print(f"\nStep 3: Stitching {len(clip_paths)} clips to {voice_dur:.1f}s...")
    stitched = stitch_clips(clip_paths, voice_dur)
    print(f"  Stitched: {stitched}\n")

    # 4. Music
    print("Step 4: Generating music...")
    music_path = OUTPUT_DIR / "music.mp3"
    if music_prompt:
        generate_music(music_prompt, music_path)
    print()

    # 5. Merge
    print("Step 5: Merging everything...")
    final = FINAL_OUTPUT
    if music_path.exists():
        merge_all(stitched, voiceover_path, music_path, final)
    else:
        subprocess.run([
            "ffmpeg", "-y",
            "-i", str(stitched),
            "-i", str(voiceover_path),
            "-map", "0:v", "-map", "1:a",
            "-shortest", "-c:v", "copy", "-c:a", "aac",
            str(final),
        ], check=True, capture_output=True)

    print(f"\n{'='*50}")
    print(f"DONE: {final}")
    print(f"{'='*50}")
    return final


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: py pipeline.py <shot_set_id>")
        print()
        print("Available shot sets:")
        shot_data = load_shot_prompts()
        for s in shot_data.get("shot_sets", []):
            print(f"  - {s['id']}: {s['project']}")
        sys.exit(1)

    shot_set_id = sys.argv[1]
    run_pipeline(shot_set_id)
