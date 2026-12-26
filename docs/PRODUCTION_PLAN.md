# Production plan and release gates

## Intended creator workflow
1. Enter a documentary/Shorts topic and target duration.
2. Collect source details, evidence excerpts, and claims in the research desk; review each claim and draft narration with source references. The desk structures creator-supplied evidence but does not fetch or independently verify sources.
3. Segment narration into scenes and generate visual search phrases.
4. Search real moving footage; inspect preview, duration, creator, source, and license.
5. Select alternate shots and trim points for each scene.
6. Generate narration and align captions to the actual speech waveform.
7. Add music and scene-timed sound effects with volume controls, ducking, and fades.
8. Render a 1080x1920 H.264/AAC MP4, decode-check the export, and write a source/attribution manifest.
9. Run automated technical checks, then human-watch the full export.

## Quality gates
- No still-image slideshow presented as moving footage.
- No invented facts, unsupported statistics, or fabricated quotations.
- No asset published without a documented source and license review.
- Caption timing must be derived from speech alignment, not equal-duration guesses.
- Narration must be audible above music; no clipping or abrupt audio endings.
- Every scene must have a purposeful visual match and intentional edit point.
- Validate frame size, frame rate, codecs, duration, and playback before release.

## Current implementation boundary
The current foundation includes video search/download, scene review and trimming, neural narration with provider word timings, caption burn-in, background music with fades/ducking, scene-timed sound effects, a creator-supplied evidence desk, asynchronous FFmpeg render jobs with progress/cancellation and restart-visible interrupted-job records, export decode validation, and a source attribution manifest. Scene title overlays with fade-in/fade-out animation and per-scene cut/fade-from-black transitions, automated source retrieval and independent claim verification, stronger output metadata checks, broader integration tests, and real Windows playback validation remain release gates.
