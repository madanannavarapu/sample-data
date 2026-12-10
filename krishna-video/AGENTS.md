# Krishna Video Pipeline — Agent Rules

YouTube video generation pipeline: script → voiceover → video → music → MP4.

## Code
- Keep pipeline modular (script, voice, video, music, stitch)
- Use fallback chains (ElevenLabs → Edge TTS → gTTS)
- Handle API failures gracefully — pipeline should degrade, not crash

## Media
- Validate ffmpeg is available before stitching
- Test TTS output before generating full voiceover
- Check API keys before calling external services

## Output
- Always output to `final_video.mp4`
- Log each pipeline step with status
- Include prompt used in video metadata

## Safety
- Never hardcode API keys — use .env
- Validate video dimensions and fps before rendering
- Clean up temp files after pipeline completes

## Modes
- **DEV**: verbose logs, show each step timing
- **PROD**: minimal output, silent on success

Default: PROD.
