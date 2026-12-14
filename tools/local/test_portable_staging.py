"""Check that HIP packaging never leaves a persistent staging copy."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import r9700_deploy as builder


class HipStagingTests(unittest.TestCase):
    def test_staging_is_removed_after_success_and_failure(self):
        for fail in (False, True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                local = root / '.strata-local'
                local.mkdir()
                (local / 'rocm-root.txt').write_text('sdk', encoding='utf-8')
                stages = []

                def package(command, **kwargs):
                    self.assertIn('--no-archive', command)
                    stage = Path(command[command.index('--out') + 1])
                    stages.append(stage)
                    payload = stage / 'strata-windows-x64-hip'
                    payload.mkdir()
                    (payload / 'strata.exe').write_bytes(b'engine')
                    if fail:
                        raise subprocess.CalledProcessError(1, command)

                with patch.object(builder, 'LOCAL', local), patch.object(builder.subprocess, 'run', package):
                    if fail:
                        with self.assertRaises(subprocess.CalledProcessError):
                            builder.stage_hip(root / 'export')
                        self.assertFalse((root / 'export').exists())
                    else:
                        builder.stage_hip(root / 'export')
                        self.assertEqual((root / 'export/bin/strata.exe').read_bytes(), b'engine')
                self.assertEqual(len(stages), 1)
                self.assertFalse(stages[0].exists())


if __name__ == '__main__':
    unittest.main()
