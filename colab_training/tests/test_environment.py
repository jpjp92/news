"""외부 DB/GPU 없이 페이지 조회, 실험 선택, 인증값 전달, 가중치 회수를 검증한다."""
import ast
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

TRAINING = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, TRAINING / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class EnvironmentTests(unittest.TestCase):
    def test_paginated_fetch_with_server_cap(self):
        expected = [{'title': str(i), 'sentiment': 'neutral'} for i in range(2396)]

        class Query:
            def __getattr__(self, name):
                return lambda *args, **kwargs: self

            @property
            def not_(self):
                return self

            def range(self, start, end):
                self.start, self.end = start, end
                return self

            def execute(self):
                return SimpleNamespace(data=expected[self.start:min(self.end + 1, self.start + 137)])

        for name in ('train_sentiment', 'test_electra', 'test_gemma4'):
            with self.subTest(script=name):
                tree = ast.parse((TRAINING / (name + '.py')).read_text())
                fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'fetch_data')
                scope = {'os': os, 'create_client': lambda *a, **k: Query(), 'ClientOptions': lambda **k: None}
                exec(compile(ast.Module(body=[fn], type_ignores=[]), name, 'exec'), scope)
                with patch.dict(os.environ, SUPABASE_URL='https://example.test', SUPABASE_KEY='test'):
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(scope['fetch_data'](), expected)

    def test_v2_and_invalid_experiment(self):
        source = (TRAINING / 'train_sentiment.py').read_text()
        start = source.index('_EXPERIMENT =')
        end = source.index('class WeightedTrainer', start)
        for name, scheduler in [('v2', 'cosine'), ('v4b', 'cosine_with_restarts')]:
            with patch.dict(os.environ, EXPERIMENT=name):
                scope = {'os': os}
                exec(source[start:end], scope)
                self.assertEqual(scope['LR_SCHEDULER'], scheduler)
        with patch.dict(os.environ, EXPERIMENT='typo'):
            with self.assertRaises(ValueError):
                exec(source[start:end], {'os': os})

    def test_environment_literals_and_permissions(self):
        module = load('build_remote_script')
        with tempfile.TemporaryDirectory() as temp:
            source, dest = Path(temp) / 'source.py', Path(temp) / 'remote.py'
            source.write_text('result = os.environ["SUPABASE_KEY"]')
            value = "quote'\\\nnot executable"
            with patch.dict(os.environ, SUPABASE_KEY=value, UNRELATED_SECRET='exclude'):
                module.build(source, dest)
                scope = {}
                exec(dest.read_text(), scope)
                self.assertEqual(scope['result'], value)
                self.assertNotIn('UNRELATED_SECRET', dest.read_text())
            self.assertEqual(dest.stat().st_mode & 0o777, 0o600)

    def test_checkpoint_transfer_and_corruption(self):
        module = load('download_checkpoint')
        for corrupt in (False, True):
            with self.subTest(corrupt=corrupt), tempfile.TemporaryDirectory() as temp:
                temp = Path(temp)
                remote, dest = temp / 'remote', temp / 'local'
                remote.mkdir()
                (remote / 'model.safetensors').write_bytes(b'weights' * 100)
                (remote / 'config.json').write_text('{}')
                (remote / 'checkpoint-1').mkdir()

                def fake_cli(*args, **kwargs):
                    if args[0] == 'exec':
                        code = Path(args[-1]).read_text().replace("dir='/content'", 'dir=' + repr(str(temp)))
                        code = code.replace("64 * 1024 * 1024", "128")
                        output = io.StringIO()
                        with contextlib.redirect_stdout(output):
                            exec(code, {})
                        return subprocess.CompletedProcess(args, 0, output.getvalue(), '')
                    shutil.copyfile(args[-2], args[-1])
                    if corrupt:
                        Path(args[-1]).write_bytes(b'corrupt')
                    return subprocess.CompletedProcess(args, 0)

                with patch.object(module, 'cli', fake_cli), contextlib.redirect_stdout(io.StringIO()):
                    if corrupt:
                        with self.assertRaisesRegex(RuntimeError, 'SHA256'):
                            module.download('test', str(remote), dest)
                        self.assertEqual(list(dest.iterdir()), [])
                    else:
                        module.download('test', str(remote), dest)
                        self.assertEqual((dest / 'model.safetensors').read_bytes(), (remote / 'model.safetensors').read_bytes())
                        self.assertFalse((dest / 'checkpoint-1').exists())


if __name__ == '__main__':
    unittest.main()
