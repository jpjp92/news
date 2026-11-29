"""원격 실행 스크립트에 필요한 환경값만 안전한 리터럴로 전달한다."""
import os
import sys
from pathlib import Path


def build(source, destination):
    names = ('SUPABASE_URL', 'SUPABASE_KEY', 'SUPABASE_SCHEMA', 'TRAIN_MODE',
             'EXPERIMENT', 'ELECTRA_MODEL', 'SAVE_MODEL', 'HF_TOKEN')
    values = {name: os.environ[name] for name in names if name in os.environ}
    prefix = 'import os\nos.environ.update(' + repr(values) + ')\n'
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w') as handle:
        os.fchmod(handle.fileno(), 0o600)
        handle.write(prefix + Path(source).read_text())


if __name__ == '__main__':
    build(*sys.argv[1:])
