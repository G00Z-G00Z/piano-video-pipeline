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
- [x] E5 Review as an external user following the README; report failures and confusion.

## E5 findings (fixed)

1. `--output` outside a mounted folder lost the file silently: now an error.
2. `validate` accepted what only failed at render (unreadable MIDI with an empty reason, cards that do not fit, unknown font, wrong-typed visualizer values) and did not say the recording was unchecked.
3. Misspelled `[style.visualizer]` keys were ignored: now rejected against the v7.3 option table, tested against `--help`.
4. An early card silently lengthened the intro: now a warning.
5. An unwritable output gave a bare PermissionError: now explains HOST_UID/HOST_GID and ownership.
6. README and configuration docs: own-piece steps, pianist name, card times vs `--at`, render time.

## Acceptance

- `docker compose run` renders the Arabesque with the real recording, no drawing code of our own.
- Tests pass in Docker.

## Verification

- `docker compose build`: ok.
- `docker compose run --rm test`: 90 passed.
- `validate --files pieces/arabesque`: ok.
- After the E5 fixes: build ok, 115 tests passed, `validate --files` ok, `preview --at 20` ok.
- `render pieces/arabesque`: 1920x1080 60 fps, BT.709, 66.75 s video and audio, about 6 min, 0.55 GB of temporary PNG.
- The CI smoke render script passed locally; the workflow itself has not run on GitHub.
- README demo MIDI command: produced a MIDI and a synth preview from it.

## Progress

- Delivery strategy: ask-on-risk.
- `tqdm` stays as a dependency: `parangonar` imports it without declaring it.
- Engram mirror: pending (Engram tools unavailable).
- Next: the owner watches the video.
