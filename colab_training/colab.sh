#!/usr/bin/env bash
# 프로젝트 전용 ADC 인증으로 공식 Colab CLI 실행
set -euo pipefail
COLAB_PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export GOOGLE_APPLICATION_CREDENTIALS="${COLAB_PROJECT_ROOT}/.cache/colab/credentials.json"
if [[ ! -f "$GOOGLE_APPLICATION_CREDENTIALS" ]]; then
    echo '먼저 bash colab_training/setup_colab.sh login 을 실행하세요.' >&2
    exit 1
fi
exec colab --auth adc "$@"
