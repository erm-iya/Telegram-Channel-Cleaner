"""Modern Telegram channel message pruner."""

from .planner import DeletionPlan, build_deletion_plan, chunk_ids, parse_channel_target

__all__ = [
    "DeletionPlan",
    "build_deletion_plan",
    "chunk_ids",
    "parse_channel_target",
]
__version__ = "2.0.0"
