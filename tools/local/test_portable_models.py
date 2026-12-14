"""Check model staging before removing the retired preparation folders."""
from pathlib import Path
import tempfile
import unittest

from portable_models import MODEL_FILES, stage_models


class ModelStagingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / 'deploy/models/qwen4-gsq'
        self.destination = self.root / 'export/models/qwen4-gsq'
        for name in MODEL_FILES:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())

    def test_stages_complete_runtime_without_import_weights(self):
        (self.source / 'original-import.gguf').write_bytes(b'not a runtime asset')
        stage_models(self.source, self.destination)
        actual = {p.relative_to(self.destination).as_posix() for p in self.destination.rglob('*') if p.is_file()}
        self.assertEqual(actual, set(MODEL_FILES))
        for name in MODEL_FILES:
            self.assertEqual((self.destination / name).read_bytes(), (self.source / name).read_bytes())
        self.assertFalse((self.root / '.strata-local').exists())

    def test_missing_mtp_fails_before_destination_is_created(self):
        (self.source / 'mtp/experts.bin').unlink()
        with self.assertRaises(FileNotFoundError):
            stage_models(self.source, self.destination)
        self.assertFalse(self.destination.exists())

    def test_same_directory_is_not_rewritten(self):
        before = {name: (self.source / name).stat().st_mtime_ns for name in MODEL_FILES}
        stage_models(self.source, self.source)
        self.assertEqual(before, {name: (self.source / name).stat().st_mtime_ns for name in MODEL_FILES})

    def test_nested_destination_is_rejected(self):
        destination = self.source / 'nested'
        with self.assertRaises(ValueError):
            stage_models(self.source, destination)
        self.assertFalse(destination.exists())


if __name__ == '__main__':
    unittest.main()
