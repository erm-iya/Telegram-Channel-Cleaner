import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from channel_cleaner.planner import build_deletion_plan, chunk_ids, parse_channel_target


class PlannerTests(unittest.TestCase):
    def test_parse_channel_target_formats(self) -> None:
        self.assertEqual(parse_channel_target("@my_channel"), "@my_channel")
        self.assertEqual(parse_channel_target("https://t.me/my_channel/42"), "@my_channel")
        self.assertEqual(parse_channel_target("-1001234567890"), -1001234567890)
        with self.assertRaises(ValueError):
            parse_channel_target("not valid!!")

    def test_plan_preserves_head_tail_and_pinned(self) -> None:
        ids = list(range(1, 31))
        plan = build_deletion_plan(ids, keep_first=5, keep_last=5, pinned_ids={10, 15, 2})
        self.assertEqual(plan.total_count, 30)
        self.assertEqual(plan.skipped_pinned, 2)
        self.assertNotIn(1, plan.target_ids)
        self.assertNotIn(5, plan.target_ids)
        self.assertNotIn(10, plan.target_ids)
        self.assertNotIn(15, plan.target_ids)
        self.assertNotIn(26, plan.target_ids)
        self.assertEqual(plan.delete_count, 18)

    def test_plan_handles_zero_keep_last(self) -> None:
        plan = build_deletion_plan([1, 2, 3, 4, 5], keep_first=2, keep_last=0)
        self.assertEqual(plan.target_ids, [3, 4, 5])

    def test_plan_handles_insufficient_messages(self) -> None:
        plan = build_deletion_plan([1, 2, 3], keep_first=2, keep_last=2)
        self.assertEqual(plan.target_ids, [])

    def test_chunk_ids_validates_bounds(self) -> None:
        self.assertEqual(chunk_ids([1, 2, 3, 4, 5], batch_size=2), [[1, 2], [3, 4], [5]])
        with self.assertRaises(ValueError):
            chunk_ids([1, 2], batch_size=101)
        with self.assertRaises(ValueError):
            chunk_ids([1, 2], batch_size=0)


if __name__ == "__main__":
    unittest.main()
