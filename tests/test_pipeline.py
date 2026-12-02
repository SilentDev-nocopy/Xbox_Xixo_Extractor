import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

from xbox_core import BINARY, Processor, archive_contains_iso


@unittest.skipUnless(BINARY.is_file(), "extract-xiso is not built")
class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Path(tempfile.mkdtemp(prefix="xbox-extractor-test-"))
        self.source = self.temp / "source"
        self.output = self.temp / "output"
        self.source.mkdir()
        self.output.mkdir()

        game = self.source / "sample_game"
        (game / "subdir").mkdir(parents=True)
        (game / "default.xbe").write_text("not a real xbe\n", encoding="utf-8")
        (game / "subdir" / "data.txt").write_text("hello\n", encoding="utf-8")

        subprocess.run(
            [str(BINARY), "-c", str(game)],
            cwd=str(self.source),
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=120,
        )

        raw_iso = self.source / "sample_game.iso"
        self.iso = self.source / "Test Game  (axekin.com).iso"
        raw_iso.rename(self.iso)

        self.input_zip = self.source / "input.zip"
        with zipfile.ZipFile(self.input_zip, "w", zipfile.ZIP_STORED) as archive:
            archive.write(self.iso, arcname=self.iso.name)

    def tearDown(self) -> None:
        shutil.rmtree(self.temp, ignore_errors=True)

    def _processor(self) -> Processor:
        return Processor(
            self.output,
            log=lambda _text: None,
            status=lambda _text: None,
        )

    def test_archive_pipeline_creates_cleaned_zip(self) -> None:
        results = self._processor().process_item(self.input_zip)

        self.assertEqual([result.status for result in results], ["success"])
        self.assertTrue(self.input_zip.exists(), "source archive must be kept")

        output_zip = self.output / "Test Game.zip"
        self.assertTrue(output_zip.is_file())
        self.assertFalse((self.output / "Test Game").exists())

        with zipfile.ZipFile(output_zip) as archive:
            names = set(archive.namelist())

        self.assertIn("Test Game/default.xbe", names)
        self.assertIn("Test Game/subdir/data.txt", names)

    def test_archive_with_multiple_isos_processes_all(self) -> None:
        second_game = self.source / "second_game"
        second_game.mkdir()
        (second_game / "default.xbe").write_text("dummy\n", encoding="utf-8")

        subprocess.run(
            [str(BINARY), "-c", str(second_game)],
            cwd=str(self.source),
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=120,
        )

        second_iso = self.source / "Second Game  (axekin.com).iso"
        (self.source / "second_game.iso").rename(second_iso)

        multi_zip = self.source / "multi.zip"
        with zipfile.ZipFile(multi_zip, "w", zipfile.ZIP_STORED) as archive:
            archive.write(self.iso, arcname=self.iso.name)
            archive.write(second_iso, arcname=second_iso.name)

        results = self._processor().process_item(multi_zip)

        self.assertEqual(
            sorted(result.status for result in results), ["success", "success"]
        )
        self.assertTrue((self.output / "Test Game.zip").is_file())
        self.assertTrue((self.output / "Second Game.zip").is_file())

    def test_existing_zip_is_skipped(self) -> None:
        processor = self._processor()
        first = processor.process_item(self.input_zip)
        second = self._processor().process_item(self.input_zip)

        self.assertEqual([result.status for result in first], ["success"])
        self.assertEqual([result.status for result in second], ["skipped"])

    def test_folder_input_finds_archive(self) -> None:
        results = self._processor().process_item(self.source)

        statuses = [result.status for result in results]
        self.assertIn("success", statuses)
        self.assertTrue((self.output / "Test Game.zip").is_file())

    def test_archive_contains_iso(self) -> None:
        self.assertTrue(archive_contains_iso(self.input_zip))

        output_zip = self.output / "finished.zip"
        with zipfile.ZipFile(output_zip, "w") as archive:
            archive.writestr("Test Game/default.xbe", "data")
        self.assertFalse(archive_contains_iso(output_zip))

    def test_source_zip_is_not_overwritten_when_output_is_same_folder(self) -> None:
        source_zip = self.source / "Test Game.zip"
        shutil.copy2(self.input_zip, source_zip)

        results = Processor(
            self.source,
            log=lambda _text: None,
            status=lambda _text: None,
        ).process_item(source_zip)

        self.assertEqual([result.status for result in results], ["success"])
        self.assertTrue(source_zip.is_file())
        self.assertTrue(
            archive_contains_iso(source_zip),
            "the source archive must still contain its ISO",
        )
        self.assertTrue((self.source / "Test Game (extracted).zip").is_file())
        self.assertFalse((self.source / "Test Game").exists())


if __name__ == "__main__":
    unittest.main()
