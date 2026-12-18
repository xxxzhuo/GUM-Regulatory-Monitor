# Project Structure

## Canonical folders

- `V2/` contains the current implementation and frozen replay data.
- `Submission/` contains the packaged assignment deliverables.
- `SourceCheck/` contains source verification scripts and IA recovery tooling.

## Supporting folders

- `docs/` contains repository and operating documentation.
- `archive/` contains intermediate work and is intentionally excluded from Git.
- `Private/` contains private application material and is intentionally excluded from Git.

## Generated or local folders

- `.venv/` is a local Python environment and is excluded.
- `deps/` contains a local dependency bundle and is excluded.
- `raw2/` and `tmprji7tv4p/` contain temporary captures and verification state and are excluded.

## Working rules

- Do not commit credentials, personal application documents, browser captures or private client data.
- Rebuild replay outputs from `V2/` rather than editing generated HTML by hand.
- Keep source claims tied to URLs and preserve the evidence limitations described in `V2/README.md`.
