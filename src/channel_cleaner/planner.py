from __future__ import annotations

from dataclasses import dataclass
import re

USERNAME_RE = re.compile(r"^@[A-Za-z][A-Za-z0-9_]{3,31}$")
DEFAULT_KEEP = 10
DEFAULT_BATCH_SIZE = 100


@dataclass(frozen=True)
class DeletionPlan:
    total_count: int
    keep_first: int
    keep_last: int
    target_ids: list[int]
    skipped_pinned: int = 0

    @property
    def delete_count(self) -> int:
        return len(self.target_ids)

    @property
    def kept_count(self) -> int:
        return self.total_count - self.delete_count

    def batches(self, batch_size: int = DEFAULT_BATCH_SIZE) -> list[list[int]]:
        return chunk_ids(self.target_ids, batch_size)


def parse_channel_target(raw: str) -> str | int:
    """Parse a channel target (`@username`, `t.me/username`, or numeric ID)."""
    value = raw.strip()
    if not value:
        raise ValueError("Channel target cannot be empty.")

    for prefix in ("https://t.me/", "http://t.me/", "t.me/"):
        if value.lower().startswith(prefix):
            slug = value[len(prefix) :].split("/", 1)[0].split("?", 1)[0]
            if slug and not slug.startswith("+"):
                value = f"@{slug}"
            break

    if USERNAME_RE.match(value):
        return value

    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(
            f"Invalid channel target {raw!r}. Use @username, t.me/username, or a numeric ID."
        ) from exc


def build_deletion_plan(
    message_ids: list[int],
    *,
    keep_first: int = DEFAULT_KEEP,
    keep_last: int = DEFAULT_KEEP,
    pinned_ids: set[int] | None = None,
    keep_pinned: bool = True,
) -> DeletionPlan:
    """Compute which message IDs to delete while preserving boundary and pinned messages."""
    if keep_first < 0 or keep_last < 0:
        raise ValueError("Keep counts must be non-negative integers.")

    unique_sorted = sorted(set(message_ids))
    total = len(unique_sorted)

    if total <= keep_first + keep_last:
        return DeletionPlan(
            total_count=total,
            keep_first=keep_first,
            keep_last=keep_last,
            target_ids=[],
        )

    end = total - keep_last if keep_last > 0 else total
    candidates = unique_sorted[keep_first:end]

    if keep_pinned and pinned_ids:
        filtered = [mid for mid in candidates if mid not in pinned_ids]
        skipped = len(candidates) - len(filtered)
    else:
        filtered = candidates
        skipped = 0

    return DeletionPlan(
        total_count=total,
        keep_first=keep_first,
        keep_last=keep_last,
        target_ids=filtered,
        skipped_pinned=skipped,
    )


def chunk_ids(ids: list[int], batch_size: int = DEFAULT_BATCH_SIZE) -> list[list[int]]:
    """Split IDs into Telegram-safe deletion batches (1..=100)."""
    if not 1 <= batch_size <= 100:
        raise ValueError("batch_size must be between 1 and 100.")
    return [ids[i : i + batch_size] for i in range(0, len(ids), batch_size)]
