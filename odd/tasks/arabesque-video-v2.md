# Feature: arabesque-video-v2

Objective: act on the user's review of the first Arabesque video.

Why: the synthesized piano sounded bad and the sheet-music look felt plain.

## Tasks

- [x] V1 Audio source option: synthesize from MIDI, or use a provided audio file, aligned to the MIDI (route: delegated writer).
- [x] V2 Good-looking falling tiles as the default for the Arabesque (route: delegated writer).
- [x] V3 Render with the real recording and check sync (needs the MP3 from Drive; user OK pending).
- [ ] V4 User reviews the video (no publishing before approval).

- [x] V5 Vivid theme (`style.theme`), side narration cards, constant audio gain (route: delegated writer).
- [ ] V6 User approves the narration draft (docs/guion-arabesque.md).

- [ ] V7 Key glow with afterglow and mystical night background on the vivid theme (route: delegated writer; user review pending).

## Acceptance

- `audio` can come from FluidSynth or from a given file; offset and drift are estimated and reported.
- Tiles light the keys at the moment the note sounds.
- `uv run pytest` passes; Docker render works.

## Progress

- Engram mirror: pending (Engram tools unavailable).
- Drive has `ARABESQUE MULLER.mp3` and `.MID`, no WAV.
- V1-V3 done (route: delegated writer). 42 tests pass. Recording is the same take: offset -1.954 s, scale 1.000001, confidence 0.90, window residuals <= 2 ms. Render about 80 s; first sound 3.512 s, first lit key 3.500 s.
- Not committed. Next: V4 user reviews `output/arabesque/arabesque.mp4`.
