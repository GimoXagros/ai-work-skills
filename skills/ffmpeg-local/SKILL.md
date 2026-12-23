---
name: ffmpeg-local
description: "로컬 영상 자르기·렌더·음향 검사·디코딩 검증. Use FFmpeg and ffprobe for local media QA."
---

# ffmpeg-local

Use trusted ffprobe and FFmpeg from the same build, local files only, with explicit stream selection and a fresh destination. Never pass untrusted metadata to a shell, filter expression or playlist. Route timeline, subtitle and audio review to media-review. For motion HTML use HyperFrames when available, then verify locally. Inspect streams with `ffprobe -v error -protocol_whitelist file -show_format -show_streams -of json INPUT`. Check duration, stream mapping and complete decode with `ffmpeg -nostdin -v error -xerror -protocol_whitelist file -i OUTPUT -map 0:v? -map 0:a? -f null -`. Confirm exact cut boundaries and re-encode when needed. Preserve originals.

## Installation and provenance

Reuse installed tools first. Load the existing toolchain environment as described in `docs/INTEGRATIONS.md` in ai-work-skills. Toolchain setup is a separate opt-in operation.

This is an independently authored Codex routing skill. Upstream: https://github.com/ffmpeg/ffmpeg/tree/b60ab6c9a4583cd4bbdc010b412d598945919da8. Runtime version and source audit pin are recorded separately in `integrations-lock.json`. Follow the host tool policy and user instructions.
