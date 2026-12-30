# Feature: external-renderer

Objective: replace the repo's own drawing code (backgrounds, notes, effects) with external tools run through Docker, with backgrounds supplied as images.

Why: the owner wants full control over the look without maintaining drawing code.

Branch: `claude/project-thread-0fcjwd` (from `main` at 8ef6af3).

## Scope and constraints

- Keep: recorded audio synced to the notes, narration cards (Spanish with English below), pianist credit, one TOML per piece over a default style, turquoise left hand, gold right hand, calm background.
- Clean architecture; update `docs/`.
- No new programs on the host; executables run through Docker.
- Public repo: no recordings, videos or personal data in git.
- Stash `style-config refactor` belongs to earlier work: leave it.

## Tasks

- [x] E1 Spike: MIDIVisualizer headless in Docker (route: delegated, read-only on the repo).
- [x] E2 Design and implement the pipeline on the external renderer (route: delegated writer). 90 tests pass in Docker.
- [x] E3 Render the Arabesque with the real recording and check sync. First key lit at 6.700 s, audio onset at 6.707 s.
- [x] E4 Update docs.
- [ ] E5 Review as an external user following the README; report failures and confusion.

## Acceptance

- `docker compose run` renders the Arabesque with the real recording, no drawing code of our own.
- Tests pass in Docker.

## Verification

- `docker compose build`: ok.
- `docker compose run --rm test`: 90 passed.
- `validate --files pieces/arabesque`: ok.
- `render pieces/arabesque`: 1920x1080 60 fps, BT.709, 66.75 s video and audio, about 6 min, 0.55 GB of temporary PNG.
- The CI smoke render script passed locally; the workflow itself has not run on GitHub.
- README demo MIDI command: produced a MIDI and a synth preview from it.

## Progress

- Delivery strategy: ask-on-risk.
- `tqdm` stays as a dependency: `parangonar` imports it without declaring it.
- Engram mirror: pending (Engram tools unavailable).
- Next: E5, then the owner watches the video.
