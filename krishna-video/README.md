# YouTube Video Pipeline

Generate complete videos from a single prompt: script → voiceover → video clips → music → final MP4.

## Setup
```bash
pip install requests edge-tts gTTS
```
Ensure `ffmpeg` is on PATH.

## .env
```
ELEVENLABS_API_KEY=sk_...    # optional, best quality TTS
ACEDATA_TOKEN=...            # for Pika video + Suno music
```

## Run
```bash
py pipeline.py "Bal Krishna stealing butter in a village kitchen"
```

## What happens
1. **Voiceover** — ElevenLabs → Edge TTS → gTTS (auto-fallback)
2. **Video clips** — 6 x 5s clips via Pika API (or skip if no token)
3. **Music** — Bansuri flute via Suno API (or skip if no token)
4. **Stitch** — FFmpeg loops clips to match voiceover length
5. **Merge** — Voiceover + music mixed onto video
6. **Output** — `final_video.mp4`

## TTS Fallback Chain
| Engine | Quality | API Key | Free? |
|--------|---------|---------|-------|
| ElevenLabs | Best | Yes | 10k chars/mo (paid for API) |
| Edge TTS | Good | No | Unlimited |
| gTTS | Basic | No | Unlimited |

## Without API keys
The pipeline still works — it generates voiceover (Edge TTS) and prints what video/music it would generate. You can paste those prompts manually into Pika/Suno.
