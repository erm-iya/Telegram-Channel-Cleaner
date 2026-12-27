import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from channel_cleaner.config import load_config


class ConfigTests(unittest.TestCase):
    def test_loads_from_env(self) -> None:
        with mock.patch.dict(
            os.environ,
            {"TG_API_ID": "999111", "TG_API_HASH": "abc123", "TG_SESSION_PATH": "custom.session"},
            clear=False,
        ):
            cfg = load_config()
        self.assertEqual(cfg.api_id, 999111)
        self.assertEqual(cfg.api_hash, "abc123")
        self.assertEqual(cfg.session_path, Path("custom.session"))

    def test_rejects_missing_or_invalid_credentials(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                load_config()
        with mock.patch.dict(os.environ, {"TG_API_ID": "notanint", "TG_API_HASH": "x"}, clear=True):
            with self.assertRaises(ValueError):
                load_config()


if __name__ == "__main__":
    unittest.main()
