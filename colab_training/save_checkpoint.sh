#!/bin/bash
# 단일 백본 학습 후 체크포인트(가중치)를 로컬에 보관하는 스크립트 (T4)
#
# run_test_electra.sh(비교용, 저장 안 함)와 달리, 이 스크립트는 SAVE_MODEL=1로
# 모델을 저장하고 가중치를 파일별로(대용량은 분할) 로컬에 회수한다.
# 가중치는 .gitignore로 git 제외 → 로컬에만 보관된다.
#
# 사용법:
#   bash save_checkpoint.sh                # kf-deberta (기본)
#   bash save_checkpoint.sh roberta        # klue/roberta-large
#
# 저장 경로: models/sentiment/checkpoints/<YYYY-MM-DD>/<target>/

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
source "$SCRIPT_DIR/common.sh"
TEST_SCRIPT="$SCRIPT_DIR/test_electra.py"
TARGET="${1:-kf-deberta}"
case "$TARGET" in electra|finbert|koelectra|kf-deberta|roberta) ;; *) echo "지원하지 않는 백본" >&2; exit 1 ;; esac
DATE="$(date +%Y-%m-%d)"
SESSION_NAME="ckpt-$(date +%Y%m%d%H%M)-$TARGET"
# 보관 체크포인트(가중치 포함) → checkpoints/<날짜>/<모델>/
CKPT_DIR="$PROJECT_ROOT/models/sentiment/checkpoints/$DATE/$TARGET"
REMOTE_DIR="/content/electra_${TARGET}"
LOG_FILE="$PROJECT_ROOT/logs/save_checkpoint_${TARGET}_${DATE}.log"

mkdir -p "$CKPT_DIR" "$(dirname "$LOG_FILE")"
log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG_FILE"; }

load_training_env

log "=============================="
log "체크포인트 학습+저장: $TARGET"
log "저장 경로: $CKPT_DIR"
log "=============================="

# env + SAVE_MODEL=1 을 스크립트 앞에 인라인 주입 (600 권한)
TMP_SCRIPT="/tmp/ckpt_run_$$.py"
export ELECTRA_MODEL="$TARGET"
export SAVE_MODEL=1
build_remote_script "$TEST_SCRIPT" "$TMP_SCRIPT"

# 실패 시 세션을 유지하여 원본 가중치를 복구할 수 있도록 한다.
cleanup() { rm -f "$TMP_SCRIPT"; }
trap cleanup EXIT
log "Colab T4 학습 시작: $SESSION_NAME"
if ! colab run --gpu T4 --keep --timeout 1800 -s "$SESSION_NAME" "$TMP_SCRIPT"; then
    log "학습 실패. 상태 확인 후 세션을 종료하세요: $SESSION_NAME"
    exit 1
fi
if ! python3 "$SCRIPT_DIR/download_checkpoint.py" "$SESSION_NAME" "$REMOTE_DIR" "$CKPT_DIR"; then
    log "회수 실패. 원본 가중치 보존을 위해 세션 유지: $SESSION_NAME"
    exit 1
fi
colab stop -s "$SESSION_NAME"
log "체크포인트 저장 완료: $CKPT_DIR"
