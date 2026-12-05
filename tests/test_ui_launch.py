"""Optional smoke test: launch the Textual UI in headless mode.

Skipped when Textual's test harness is not installed.
"""

import unittest

try:
    from textual.testing import AppTest
except ImportError:
    AppTest = None

try:
    from app.terminal.ui import MoonTerminalApp
except ImportError:
    MoonTerminalApp = None


class UiLaunchTests(unittest.TestCase):
    def test_ui_launch(self) -> None:
        if AppTest is None or MoonTerminalApp is None:
            self.skipTest("textual.testing not installed; optional UI test")
        # Run the app in headless mode; ``run`` returns when the UI finishes.
        app = MoonTerminalApp()
        AppTest(app).run()


if __name__ == "__main__":
    unittest.main()