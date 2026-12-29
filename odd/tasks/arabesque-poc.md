# Feature: arabesque-poc (phase 1.1)

Objective: a script-generated video of Burgmüller's Arabesque (Op. 100 No. 2) from the MIDI recording, rendered in Docker. Target 2027-01-08.

Scope: MIDI inspection, freely licensed MusicXML, score sync with Verovio + Parangonar (fallback: falling tiles), FluidSynth audio, ffmpeg video. No YouTube upload; the user reviews the video first.

Constraints: public repo (no credentials, emails, or copyrighted scores); everything runs in Docker; push to `main`.

Delivery strategy: push to `main` per repo CLAUDE.md (user rule).

## Tasks

- [x] T1 Inspect MIDI (route: inline, 1 call). 58.4 s, 473 notes, all on channel 0 (hands not separated), 130 BPM tempo meta, sustain CC64 only once at start, CC19/CC88 per note (Clavinova extras), pitch 45–93.
- [x] T2 Find a freely licensed MusicXML (route: delegated research). Mutopia piece 203 (Public Domain, LilyPond); python-ly export garbled chords, so a custom music21 converter was used. 33 bars (55 unfolded), 283 notes, note-for-note identical to Mutopia's MIDI. Original `.ly` contains emails: never committed.
- [x] T3 Sync score and recording with Verovio + Parangonar; decide score vs tiles (route: delegated writer). Parangonar matched 473/473 performed notes; time map 239 anchors, leave-one-out error 25 ms median / 67 ms p95. Score mode kept.
- [x] T4 Render command in Docker: audio + video + `.mp4` (route: delegated writer). `render` CLI, score and tiles modes; 58.5 s 1920x1080 H.264+AAC; 19 tests pass; Docker build and render OK.
- [ ] T5 User reviews the video (blocking; no publishing before approval).
- [ ] T6 Docs: README status, docs/pipeline.md, plan checkbox.

## Acceptance

- `docker compose run --rm pipeline render pieces/arabesque` produces `output/arabesque/arabesque.mp4`.
- Tests pass (`uv run pytest`).

## Progress

- Engram mirror: pending (Engram tools unavailable in this session).
- Commits: `2dbd5ef` (score, deps, docs; assessed medium, under budget) and `c0d00e2` (render code; assessed high, native review granted, 4 lenses approved, acknowledged). Self-review findings fixed before commit (rest highlight hold, subprocess errors, atomic encode, multi-part guard).
- Advisory follow-ups (non-blocking): readability in `tiles.py:60` and `score.py:117-123`, float tile rectangles in `tiles.py:85-92`, test helper in `tests/test_video.py`. Tiles mode shows overlapping blocks; hand split by pitch.
- Next: T5 user reviews `output/arabesque/arabesque.mp4`; then push to `main` and T6 (plan checkbox).
