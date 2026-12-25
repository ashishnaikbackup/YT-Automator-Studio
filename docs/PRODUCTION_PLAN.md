# Production plan and release gates

## Intended creator workflow
1. Enter a documentary/Shorts topic and target duration.
2. Research claims and draft narration with source references.
3. Segment narration into scenes and generate visual search phrases.
4. Search real moving footage; inspect preview, duration, creator, source, and license.
5. Select alternate shots and trim points for each scene.
6. Generate narration and align captions to the actual speech waveform.
7. Add music and sound effects on a separate audio mix with ducking and fades.
8. Render a 1080x1920 H.264/AAC MP4 and a rights/attribution manifest.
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
This commit establishes the video asset model, two search adapters, bounded downloads, media probing, a scene model, and a basic silent vertical MP4 renderer. It is an engineering milestone, not a finished Shorts creator. The next milestones are preview/review UI, voiceover, speech-aligned captions, music/SFX, and end-to-end validation.
