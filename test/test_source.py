import tempfile
import unittest
import zipfile
from pathlib import Path

from src.model.source import Source


class TestSource(unittest.TestCase):
    """Unit tests for the Source class using directories and ZIP archives.

    Attributes:
        temp_dir (tempfile.TemporaryDirectory): Temporary working directory for the tests.
        base_path (Path): Base path of the temporary directory.
        dir_path (Path): Path to the generated test directory containing sample files.
        zip_path (Path): Path to the generated test ZIP archive.
    """

    def setUp(self):
        """Creates a temporary directory and a ZIP archive before each test."""
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)

        # 1. Testverzeichnis aufbauen
        self.dir_path = self.base_path / "test_folder"
        sub_dir = self.dir_path / "SubDir"
        sub_dir.mkdir(parents=True)

        (self.dir_path / "root.txt").write_text("Hallo Welt", encoding="utf-8-sig")
        (sub_dir / "NestedFile.TXT").write_bytes(b"\x00\x01\x02\xff")

        # 2. Identisches ZIP-Archiv aufbauen
        self.zip_path = self.base_path / "archive.zip"
        with zipfile.ZipFile(self.zip_path, "w") as zf:
            zf.writestr("root.txt", "Hallo Welt".encode("utf-8-sig"))
            zf.writestr("SubDir/NestedFile.TXT", b"\x00\x01\x02\xff")
            zf.writestr("EmptyDir/", "")  # Verzeichniseintrag (soll ignoriert werden)

    def tearDown(self):
        """Cleans up the temporary files after each test."""
        self.temp_dir.cleanup()

    # --- Tests für Verzeichnisse ---

    def test_dir_find_exact(self):
        """Tests finding files in directories using exact case matching."""
        src = Source(self.dir_path)
        self.assertEqual(src.find("root.txt"), "root.txt")
        self.assertEqual(src.find("SubDir/NestedFile.TXT"), "SubDir/NestedFile.TXT")

    def test_dir_find_case_insensitive(self):
        """Tests case-insensitive file lookup in directories."""
        src = Source(self.dir_path)
        self.assertEqual(src.find("ROOT.TXT"), "root.txt")
        self.assertEqual(src.find("subdir/nestedfile.txt"), "SubDir/NestedFile.TXT")

    def test_dir_find_non_existent(self):
        """Tests that None is returned when searching for non-existent files in directories."""
        src = Source(self.dir_path)
        self.assertIsNone(src.find("nicht_vorhanden.txt"))

    def test_dir_read_text_and_bytes(self):
        """Tests reading text (including BOM removal) and bytes from directories."""
        src = Source(self.dir_path)
        # UTF-8-BOM muss beim Dekodieren entfernt werden
        self.assertEqual(src.read_text("root.txt"), "Hallo Welt")
        self.assertEqual(src.read_bytes("SubDir/NestedFile.TXT"), b"\x00\x01\x02\xff")

    def test_dir_read_missing_raises_key_error(self):
        """Tests that reading non-existent files raises a KeyError."""
        src = Source(self.dir_path)
        with self.assertRaises(KeyError):
            src.read_bytes("unbekannt.txt")
        with self.assertRaises(KeyError):
            src.read_text("unbekannt.txt")

    # --- Tests für ZIP-Archive ---

    def test_zip_init_and_find(self):
        """Tests ZIP archive initialization, ignoring empty directories, and file lookup."""
        src = Source(self.zip_path)
        self.assertNotIn("EmptyDir/", src.files)
        self.assertEqual(src.find("root.txt"), "root.txt")
        self.assertEqual(src.find("subdir/nestedfile.txt"), "SubDir/NestedFile.TXT")

    def test_zip_read_text_and_bytes(self):
        """Tests reading text and binary files from a ZIP archive."""
        src = Source(self.zip_path)
        self.assertEqual(src.read_text("root.txt"), "Hallo Welt")
        self.assertEqual(src.read_bytes("SubDir/NestedFile.TXT"), b"\x00\x01\x02\xff")

    def test_invalid_encoding_replacement(self):
        """Tests that invalid UTF-8 bytes are replaced with the Unicode replacement character."""
        src = Source(self.zip_path)
        # Ungültiges Byte (\xff) muss durch das Replacement-Zeichen ersetzt werden
        text = src.read_text("SubDir/NestedFile.TXT")
        self.assertIn("\ufffd", text)

    # --- Tests für Fehlerfälle ---

    def test_non_existent_path_raises(self):
        """Tests that providing a non-existent path raises a FileNotFoundError."""
        with self.assertRaises(FileNotFoundError):
            Source(self.base_path / "existiert_nicht")

    def test_invalid_zip_file_raises(self):
        """Tests that a corrupted or invalid ZIP file raises a BadZipFile error."""
        bad_zip = self.base_path / "defekt.zip"
        bad_zip.write_text("kein gültiges zip", encoding="utf-8")
        with self.assertRaises(zipfile.BadZipFile):
            Source(bad_zip)


if __name__ == "__main__":
    unittest.main()
