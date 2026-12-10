#!/usr/bin/env python3
"""
Bal Krishna Butter Thief — Video + Music generation via AceData Cloud APIs.
Uses Pika for 5s video clips, Suno for background music, FFmpeg to stitch.

Usage:
  export ACEDATA_TOKEN="your-token-from-platform.acedata.cloud"
  python generate_video.py

Get token: https://platform.acedata.cloud → Suno Audios / Pika Videos → Acquire
"""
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

SCRIPT_DIR = Path(__file__).parent
SHOTS_FILE = SCRIPT_DIR / "shot_prompts.json"
AUDIO_FILE = SCRIPT_DIR / "audio_prompts.json"
OUTPUT_DIR = SCRIPT_DIR / "output"
FINAL_OUTPUT = SCRIPT_DIR / "bal_krishna_butter_thief.mp4"

API_BASE = "https://api.acedata.cloud"
POLL_INTERVAL = 10  # seconds between task polls
MAX_POLL_MINUTES = 5


def get_token():
    token = os.environ.get("ACEDATA_TOKEN")
    if not token:
        print("ERROR: Set ACEDATA_TOKEN environment variable.")
        print("Get it at: https://platform.acedata.cloud → Acquire API Token")
        sys.exit(1)
    return token


def api_headers(token):
    return {
        "accept": "application/json",
        "authorization": f"Bearer {token}",
        "content-type": "application/json",
    }


def poll_task(token, service, task_id):
    """Poll /pika/tasks or /suno/tasks until complete."""
    url = f"{API_BASE}/{service}/tasks"
    deadline = time.time() + MAX_POLL_MINUTES * 60
    while time.time() < deadline:
        resp = requests.post(url, json={"id": task_id, "action": "retrieve"}, headers=api_headers(token))
        resp.raise_for_status()
        data = resp.json()
        state = data.get("state") or data.get("status") or ""
        if state in ("complete", "succeeded", "completed"):
            return data
        if state in ("failed", "error"):
            raise RuntimeError(f"Task {task_id} failed: {data}")
        print(f"    [{service}] state={state}, waiting {POLL_INTERVAL}s...")
        time.sleep(POLL_INTERVAL)
    raise TimeoutError(f"Task {task_id} timed out after {MAX_POLL_MINUTES}min")


def download(url, dest):
    resp = requests.get(url, stream=True)
    resp.raise_for_status()
    with open(dest, "wb") as f:
        for chunk in resp.iter_content(chunk_size=8192):
            f.write(chunk)
    print(f"  Downloaded: {dest}")


def generate_shot_pika(shot, token):
    """Generate one 5s video clip via Pika API."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    out_path = OUTPUT_DIR / f"shot_{shot['id']:02d}.mp4"
    if out_path.exists():
        print(f"  Shot {shot['id']} exists, skipping")
        return out_path

    full_prompt = f"{shot['prompt']}. Camera: {shot['camera']}. Negative: {shot['negative']}"
    print(f"  Shot {shot['id']}: {shot['name']}...")

    resp = requests.post(
        f"{API_BASE}/pika/videos",
        json={"action": "generate", "prompt": full_prompt, "model": "1.5"},
        headers=api_headers(token),
    )
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        raise RuntimeError(f"Pika API error: {result}")

    task_id = result.get("task_id")
    if not task_id:
        # Some responses return the video directly
        videos = result.get("data", [])
        if videos and videos[0].get("video_url"):
            download(videos[0]["video_url"], out_path)
            return out_path
        raise RuntimeError(f"No task_id or video_url in response: {result}")

    print(f"    Task: {task_id}")
    completed = poll_task(token, "pika", task_id)

    video_url = completed.get("video_url")
    if not video_url:
        data_list = completed.get("data", [])
        if data_list:
            video_url = data_list[0].get("video_url")
    if not video_url:
        raise RuntimeError(f"No video_url in completed task: {completed}")

    download(video_url, out_path)
    return out_path


def generate_music_suno(token):
    """Generate background music via Suno API."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    music_path = OUTPUT_DIR / "background_music.mp3"
    if music_path.exists():
        print(f"  Music exists, skipping")
        return music_path

    with open(AUDIO_FILE) as f:
        audio = json.load(f)

    print(f"  Generating music via Suno...")
    resp = requests.post(
        f"{API_BASE}/suno/audios",
        json={
            "action": "generate",
            "prompt": audio["suno_prompt"],
            "model": "chirp-v5-5",
            "instrumental": True,
            "style": "soft Indian bansuri flute, gentle whimsical, raga-inspired, cinematic",
        },
        headers=api_headers(token),
    )
    resp.raise_for_status()
    result = resp.json()
    if not result.get("success"):
        raise RuntimeError(f"Suno API error: {result}")

    task_id = result.get("task_id")
    if not task_id:
        audios = result.get("data", [])
        if audios and audios[0].get("audio_url"):
            download(audios[0]["audio_url"], music_path)
            return music_path
        raise RuntimeError(f"No task_id in response: {result}")

    print(f"    Task: {task_id}")
    completed = poll_task(token, "suno", task_id)

    audio_url = completed.get("audio_url")
    if not audio_url:
        data_list = completed.get("data", [])
        if data_list:
            audio_url = data_list[0].get("audio_url")
    if not audio_url:
        raise RuntimeError(f"No audio_url in completed task: {completed}")

    download(audio_url, music_path)
    return music_path


def stitch_shots(shot_paths):
    """Concat all shot MP4s with FFmpeg."""
    list_file = OUTPUT_DIR / "filelist.txt"
    with open(list_file, "w") as f:
        for p in shot_paths:
            f.write(f"file '{p.resolve()}'\n")
    stitched = OUTPUT_DIR / "stitched_no_audio.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file), "-c", "copy", str(stitched),
    ], check=True)
    return stitched


def add_music(video_path, music_path):
    """Mix music onto video."""
    output = FINAL_OUTPUT
    subprocess.run([
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-i", str(music_path),
        "-filter_complex", "[1:a]volume=0.6[m];[0:a][m]amix=inputs=2:duration=first",
        "-shortest",
        str(output),
    ], check=True)
    return output


def main():
    token = get_token()
    shots = json.load(open(SHOTS_FILE))["shots"]

    print(f"Generating {len(shots)} shots via Pika API...")
    shot_paths = [generate_shot_pika(s, token) for s in shots]

    existing = [p for p in shot_paths if p.exists()]
    if len(existing) < len(shot_paths):
        missing = len(shot_paths) - len(existing)
        print(f"\n{missing} shots failed. Fix errors and re-run.")
        sys.exit(1)

    print(f"\nAll {len(shot_paths)} shots ready.")
    music_path = generate_music_suno(token)

    print(f"\nStitching video...")
    stitched = stitch_shots(shot_paths)

    print(f"Adding music...")
    final = add_music(stitched, music_path)

    print(f"\nDone: {final}")


if __name__ == "__main__":
    main()
