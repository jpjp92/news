#!/usr/bin/env bash
# KLUE: bash colab_training/run_training.sh klue v2
# 모드: klue | gemma | both, 실험: v2 | v4b | v4ab
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
source "$SCRIPT_DIR/common.sh"
MODE="${1:-klue}"
EXPERIMENT="${2:-v2}"
case "$MODE" in klue|gemma|both) ;; *) echo '지원하지 않는 학습 모드' >&2; exit 1 ;; esac
case "$EXPERIMENT" in v2|v4b|v4ab) ;; *) echo '지원하지 않는 실험' >&2; exit 1 ;; esac
load_training_env
export TRAIN_MODE="$MODE" EXPERIMENT
DATE="$(TZ=Asia/Seoul date +%Y-%m-%d)"
SESSION_NAME="news-training-$(date +%s)-${MODE}-${EXPERIMENT}"
MODEL_OUT="$PROJECT_ROOT/models/sentiment/checkpoints/$DATE/${MODE}_${EXPERIMENT}"
mkdir -p "$MODEL_OUT" "$PROJECT_ROOT/logs"
LOG_FILE="$PROJECT_ROOT/logs/training_${DATE}_${MODE}_${EXPERIMENT}.log"
log() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG_FILE"; }
if [[ -f "$MODEL_OUT/eval_report.json" ]]; then
    log '같은 날짜/모드/실험의 결과가 이미 있습니다.'
    exit 0
fi
TMP_SCRIPT="$(mktemp /tmp/news-training-XXXXXXXX.py)"
KEEP_SESSION=0
cleanup() {
    rm -f "$TMP_SCRIPT"
    if [[ "$KEEP_SESSION" == 0 ]]; then
        colab stop -s "$SESSION_NAME" 2>/dev/null || true
    else
        log "회수 실패로 세션 유지: $SESSION_NAME (복구 후 colab stop 필요)"
    fi
}
trap cleanup EXIT
build_remote_script "$SCRIPT_DIR/train_sentiment.py" "$TMP_SCRIPT"
log "T4 학습 시작: $MODE / $EXPERIMENT / $SESSION_NAME"
# 실패 시 CPU로 바꿔 장시간 학습하지 않고 오류를 반환한다.
colab run --gpu T4 --keep --timeout 1800 -s "$SESSION_NAME" "$TMP_SCRIPT" 2>&1 | tee -a "$LOG_FILE"
# 회수 실패 시 VM의 원본 가중치를 보존한다.
KEEP_SESSION=1
if [[ "$MODE" == klue || "$MODE" == both ]]; then
    python3 "$SCRIPT_DIR/download_checkpoint.py" "$SESSION_NAME" /content/news_sentiment_klue "$MODEL_OUT"
fi
# 보고서는 최종 단계에 저장해, 중간 실패가 다음 실행을 스킵하지 않게 한다.
colab download -s "$SESSION_NAME" /content/news_sentiment/eval_report.json "$MODEL_OUT/eval_report.json"
KEEP_SESSION=0
python3 - "$MODEL_OUT/eval_report.json" <<'PY'
import json, sys
with open(sys.argv[1]) as handle:
    report = json.load(handle)
print(f"학습 완료: {report['total_samples']}건")
for result in report['results']:
    print(f"{result['model']}: Accuracy={result['accuracy']:.4f}, F1 macro={result['f1_macro']:.4f}")
PY
log "저장 완료: $MODEL_OUT"
