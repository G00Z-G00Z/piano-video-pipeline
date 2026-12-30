# CLAUDE.md

Rules for working in this repo.

## Workflow

- Push directly to `main`. Open a PR only for a very large feature.
- Claude is its own reviewer: review your own diff before pushing.
- Delegate code and other routine tasks to subagents.
- Show the user any generated video before publishing it anywhere (YouTube or otherwise).

## Docs

- Documentation is Markdown in `docs/`, linked from `docs/README.md` and the main `README.md`.
- Project docs are written in Spanish; code, comments and commit messages in English.

## Public repo

This repository is public. Never commit:

- Credentials, tokens, API keys or `.env` files (use `.env.example` with placeholders).
- Email addresses or other personal data.
- Scores, recordings or soundfonts without a license that allows redistribution. Only public-domain or freely licensed (CC0, CC-BY, CC-BY-SA) scores go in `pieces/`, with their source and license recorded next to them.

Recordings (`*.mid`, `*.wav`, `*.mp4`) are gitignored; they live in Drive and in local folders.

## Spec-driven development

- This repo uses [Spec Kit](https://github.com/github/spec-kit). Read `specs/README.md` and `.specify/memory/constitution.md` before changing behavior.
- Specify, plan and break into tasks before writing code; update the spec in the same commit as a behavior change.
- This repo only generates videos. Drive and YouTube belong to https://github.com/G00Z-G00Z/piano-video-scripts.
