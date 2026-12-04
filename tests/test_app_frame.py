"""Check that coordinate taps are moved onto the app's window on the iPad screen.

The numbers are from an iPad Air 3 (834x1112 points) in Full Screen Apps mode,
where 谜圈 shows its 375x667 window at 117,22 with size 600x1067: its search
bar is at about (225, 42) in app coordinates and (477, 89) on the screen.

    python3 -m unittest discover tests
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import miquan_ipad_appium_scraper as ipad  # noqa: E402

FRAME = (117.0, 22.0, 600.0, 1067.0)
APP_SIZE = {"width": 375, "height": 667}


class FakeDriver:
    def __init__(self):
        self.calls = []

    def get_window_size(self):
        return APP_SIZE

    def execute_script(self, script, *args):
        self.calls.append((script, args))


class AppFrameTest(unittest.TestCase):
    def test_parse(self):
        self.assertIsNone(ipad.parse_app_frame(None))
        self.assertIsNone(ipad.parse_app_frame(""))
        self.assertEqual(ipad.parse_app_frame("117,22,600,1067"), FRAME)
        with self.assertRaises(ValueError):
            ipad.parse_app_frame("117,22,600")
        with self.assertRaises(ValueError):
            ipad.parse_app_frame("117,22,0,1067")

    def test_corners_and_search_bar(self):
        self.assertEqual(ipad.to_screen_point(0, 0, APP_SIZE, FRAME), (117, 22))
        self.assertEqual(ipad.to_screen_point(375, 667, APP_SIZE, FRAME), (717, 1089))
        self.assertEqual(ipad.to_screen_point(225, 42, APP_SIZE, FRAME), (477, 89))

    def test_tap_and_drag_are_mapped(self):
        driver = FakeDriver()
        ipad.map_coordinate_gestures(driver, FRAME)
        driver.execute_script("mobile: tap", {"x": 225, "y": 42})
        driver.execute_script(
            "mobile: dragFromToForDuration",
            {"duration": 0.5, "fromX": 187, "fromY": 560, "toX": 187, "toY": 187},
        )
        self.assertEqual(driver.calls[0], ("mobile: tap", ({"x": 477, "y": 89},)))
        self.assertEqual(
            driver.calls[1],
            (
                "mobile: dragFromToForDuration",
                ({"duration": 0.5, "fromX": 416, "fromY": 918, "toX": 416, "toY": 321},),
            ),
        )

    def test_other_calls_unchanged(self):
        driver = FakeDriver()
        ipad.map_coordinate_gestures(driver, FRAME)
        element_tap = {"elementId": "abc", "x": 5, "y": 5}
        driver.execute_script("mobile: tap", element_tap)
        driver.execute_script("mobile: scroll", {"direction": "down"})
        driver.execute_script("mobile: launchApp", {"bundleId": "com.juhaowan123.www"})
        self.assertEqual(driver.calls[0], ("mobile: tap", (element_tap,)))
        self.assertEqual(driver.calls[1], ("mobile: scroll", ({"direction": "down"},)))
        self.assertEqual(driver.calls[2][1], ({"bundleId": "com.juhaowan123.www"},))


if __name__ == "__main__":
    unittest.main()
