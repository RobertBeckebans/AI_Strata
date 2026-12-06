"""CPU checks for portable preset switching and generated launchers."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from portable_presets import write_presets

spec = importlib.util.spec_from_file_location('portable', Path(__file__).parent / 'portable/portable.py')
portable = importlib.util.module_from_spec(spec)
spec.loader.exec_module(portable)


class PresetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.state = patch.object(portable, 'STATE', self.root)
        self.state.start()
        self.addCleanup(self.state.stop)
        self.old = {'args': ['--max-context', '131072']}
        self.new = {'args': ['--max-context', '655360']}
        self.config = self.root / 'gsq.json'
        self.config.write_text(json.dumps(self.old), encoding='utf-8')
        self.runtime = Mock()
        self.runtime.status.return_value = {
            'ok': True, 'generation_ready': True, 'state': 'ready',
            'owner_id': 'a' * 32, 'instance_id': 'b' * 32}
        self.runtime.plan_restart.return_value = {'ok': True, 'candidate_source_sha256': 'c' * 64}
        self.runtime.restart.return_value = {'ok': True, 'generation_ready': True}

    def test_same_config_does_not_restart(self):
        portable.start_config(self.old, Mock(), self.runtime)
        self.runtime.restart.assert_not_called()
        self.runtime.start.assert_not_called()

    def test_switch_uses_attested_restart(self):
        portable.start_config(self.new, Mock(), self.runtime)
        call = self.runtime.restart.call_args
        self.assertEqual(call.args, ('portable-gsq',))
        self.assertEqual(call.kwargs['expected_owner_id'], 'a' * 32)
        self.assertEqual(call.kwargs['expected_instance_id'], 'b' * 32)
        self.assertEqual(call.kwargs['expected_source_sha256'], 'c' * 64)
        self.assertTrue(call.kwargs['allow_source_switch'])
        self.assertEqual(json.loads(self.config.read_text()), self.new)
        self.runtime.stop.assert_not_called()

    def test_failed_preflight_preserves_source_and_running_server(self):
        self.runtime.plan_restart.return_value = {'ok': False, 'error': 'bad_config'}
        with self.assertRaisesRegex(RuntimeError, 'bad_config'):
            portable.start_config(self.new, Mock(), self.runtime)
        self.assertEqual(json.loads(self.config.read_text()), self.old)
        self.runtime.restart.assert_not_called()

    def test_failed_restart_restores_original_source(self):
        self.runtime.restart.return_value = {'ok': False, 'rolled_back': True}
        self.assertFalse(portable.start_config(self.new, Mock(), self.runtime)['ok'])
        self.assertEqual(json.loads(self.config.read_text()), self.old)

    def test_busy_server_source_is_not_changed(self):
        self.runtime.status.return_value = {'state': 'starting'}
        with self.assertRaisesRegex(RuntimeError, 'busy'):
            portable.start_config(self.new, Mock(), self.runtime)
        self.assertEqual(json.loads(self.config.read_text()), self.old)

    def test_stopped_server_starts_with_selected_config(self):
        self.runtime.status.return_value = {'state': 'stopped'}
        self.runtime.start.return_value = {'ok': True, 'generation_ready': True}
        profiles = Mock()
        portable.start_config(self.new, profiles, self.runtime)
        profiles.create.assert_called_once_with('portable-gsq', str(self.config))
        self.runtime.start.assert_called_once_with('portable-gsq', wait=300)
        self.assertEqual(json.loads(self.config.read_text()), self.new)

    def test_preset_paths_cannot_escape_bundle(self):
        with self.assertRaisesRegex(ValueError, 'Unknown preset'):
            portable.resolve_config('../outside')

    def test_generator_preserves_default_and_pairs_shells(self):
        base = {'args': ['--max-context', '131072', '--prefill', '4096'],
                'vision': {'gpu': False}}
        write_presets(self.root, base)
        self.assertEqual(json.loads((self.root / 'configs/gsq.json').read_text()), base)
        self.assertEqual(base['args'], ['--max-context', '131072', '--prefill', '4096'])
        for config_path in (self.root / 'configs').glob('gsq-*.json'):
            cfg = json.loads(config_path.read_text())
            label = config_path.stem.rsplit('-', 1)[1]
            expected_tokens = {'128k': 131072, '256k': 262144, '512k': 524288,
                               '640k': 655360, '768k': 786432, '1m': 1048576}
            flags = dict(zip(cfg['args'][::2], cfg['args'][1::2]))
            self.assertEqual(int(flags['--max-context']), expected_tokens[label])
            suffix = config_path.stem.removeprefix('gsq-')
            variant = '16gb-' if suffix.startswith('16gb-') else ''
            name = f'qwen4-35b-a3b-gsq-{variant}mtp-{label}'
            for ext in ('bat', 'sh'):
                script = (self.root / f'{name}.{ext}').read_text()
                self.assertIn(f'--preset {config_path.stem}', script)
                self.assertIn('uv.exe" run --offline', script)
                self.assertIn('--no-python-downloads', script)
                self.assertIn('--no-project', script)
            if variant:
                self.assertEqual(flags['--kv-resident'], '20480')
                self.assertEqual(flags['--conversation-cache-mib'], '0')
        self.assertEqual(len(list((self.root / 'configs').glob('gsq-*.json'))), 12)


if __name__ == '__main__':
    unittest.main()
