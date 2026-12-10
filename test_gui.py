
import sys
import unittest
from pathlib import Path
import tempfile

# Add project directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

import typing_speed_checker as app


class TestTypingSpeedChecker(unittest.TestCase):

    def test_app_imports(self):
        """Check that the main application imports successfully."""
        self.assertIsNotNone(app)

    def test_required_classes_exist(self):
        """Check that the application's main classes are available."""
        required_classes = [
            "TypingEngine",
            "StatsTracker",
            "Theme",
            "Storage",
        ]

        for class_name in required_classes:
            with self.subTest(class_name=class_name):
                self.assertTrue(
                    hasattr(app, class_name),
                    f"{class_name} is missing from the application"
                )

    def test_lerp_color_exists(self):
        """Check that the color interpolation helper exists."""
        self.assertTrue(hasattr(app, "lerp_color"))
        self.assertTrue(callable(app.lerp_color))

    def test_storage_initialization(self):
        """Check that history storage can be initialized."""
        with tempfile.TemporaryDirectory() as temp_dir:
            history_file = Path(temp_dir) / "history.json"

            storage = app.Storage(history_file)

            self.assertIsNotNone(storage)
            self.assertEqual(storage.path, history_file)

    def test_theme_class(self):
        """Check that the Theme class can be initialized."""
        theme = app.Theme()
        self.assertIsNotNone(theme)


if __name__ == "__main__":
    unittest.main(verbosity=2)
