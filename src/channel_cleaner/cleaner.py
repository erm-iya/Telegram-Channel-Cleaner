from __future__ import annotations

import asyncio
from getpass import getpass
from typing import Any

from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from telethon import TelegramClient
from telethon.errors.rpcerrorlist import FloodWaitError, SessionPasswordNeededError
from telethon.tl.types import InputMessagesFilterPinned

from .config import CleanerConfig
from .planner import DEFAULT_BATCH_SIZE, DeletionPlan, build_deletion_plan, parse_channel_target


async def run_cleaner(
    cfg: CleanerConfig,
    channel: str,
    *,
    keep_first: int = 10,
    keep_last: int = 10,
    keep_pinned: bool = True,
    batch_size: int = DEFAULT_BATCH_SIZE,
    delay_seconds: float = 2.0,
    dry_run: bool = False,
    assume_yes: bool = False,
    console: Console | None = None,
) -> DeletionPlan:
    out = console or Console()
    cfg.session_path.parent.mkdir(parents=True, exist_ok=True)
    target = parse_channel_target(channel)

    async with TelegramClient(str(cfg.session_path), cfg.api_id, cfg.api_hash) as client:
        await _ensure_authorized(client, out)
        entity = await client.get_entity(target)

        with out.status(f"Scanning messages in [bold]{channel}[/bold]..."):
            message_ids = [msg.id async for msg in client.iter_messages(entity)]
            pinned_ids: set[int] = set()
            if keep_pinned:
                pinned_ids = {
                    msg.id
                    async for msg in client.iter_messages(entity, filter=InputMessagesFilterPinned)
                }

        plan = build_deletion_plan(
            message_ids,
            keep_first=keep_first,
            keep_last=keep_last,
            pinned_ids=pinned_ids,
            keep_pinned=keep_pinned,
        )

        out.print(
            f"[cyan]Total:[/cyan] {plan.total_count}  "
            f"[green]Keeping:[/green] {plan.kept_count} (first {keep_first}, last {keep_last}, "
            f"pinned skipped: {plan.skipped_pinned})  "
            f"[red]Deleting:[/red] {plan.delete_count}"
        )

        if plan.delete_count == 0 or dry_run:
            if dry_run:
                out.print("[yellow]Dry-run mode enabled: no messages were deleted.[/yellow]")
            return plan

        if not assume_yes:
            answer = out.input(
                f"Permanently delete [bold red]{plan.delete_count}[/bold red] messages? (yes/no): "
            )
            if answer.strip().lower() != "yes":
                out.print("[yellow]Cancelled.[/yellow]")
                return plan

        batches = plan.batches(batch_size)
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            TimeElapsedColumn(),
            console=out,
        ) as progress:
            task = progress.add_task("Deleting batches", total=len(batches))
            for chunk in batches:
                await _delete_batch_with_retry(client, entity, chunk, out)
                progress.advance(task)
                if delay_seconds > 0:
                    await asyncio.sleep(delay_seconds)

        out.print("[bold green]Done![/bold green] Middle messages pruned successfully.")
        return plan


async def _ensure_authorized(client: TelegramClient, console: Console) -> None:
    if await client.is_user_authorized():
        return
    phone = console.input("Enter phone number (international format, e.g. +98912...): ").strip()
    await client.send_code_request(phone)
    code = console.input("Enter the Telegram login code: ").strip()
    try:
        await client.sign_in(phone, code)
    except SessionPasswordNeededError:
        password = getpass("Enter your 2FA password: ")
        await client.sign_in(password=password)


async def _delete_batch_with_retry(
    client: TelegramClient,
    entity: Any,
    chunk: list[int],
    console: Console,
    max_retries: int = 5,
) -> None:
    for attempt in range(1, max_retries + 1):
        try:
            await client.delete_messages(entity, chunk)
            return
        except FloodWaitError as exc:
            wait_secs = exc.seconds + 1
            console.print(
                f"[yellow]FloodWait ({attempt}/{max_retries}): waiting {wait_secs}s...[/yellow]"
            )
            await asyncio.sleep(wait_secs)
    raise RuntimeError(f"Exceeded {max_retries} FloodWait retries for batch starting at {chunk[0]}")
