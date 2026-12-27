from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from dotenv import load_dotenv
from rich.console import Console

from .cleaner import run_cleaner
from .config import load_config
from .planner import DEFAULT_BATCH_SIZE, DEFAULT_KEEP

app = typer.Typer(
    name="tg-cleaner",
    help="Prune middle messages in a Telegram channel while keeping the oldest and newest N.",
    no_args_is_help=True,
)
console = Console()


@app.command()
def clean(
    channel: str = typer.Argument(..., help="Channel @username, t.me URL, or numeric ID."),
    keep: int = typer.Option(
        DEFAULT_KEEP,
        "--keep",
        "-k",
        min=0,
        help="Default number of messages to keep at both the start and end.",
    ),
    keep_first: int | None = typer.Option(
        None, "--keep-first", min=0, help="Override number of oldest messages to keep."
    ),
    keep_last: int | None = typer.Option(
        None, "--keep-last", min=0, help="Override number of newest messages to keep."
    ),
    skip_pinned: bool = typer.Option(
        False, "--delete-pinned", help="Allow deleting pinned messages inside the middle range."
    ),
    batch_size: int = typer.Option(
        DEFAULT_BATCH_SIZE, "--batch-size", min=1, max=100, help="Messages per delete call."
    ),
    delay: float = typer.Option(
        2.0, "--delay", min=0.0, help="Seconds to pause between deletion batches."
    ),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Preview counts without deleting any messages."
    ),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip interactive confirmation prompt."),
    api_id: int | None = typer.Option(None, "--api-id", envvar="TG_API_ID"),
    api_hash: str | None = typer.Option(None, "--api-hash", envvar="TG_API_HASH"),
    session: Path | None = typer.Option(None, "--session", envvar="TG_SESSION_PATH"),
) -> None:
    """Scan a Telegram channel and delete middle messages safely."""
    load_dotenv()
    cfg = load_config(api_id=api_id, api_hash=api_hash, session_path=session)
    head = keep if keep_first is None else keep_first
    tail = keep if keep_last is None else keep_last
    asyncio.run(
        run_cleaner(
            cfg,
            channel,
            keep_first=head,
            keep_last=tail,
            keep_pinned=not skip_pinned,
            batch_size=batch_size,
            delay_seconds=delay,
            dry_run=dry_run,
            assume_yes=yes,
            console=console,
        )
    )


if __name__ == "__main__":
    app()
