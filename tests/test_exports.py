"""Regression checks for export sizing and safe file replacement."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

SPEC = importlib.util.spec_from_file_location("converter", Path(__file__).parents[1] / "PY3imageascii.py")
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.result = {"artwork": Image.new("RGB", (321, 199), "navy"), "plain": "# .", "ansi": "\033[34m# .\033[0m"}

    def test_dimensions_and_invalid_values(self):
        self.assertEqual(app.export_image_size((321, 199), 50), (160, 100))
        self.assertEqual(app.export_image_size((321, 199), 200), (642, 398))
        self.assertEqual(app.export_image_size((1, 1), 10), (1, 1))
        for value in ("", "abc", "nan", "inf", -1, 0, 9, 401):
            with self.subTest(value=value), self.assertRaises(ValueError):
                app.export_image_size((321, 199), value)
        with self.assertRaises(ValueError):
            app.export_image_size((12000, 12000), 100)

    def test_formats_and_source_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            for extension in ("png", "jpg", "jpeg"):
                path = Path(directory) / ("output." + extension)
                app.export_conversion(self.result, path, 200)
                with Image.open(path) as image:
                    self.assertEqual(image.size, (642, 398))
            for extension, key in (("txt", "plain"), ("ans", "ansi")):
                path = Path(directory) / ("output." + extension)
                app.export_conversion(self.result, path, 50)
                self.assertEqual(path.read_text(encoding="utf-8"), self.result[key])
            self.assertEqual(self.result["artwork"].size, (321, 199))

    def test_failed_write_preserves_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "output.png"
            path.write_bytes(b"original")
            with patch.object(Image.Image, "save", side_effect=OSError("Disk full")):
                with self.assertRaises(OSError):
                    app.export_conversion(self.result, path, 50)
            self.assertEqual(path.read_bytes(), b"original")
            self.assertEqual(list(Path(directory).iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
