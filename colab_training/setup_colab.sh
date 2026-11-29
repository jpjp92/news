#!/usr/bin/env bash
# 사용법: bash colab_training/setup_colab.sh login|db
set -euo pipefail
COLAB_PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$COLAB_PROJECT_ROOT"
case "${1:-}" in
    login)
        # CLI 자체 가상환경의 OAuth 라이브러리를 사용한다.
        COLAB_PYTHON="$(uv tool dir)/google-colab-cli/bin/python"
        exec "$COLAB_PYTHON" colab_training/setup_colab.py login
        ;;
    db)
        for env_file in .env .env.local; do
            if [[ -f "$env_file" ]]; then
                set -a
                source "$env_file"
                set +a
            fi
        done
        exec python3 colab_training/setup_colab.py db
        ;;
    *)
        echo '사용법: bash colab_training/setup_colab.sh login|db' >&2
        exit 1
        ;;
esac
