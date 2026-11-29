"""Inspect staged blobs without printing secret values. This is a heuristic check, not a guarantee."""
import json
import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args])


def local_secrets():
    secrets = set()
    for name in ('.env', '.env.local'):
        path = ROOT / name
        if not path.is_file():
            continue
        for line in path.read_text().splitlines():
            match = re.match(r'\s*(?:export\s+)?([\w]+)\s*=\s*(.*)', line)
            if not match or not re.search(r'KEY|TOKEN|SECRET|PASSWORD', match[1], re.I):
                continue
            try:
                parts = shlex.split(match[2], comments=True)
            except ValueError:
                raise SystemExit(f'{name}: 환경값 파싱 실패. 값을 출력하지 않고 검사를 중단합니다.') from None
            if parts and len(parts[0]) >= 12 and not parts[0].startswith('MY_'):
                secrets.add(parts[0])
    path = ROOT / '.cache/colab/credentials.json'
    if path.is_file():
        data = json.loads(path.read_text())
        for name in ('token', 'refresh_token', 'client_secret'):
            value = data.get(name)
            if isinstance(value, str) and len(value) >= 12:
                secrets.add(value)
    return secrets


def main():
    paths = [p.decode() for p in git('diff', '--cached', '--name-only', '--diff-filter=ACMR', '-z').split(b'\0') if p]
    known = local_secrets()
    patterns = {
        'Google API key': rb'AIza[0-9A-Za-z_-]{30,}',
        'JWT': rb'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}',
        'GitHub token': rb'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})',
        'Supabase secret': rb'sb_secret_[A-Za-z0-9_-]{15,}',
        'AWS access key': rb'(?:AKIA|ASIA)[A-Z0-9]{16}',
        'private key': rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
        'OpenAI key': rb'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{30,}',
        'Google refresh token': rb'1//[A-Za-z0-9_-]{30,}',
    }
    findings = []
    for name in paths:
        path = Path(name)
        forbidden = (any(p in {'.cache', '.aws', 'logs', '__pycache__'} for p in path.parts)
                     or (path.name.startswith('.env') and path.name != '.env.example')
                     or path.name in {'credentials.json', 'token.json'}
                     or path.suffix in {'.safetensors', '.bin', '.pt', '.ckpt', '.log'})
        if forbidden:
            findings.append((name, '커밋 제외 대상 파일'))
            continue
        blob = git('show', ':' + name)
        if any(value.encode() in blob for value in known):
            findings.append((name, '로컬 비밀값과 일치'))
        for label, pattern in patterns.items():
            if re.search(pattern, blob):
                findings.append((name, label + ' 패턴'))
    if findings:
        for name, label in findings:
            print(f'FAIL {name}: {label} (값 숨김)')
        raise SystemExit(1)
    print(f'PASS: 스테이징 {len(paths)}개 파일에서 로컬 비밀값·알려진 키 패턴·제외 대상 파일 없음')


if __name__ == '__main__':
    main()
