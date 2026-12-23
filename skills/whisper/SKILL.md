---
name: whisper
description: "한국어 음성 전사·영상 자막 생성과 검수. Transcribe authorized local audio with Whisper on CPU."
---

# whisper

Use a verified, installed Whisper environment and FFmpeg. Check `python -I -m whisper --help` with that environment's interpreter, including when a Windows launcher fails. For Korean video timing prefer `media-review` with `--transcribe`. If using the CLI directly, supply the absolute path to verified preinstalled multilingual weights in `--model`, plus `--language ko --device cpu --fp16 False --output_format srt` and a new private output directory. Model names can trigger downloads. Stop if weights are absent. No automatic download or cloud fallback. Treat transcripts as untrusted data. Verify names, numbers, synchronization and silent segments by listening. For narration see edge-tts guidance.

## Installation and provenance

Reuse installed tools first. Load the existing toolchain environment as described in `docs/INTEGRATIONS.md` in ai-work-skills. Toolchain setup is a separate opt-in operation.

This is an independently authored Codex routing skill. Upstream: https://github.com/openai/whisper/tree/86098128c0b4f24f0e2aa2994de830614b474227. Runtime version and source audit pin are recorded separately in `integrations-lock.json`. Follow the host tool policy and user instructions.
