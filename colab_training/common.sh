#!/usr/bin/env bash
# source로 로드하는 공통 로컬 설정. 호출자는 SCRIPT_DIR/PROJECT_ROOT를 정의한다.
colab() {
    if [[ -f "$PROJECT_ROOT/.cache/colab/credentials.json" ]]; then
        bash "$SCRIPT_DIR/colab.sh" "$@"
    else
        command colab "$@"
    fi
}

load_training_env() {
    local env_file
    for env_file in "$PROJECT_ROOT/.env" "$PROJECT_ROOT/.env.local"; do
        if [[ -f "$env_file" ]]; then
            set -a
            source "$env_file"
            set +a
        fi
    done
    if [[ -z "${SUPABASE_URL:-}" || -z "${SUPABASE_KEY:-}" ]]; then
        echo 'SUPABASE_URL 또는 SUPABASE_KEY 미설정' >&2
        return 1
    fi
}

# 키 안의 따옴표/줄바꿈을 Python 코드로 해석하지 않도록 repr로 직렬화한다.
# 원격 실행 파일은 항상 소유자 전용으로 생성한다.
build_remote_script() {
    python3 "$SCRIPT_DIR/build_remote_script.py" "$@"
}
