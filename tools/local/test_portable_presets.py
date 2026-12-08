"""CPU checks for portable preset switching and generated launchers."""
import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from portable_presets import write_presets, write_cuda_presets
from portable_cuda import stage_cuda, update_manifest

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

    def test_cuda_profiles_share_models_and_preserve_radeon_files(self):
        base = {'exe': 'bin/strata.exe', 'backend': 'hip', 'gpu': 0,
                'host': '0.0.0.0', 'lib_dirs': ['bin/rocm/bin'],
                'env': {'HIP_PATH': 'bin/rocm', 'ROCM_PATH': 'bin/rocm',
                        'HIP_VISIBLE_DEVICES': '0', 'STRATA_HIPBLASLT_TUNING': '1'},
                'args': ['--native', 'models/shared.gguf', '--max-context', '131072'],
                'vision': {'exe': 'bin/strata-vision.exe', 'gpu': False}}
        write_presets(self.root, base)
        original = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        created = write_cuda_presets(self.root)
        self.assertEqual(len(created), 39)
        for path, data in original.items():
            self.assertEqual(path.read_bytes(), data, str(path))
        for path in (self.root / 'configs').glob('gsq-cuda*.json'):
            cfg = json.loads(path.read_text())
            hip = json.loads(path.with_name(path.name.replace('gsq-cuda', 'gsq')).read_text())
            self.assertEqual(cfg['exe'], 'bin/cuda/strata.exe')
            self.assertEqual(cfg['backend'], 'cuda')
            self.assertEqual(cfg['env'], {'CUDA_VISIBLE_DEVICES': '0'})
            self.assertEqual(cfg['args'], hip['args'])
            self.assertEqual(cfg['vision'], hip['vision'])
            self.assertEqual(cfg['host'], '127.0.0.1')
        for ext in ('bat', 'sh'):
            self.assertIn('--preset gsq-cuda', (self.root / f'START-CUDA.{ext}').read_text())

    def test_cuda_staging_rejects_a_hip_build_before_writing(self):
        build = self.root / 'build'
        build.mkdir()
        (build / 'CMakeCache.txt').write_text(
            'STRATA_ENABLE_CUDA:BOOL=OFF\nSTRATA_ENABLE_HIP:BOOL=ON\nSTRATA_GEOMETRY:STRING=q4_lite\n')
        with self.assertRaisesRegex(ValueError, 'CUDA-only'):
            stage_cuda(self.root / 'deploy', build)
        self.assertFalse((self.root / 'deploy').exists())

    def test_additive_manifest_keeps_existing_model_hash(self):
        original = {'path': 'models/shared.gguf', 'bytes': 123, 'sha256': 'existing-model-hash'}
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps({'files': [original], 'source_commit': 'original'}))
        new = self.root / 'cuda.dll'
        new.write_bytes(b'new-library')
        update_manifest(self.root, [new])
        result = json.loads(manifest.read_text())
        entries = {item['path']: item for item in result['files']}
        self.assertEqual(entries[original['path']], original)
        self.assertEqual(result['source_commit'], 'original')
        self.assertEqual(entries['cuda.dll']['sha256'], hashlib.sha256(b'new-library').hexdigest())


if __name__ == '__main__':
    unittest.main()
