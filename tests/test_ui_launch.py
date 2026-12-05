"""Optional smoke test: launch the Textual UI in headless mode.

Skipped only when Textual's test harness is not installed. If the app itself
fails to import, the test fails rather than silently skipping.
"""

import unittest

try:
    from textual.testing import AppTest
except ImportError:
    AppTest = None


class UiLaunchTests(unittest.TestCase):
    def test_ui_launch(self) -> None:
        if AppTest is None:
            self.skipTest("textual.testing not installed; optional UI test")
        # Import inside the test so an app import failure is not masked by a
        # skipped test when the harness is present.
        from app.terminal.ui import MoonTerminalApp

        # Run the app in headless mode; ``run`` returns when the UI finishes.
        app = MoonTerminalApp()
        AppTest(app).run()


if __name__ == "__main__":
    unittest.main()