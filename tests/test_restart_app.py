"""Check that 谜圈 is restarted before every Nth search when asked to.

    python3 -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import miquan_ipad_appium_scraper as ipad  # noqa: E402


class RestartAppEvery(unittest.TestCase):
    def test_restarts_first_and_before_every_third_search(self):
        events = []
        go = ipad.restart_app_every(lambda driver: events.append("search"), 3)
        with mock.patch.object(ipad, "relaunch_app", lambda driver: events.append("restart")):
            for _ in range(7):
                go(None)
        self.assertEqual(
            events,
            ["restart"] + ["search"] * 3 + ["restart"] + ["search"] * 3 + ["restart", "search"],
        )


if __name__ == "__main__":
    unittest.main()
