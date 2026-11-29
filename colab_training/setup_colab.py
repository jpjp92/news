"""Colab ADC 로그인 및 Supabase 학습 데이터 읽기 확인. 비밀값은 출력하지 않는다."""
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent


def login():
    from importlib.resources import files
    from google_auth_oauthlib.flow import InstalledAppFlow

    config = json.loads(files('colab_cli').joinpath('oauth_config.json').read_text())
    scopes = [
        'openid',
        'https://www.googleapis.com/auth/userinfo.profile',
        'https://www.googleapis.com/auth/userinfo.email',
        'https://www.googleapis.com/auth/cloud-platform',
        'https://www.googleapis.com/auth/colaboratory',
        'https://www.googleapis.com/auth/drive.file',
    ]
    flow = InstalledAppFlow.from_client_config(config, scopes=scopes)
    flow.redirect_uri = 'https://sdk.cloud.google.com/applicationdefaultauthcode.html'
    url, _ = flow.authorization_url(prompt='consent', token_usage='remote', access_type='offline')
    print('브라우저에서 로그인한 뒤 표시된 코드를 이 터미널에 입력하세요.\n' + url, flush=True)
    from getpass import getpass
    code = getpass('인증 코드 (화면에 표시되지 않음): ').strip()
    flow.fetch_token(code=code)
    if not flow.credentials.refresh_token:
        raise SystemExit('재사용 가능한 인증 토큰을 받지 못했습니다. 다시 로그인하세요.')
    dest = ROOT / '.cache/colab/credentials.json'
    dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # 접근 권한은 생성 시부터 소유자 전용. 토큰 원문은 출력하지 않는다.
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as handle:
        os.fchmod(handle.fileno(), 0o600)
        credentials = json.loads(flow.credentials.to_json())
        credentials['type'] = 'authorized_user'
        json.dump(credentials, handle)
    print('Colab 인증 저장 완료. bash colab_training/colab.sh sessions 로 확인하세요.')


def check_db():
    url, key = os.environ.get('SUPABASE_URL', ''), os.environ.get('SUPABASE_KEY', '')
    schema = os.environ.get('SUPABASE_SCHEMA', 'newsdash')
    if not url or not key:
        raise SystemExit('.env에 SUPABASE_URL과 SUPABASE_KEY를 설정하세요.')
    if not url.startswith('https://'):
        raise SystemExit('SUPABASE_URL은 https:// 주소여야 합니다.')
    query = 'select=title,summary,sentiment,sentiment_score,category&sentiment=not.is.null&title=not.is.null&limit=1'
    request = Request(url.rstrip('/') + '/rest/v1/article_summaries?' + query, headers={
        'apikey': key, 'Authorization': 'Bearer ' + key,
        'Accept-Profile': schema, 'Prefer': 'count=exact',
    })
    try:
        with urlopen(request, timeout=20) as response:
            rows = json.load(response)
            total = response.headers.get('Content-Range', '*/?').split('/')[-1]
    except HTTPError as exc:
        raise SystemExit(f'DB 읽기 실패: HTTP {exc.code}. URL·키·스키마·조회 권한을 확인하세요.') from None
    except URLError as exc:
        import socket
        if isinstance(exc.reason, socket.gaierror):
            message = 'DB 호스트 DNS 조회 실패: SUPABASE_URL의 프로젝트 주소를 확인하세요.'
        else:
            message = f'DB 연결 실패 ({type(exc.reason).__name__}): 네트워크와 SUPABASE_URL을 확인하세요.'
        raise SystemExit(message) from None
    print(f'DB 연결 및 학습 컬럼 조회 성공: schema={schema}, 조건에 맞는 행={total}, 샘플 조회={len(rows)}건')
    print('데이터 변경 및 학습은 수행하지 않았습니다.')


if __name__ == '__main__':
    if sys.argv[1:] == ['login']:
        login()
    elif sys.argv[1:] == ['db']:
        check_db()
    else:
        raise SystemExit('setup_colab.sh login|db 를 사용하세요.')
