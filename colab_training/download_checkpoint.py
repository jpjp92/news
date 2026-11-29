"""Colab 체크포인트를 파일별 64 MiB 파트로 회수하고 SHA256을 검증한다."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent


def cli(*args, **kwargs):
    command = ['colab']
    if (ROOT / '.cache/colab/credentials.json').is_file():
        command = ['bash', str(SCRIPT_DIR / 'colab.sh')]
    return subprocess.run(command + list(args), check=True, **kwargs)


def download(session, remote_dir, destination):
    # 중간 epoch 체크포인트는 제외하고 최종 가중치/config/tokenizer만 회수한다.
    script = '''import hashlib, json, tempfile
from pathlib import Path
source = Path(REMOTE_DIR)
files = sorted(p for p in source.iterdir() if p.is_file())
if not any(p.suffix in ('.safetensors', '.bin') for p in files):
    raise RuntimeError('최종 모델 가중치가 없습니다.')
parts_dir = Path(tempfile.mkdtemp(prefix='news-export-', dir='/content'))
manifest = []
for f in files:
    entry = {'name': f.name, 'parts': []}
    with f.open('rb') as handle:
        while chunk := handle.read(64 * 1024 * 1024):
            part = parts_dir / str(sum(len(e['parts']) for e in manifest) + len(entry['parts']))
            part.write_bytes(chunk)
            entry['parts'].append({'path': str(part), 'sha256': hashlib.sha256(chunk).hexdigest()})
    manifest.append(entry)
print('CHECKPOINT_MANIFEST ' + json.dumps(manifest))
'''
    with tempfile.TemporaryDirectory(prefix='news-checkpoint-') as temp:
        temp = Path(temp)
        script_path = temp / 'export.py'
        script_path.write_text('REMOTE_DIR = ' + repr(remote_dir) + '\n' + script)
        result = cli('exec', '-s', session, '-f', str(script_path), capture_output=True, text=True)
        line = next((s for s in result.stdout.splitlines() if s.startswith('CHECKPOINT_MANIFEST ')), None)
        if line is None:
            raise RuntimeError('체크포인트 manifest를 받지 못했습니다. 원격 세션을 확인하세요.')
        manifest = json.loads(line.split(' ', 1)[1])
        destination = Path(destination)
        destination.mkdir(parents=True, exist_ok=True)
        for entry in manifest:
            name = entry['name']
            if name != Path(name).name:
                raise ValueError('잘못된 체크포인트 파일명')
            target = destination / name
            fd, staging = tempfile.mkstemp(prefix='.' + name, dir=destination)
            try:
                with os.fdopen(fd, 'wb') as out:
                    for part in entry['parts']:
                        local = temp / 'part'
                        cli('download', '-s', session, part['path'], str(local), stdout=subprocess.DEVNULL)
                        with local.open('rb') as handle:
                            if hashlib.file_digest(handle, 'sha256').hexdigest() != part['sha256']:
                                raise RuntimeError('체크포인트 파트 SHA256 불일치')
                            handle.seek(0)
                            shutil.copyfileobj(handle, out)
                        local.unlink()
                os.replace(staging, target)
                print(f'체크포인트 저장: {name}', flush=True)
            finally:
                if os.path.exists(staging):
                    os.unlink(staging)
        cleanup_path = temp / 'cleanup.py'
        part_paths = [part['path'] for entry in manifest for part in entry['parts']]
        cleanup_path.write_text('from pathlib import Path\n' +
                                '\n'.join(f'Path({p!r}).unlink(missing_ok=True)' for p in part_paths))
        cli('exec', '-s', session, '-f', str(cleanup_path), stdout=subprocess.DEVNULL)


if __name__ == '__main__':
    download(*sys.argv[1:])
