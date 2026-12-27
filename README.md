# Telegram-Channel-Cleaner v2

A modern, safe **Python** CLI (`Typer` + `Rich` + `Telethon`) that deletes middle messages from a Telegram channel while preserving the oldest and newest **N** messages — plus pinned messages by default.

> The original single-file script is kept for reference in [`legacy/cleaner.py`](legacy/cleaner.py).

## What Changed in v2

- Proper `src/` package layout with `pyproject.toml` and `tg-cleaner` CLI entry point.
- Fixed the legacy bug where `--keep` help text said `10` while the default value was `2`.
- Separate `--keep-first` and `--keep-last` overrides.
- `--dry-run` preview mode before deleting anything.
- Keeps pinned messages untouched by default (override with `--delete-pinned`).
- Supports `@username`, `https://t.me/username`, and numeric channel IDs.
- Interactive 2FA password login (`SessionPasswordNeededError`).
- Multi-attempt `FloodWaitError` retry loop with Rich progress bar.
- Credentials read from CLI flags or `.env` (`TG_API_ID`, `TG_API_HASH`, `TG_SESSION_PATH`).

## Install

```bash
python -m venv .venv
source .venv/bin/activate   # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
cp .env.example .env
```

## Usage

```bash
# Preview what would be deleted without removing any messages
tg-cleaner @my_channel --keep 10 --dry-run

# Keep the oldest 5 and newest 20 messages, deleting the middle range
tg-cleaner @my_channel --keep-first 5 --keep-last 20

# Run non-interactively with custom pacing
tg-cleaner -1001234567890 --keep 10 --batch-size 100 --delay 2.5 --yes
```

## Development

```bash
ruff check src tests
pytest -v
```

## License

MIT
