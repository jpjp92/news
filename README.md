# news_dash

Next.js 기반 AI 뉴스 트렌드 대시보드입니다. 네이버 뉴스 섹션별 헤드라인을 수집하고 Gemini로 트렌드, 키워드, 감성, 기사 요약을 분석한 뒤 Supabase에 세션 이력으로 저장합니다.

## 주요 기능

- 네이버 뉴스 6개 섹션 수집: 정치, 경제, 사회, 생활/문화, 세계, IT/과학
- Gemini 기반 분석: 전체 트렌드, 주요 키워드, 카테고리별 이슈, 기사별 요약/감성
- 최신 세션 자동 로드: 저장된 최신 정상 세션을 먼저 보여주고, 없으면 1회 자동 분석
- 히스토리 분석: 오늘, 7일, 30일, 전체 기준 세션/키워드/감성/기사 조회
- 기간 비교 분석: 오늘/7일/30일 데이터를 직전 동일 기간과 비교해 기사 수, 감성 비율, 신규·급상승·소멸 키워드 표시
- 날씨 탭: 한국 도시는 KMA 우선, 해외 도시는 OpenWeather 기반 현재 날씨와 5일 예보 표시. 기본 도시는 `서울`이며 일별 강수확률과 관측 강수량을 구분해 표시
- Supabase 저장: 세션, 카테고리 통계, 키워드 통계, 기사 요약 분리 저장
- 반응형 UI: 대시보드, 핵심 분석, 최신뉴스, 날씨, 설정 화면 제공 및 탭 전환 시 스크롤 위치 초기화
- Sidebar 검색: 키워드 입력 또는 최근 검색어 선택 시 최신뉴스 탭으로 이동해 관련 기사 필터링
- 하이브리드 UI: 웜 그레이 기반의 Swiss 정보 구조와 절제된 glass/gradient 포인트를 light/dark mode에 적용
- 로컬 감성 분류 모델 학습: 누적된 기사 데이터로 한국어 감성 분류 모델(KLUE-RoBERTa 등)을 Colab에서 파인튜닝 (`colab_training/`)

## 기술 스택

- Framework: Next.js 15 App Router
- UI: React 19, Tailwind CSS v4, motion
- Chart: Recharts
- AI: `@google/generative-ai`
- Crawling: cheerio
- Database: Supabase
- Language: TypeScript

## 프로젝트 구조

```text
dev.mjs                          # 개발 서버 실행 래퍼, 기본 포트 충돌 시 다음 포트 자동 선택
app/
  page.tsx                         # 클라이언트 대시보드 진입점
  layout.tsx                       # 루트 레이아웃
  globals.css                      # 전역 스타일 및 Tailwind
  api/
    news-analysis/route.ts         # 뉴스 수집 + AI 분석 실행
    weather/route.ts               # KMA/OpenWeather 하이브리드 날씨 조회 + 도시명 정규화
    history/
      articles/route.ts            # 기간별 기사 목록
      compare/route.ts             # 직전 동일 기간 대비 변화 요약
      category-totals/route.ts     # 카테고리별 누적 집계
      keywords/route.ts            # 반복 키워드 집계
      latest-session/route.ts      # 최신 정상 세션
      sentiment/route.ts           # 일별 감성 추이
      sessions/route.ts            # 기간별 세션 목록
      stats/route.ts               # 주간/월간 요약 통계
src/
  components/                      # Dashboard, Analytics, Articles, Weather, Settings 등
  context/                         # News, Settings, Theme 전역 상태
  lib/server/
    newsService.ts                 # 수집, 분석, DB 저장/조회 비즈니스 로직
    logger.ts                      # 서버 로그 유틸
scripts/                           # 로컬 전용 스크립트 폴더 (git 제외)
colab_training/                    # 감성 분류 모델 학습 파이프라인 (Colab T4)
  train_sentiment.py               # KLUE-RoBERTa 파인튜닝 본 스크립트
  test_electra.py                  # 백본 비교 실험 (ELECTRA/FinBert/kf-deberta 등)
  run_training.sh                  # 월간 학습 실행 래퍼
  save_checkpoint.sh               # 단일 백본 학습 + 체크포인트 로컬 회수
models/sentiment/                  # 학습 산출물 (가중치는 git 제외, 로컬 전용)
  experiments/<날짜>/<모델>/        # 실험별 eval_report.json
  checkpoints/<날짜>/<모드>/         # 보관 체크포인트 (가중치 로컬, eval_report만 커밋)
docs/
  TODO.md                          # 남은 작업과 개선 후보
  HISTORY.md                       # 개발 이력
  TRAINING.md                      # 감성 분류 모델 학습 현황과 실험 비교
```

## 실행 방법

Node.js 22를 사용합니다. nvm 사용 시 `.nvmrc` 기준으로 `nvm use`를 실행하세요.

```bash
npm ci
npm run dev
```

개발 서버는 기본적으로 `http://localhost:3000`에서 실행됩니다. 3000번 포트가 사용 중이면 `3001`, `3002` 순서로 빈 포트를 자동 선택합니다. 특정 포트를 고정하려면 `PORT=3001 npm run dev`처럼 환경변수로 지정합니다.

## 빌드와 검증

```bash
npm run lint
npm run build
npm run start
```

- `npm run lint`: TypeScript 타입 검사(`tsc --noEmit`)
- `npm run build`: Next.js 프로덕션 빌드
- `npm run start`: 빌드 결과 실행

## UI 디자인 방향

현재 UI는 `Warm Swiss Dashboard` 방향을 기준으로 정리합니다.

- Light mode: 순백 배경 대신 웜 그레이/페이퍼 톤을 사용해 장시간 모니터링 피로도를 낮춤
- Dark mode: 기존 navy/indigo 중심 톤을 줄이고 깊은 차콜 배경과 muted amber/teal accent 사용
- Theme init: 저장된 light/dark mode를 첫 페인트 전에 적용해 새로고침 시 테마 깜빡임을 방지
- Glass/gradient: 전체 화면 장식보다 Header, KPI, 핵심 요약 영역에만 제한적으로 적용
- 정보 구조: 카드 라운드와 그림자를 낮추고, 보더·여백·타이포 위계로 기사/통계/분석 데이터를 우선 노출
- 탐색 구조: Header는 전역 액션 중심으로 가볍게 유지하고, 검색/최근 검색어는 Sidebar에 배치
- 검색 UX: Sidebar 검색 제출과 최근 검색어 선택은 최신뉴스 탭으로 이동하며, 검색어 상태와 해제 액션을 최신뉴스 필터 영역에 표시
- 모바일 Sidebar: 닫기 버튼은 왼쪽 상단에 배치하고 `X` 대신 3줄 메뉴 아이콘을 사용해 모바일 기본 패턴과 일관성 유지
- 로컬 디자인 샘플: `public/hybrid-dashboard-sample.html`은 실험용 파일이며 `.gitignore`로 제외

## 환경 변수

```bash
GEMINI_API_KEY=...
SUPABASE_URL=...
SUPABASE_KEY=...
GEMINI_MODELS=gemini-3.5-flash-lite
OPENWEATHER_API_KEY=...
KMA_API_KEY=...
```

- `GEMINI_API_KEY`: Gemini API 호출에 필요합니다.
- `SUPABASE_URL`: Supabase 프로젝트 URL입니다.
- `SUPABASE_KEY`: 서버에서 DB 저장/조회에 사용하는 키입니다. 운영 환경에서는 service role 키 사용을 전제로 합니다.
- `GEMINI_MODELS`: 선택값입니다. 기본값인 `gemini-3.5-flash-lite` 단일 모델 사용을 권장합니다. 환경변수가 코드 기본값보다 우선하므로, 배포 환경에 이전 모델이 남아 있으면 삭제하거나 `gemini-3.5-flash-lite`로 변경하세요. 쉼표로 여러 모델을 지정하면 순환 사용합니다.
- `OPENWEATHER_API_KEY`: 선택값입니다. Sidebar의 날씨 탭에서 해외 도시 조회와 KMA 실패 fallback에 사용합니다.
- `KMA_API_KEY`: 선택값입니다. 한국 도시 날씨를 기상청 API로 우선 조회할 때 사용합니다.

### 모델 선택 기준

헤드라인 감성 분류와 짧은 요약에는 비용이 낮은 `gemini-3.5-flash-lite`를 사용합니다. 아래는 2026-12-26 기준 유료 표준 단가와 기사 18건 분석 1회의 추정 비용입니다.

| 모델 | 입력 (100만 토큰) | 출력 (100만 토큰) | 분석 1회 |
|------|------------------|------------------|----------|
| `gemini-3.5-flash-lite` (사용 중) | $0.30 | $2.50 | 약 $0.006 |
| `gemini-helium` | $1.50 | $7.50 | 약 $0.020 이상 |

추정 비용은 최근 세션 5건의 토큰 수로 계산했으며 사고(thinking) 토큰은 제외했습니다. `gemini-helium`은 사고 수준 기본값이 `high`라 실제 비용이 더 높을 수 있습니다. 최신 단가는 [공식 가격표](https://ai.google.dev/gemini-api/docs/pricing)를 확인하세요.

## API

### 뉴스 분석

- `GET /api/news-analysis`: 기본 설정으로 뉴스 수집과 AI 분석을 실행합니다.
- `POST /api/news-analysis`: 설정값을 body로 전달해 분석을 실행합니다.

```json
{
  "enabledCategories": ["정치", "경제", "IT/과학"],
  "articleLimit": 18,
  "temperature": 0
}
```

`articleLimit`은 6~30 범위에서 6의 배수로 보정되며, `temperature`는 0~1 범위로 보정됩니다.

Gemini 3.5 Flash-Lite에서는 `temperature`를 API에 전달하지 않습니다. 해당 모델은 이 설정을 지원하지 않으며, 설정값은 지원하는 다른 모델을 지정했을 때만 적용됩니다. 자세한 내용은 [공식 마이그레이션 안내](https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.6#migrate-to-gemini-3-5-flash-lite)를 참고하세요.

Gemini API 429/503 에러 시 `GEMINI_MODELS`에 여러 모델이 있으면 다음 모델로 재시도합니다. 기본 설정인 단일 모델에서는 재시도하지 않습니다. 사용할 수 있는 모델이 모두 실패하면 429도 포함해 HTTP 503을 반환하며, 에러 원문은 서버 로그에만 기록됩니다.

### 히스토리

- `GET /api/history/latest-session`
- `GET /api/history/sessions?period=today|7d|30d`
- `GET /api/history/articles?period=today|7d|30d`
- `GET /api/history/keywords?period=7d|30d`
- `GET /api/history/sentiment?period=7d|30d`
- `GET /api/history/category-totals?period=all|today|7d|30d`
- `GET /api/history/compare?period=today|7d|30d`
- `GET /api/history/stats`

### 날씨

- `GET /api/weather?city=서울`
- `GET /api/weather?city=마드리드`
- `GET /api/weather?city=Madrid`

요청 도시명은 서버에서 먼저 정규화합니다. 한국 주요 도시는 KMA 격자 좌표로 우선 조회하고, 해외 도시 또는 KMA 실패 fallback은 `Madrid,ES` 같은 OpenWeather 검색어로 매핑한 뒤 OpenWeather Geocoding API로 위경도를 얻어 현재 날씨와 5일 예보를 조회합니다.

도시를 찾지 못하면 `CITY_NOT_FOUND` 코드를 반환하며, 사용자 UI에는 OpenWeather 내부 오류나 환경 변수명을 노출하지 않습니다.

날씨 UI는 오늘 예보와 일별 예보 카드에 강수확률을 표시하고, `상세 관측`에 현재 관측 강수량(적설 포함)을 표시합니다. 예상 강수량은 관측 강수량에 섞지 않습니다.

#### KMA 하이브리드 검증 결과

한국 도시는 기상청 API, 해외 도시는 OpenWeather를 사용하는 하이브리드 구조를 로컬 스크립트로 검증했습니다.

- 한국 도시 후보 경로: `초단기실황(getUltraSrtNcst) + 단기예보(getVilageFcst) + 육상예보(getLandFcst)`
- 해외 도시 경로: 기존 OpenWeather Geocoding + Current Weather + 5 day Forecast 유지
- KMA 실패 시 같은 도시의 OpenWeather 쿼리로 fallback
- KMA 강수값은 `RN1`(최근 1시간), `PCP`(예보 강수량), `SNO`(예보 적설)를 사용하며 `강수없음`, `1.0mm 미만`, `30.0~50.0mm` 같은 문자열 표현을 숫자로 정규화
- 5일 예보만 표시할 경우 중기예보는 필수 호출이 아니며, 단기예보만으로 5~6일치가 확보됨
- 서울 기준 조합별 실측 병목은 `getVilageFcst`이며 약 1.2초 수준
- 추천 초기 구현 조합: `nowcast + village + landMessage` (약 1.2초, 호출 3개)
- 중기예보는 단기예보가 5일을 못 채울 때 backfill 용도로만 호출하는 방향

로컬 검증 스크립트는 `scripts/` 아래에 있으며 해당 폴더는 `.gitignore`로 제외합니다.

## 데이터 저장 개요

Supabase에는 다음 테이블 구성을 전제로 저장합니다.

- `news_sessions`: 분석 세션, 모델명, 수집 시각, 원본 AI 응답, 에러 여부
- `category_stats`: 세션별 카테고리 기사 수와 평균 감성
- `keyword_stats`: 세션별 키워드, 점수, 감성
- `article_summaries`: 세션별 기사 제목, 요약, URL, 감성

현재 `trendDrivers`, `dominantIssue`, `reason` 같은 확장 필드는 별도 컬럼이 아니라 `news_sessions.raw_data.data`에서 복원합니다.

스키마 마이그레이션은 로컬 전용 `scripts/` 폴더에서 수행합니다. 이 폴더는 `.gitignore`로 제외합니다.

```bash
npm run db:migrate:dry-run   # 적용 없이 변경 내역만 출력
npm run db:migrate:apply     # 실제 적용
```

## 감성 분류 모델 학습 (선택)

최초 로컬 설정:

1. `uv tool install google-colab-cli`로 공식 CLI를 설치합니다.
2. `.env`에 `SUPABASE_URL`, `SUPABASE_KEY`, `SUPABASE_SCHEMA=newsdash`를 설정합니다. `.env.local`이 있으면 해당 값이 우선합니다.
3. `bash colab_training/setup_colab.sh db`로 학습 테이블과 컬럼의 읽기 권한을 확인합니다. 데이터를 변경하지 않습니다.
4. `bash colab_training/setup_colab.sh login`을 실행하고 표시되는 Google 로그인 URL을 브라우저에서 연 뒤, 인증 코드를 실행한 터미널에 입력합니다.
5. `bash colab_training/colab.sh sessions`로 인증을 확인합니다. 이 명령은 학습 VM을 생성하지 않습니다.

OS 키링이 없는 환경에서도 인증을 재사용하도록 ADC 파일을 `.cache/colab/credentials.json`에 소유자 전용 권한으로 저장합니다. 이 경로와 `.env`는 Git에서 제외됩니다. 학습 래퍼는 해당 파일이 있으면 ADC 인증을 자동 사용하고, 없으면 기존 CLI 인증을 사용합니다. 프로젝트에서 CLI를 직접 실행할 때는 `bash colab_training/colab.sh <명령>`을 사용합니다.

Gemini API 의존을 줄이고 배치 감성 분석의 속도·비용을 개선하기 위해, Supabase에 누적된 `article_summaries` 데이터로 로컬 한국어 감성 분류 모델을 파인튜닝합니다. 학습은 Colab T4에서 실행되며, 가중치는 git에서 제외되어 로컬에만 보관됩니다(실험 결과 `eval_report.json`만 커밋).

- 현재 채택 모델: `klue/roberta-large` (positive/neutral/negative 3분류, 입력 `title + summary`)
- 학습 실행: `bash colab_training/run_training.sh klue v2` (기본), `bash colab_training/save_checkpoint.sh roberta` (단일 백본 체크포인트 보관)
- T4 할당 실패 시 오류를 반환합니다. 가중치 회수에 실패하면 원본 보존을 위해 세션을 유지하므로, 복구 후 `bash colab_training/colab.sh stop -s <세션명>`으로 종료하세요.
- DB는 페이지 단위로 전체 조회합니다. KLUE/백본 비교의 Transformers는 `4.57.6`으로 고정하며, Gemma 4 실험은 별도 최신 버전을 사용합니다.
- 설정 검증: `python3 -m unittest discover -s colab_training/tests -v` (GPU·DB 불필요)
- 백본 비교 실험: `colab_training/test_electra.py` (ELECTRA / FinBert / koelectra / kf-deberta / roberta-large)
- 상세 현황·실험 비교·경로 규칙은 [docs/TRAINING.md](docs/TRAINING.md) 참고

## 배포

Vercel의 Next.js 프레임워크로 배포합니다. `vercel.json`은 다음처럼 프레임워크 지정만 유지합니다.

```json
{
  "framework": "nextjs"
}
```

Docker는 Node.js 22와 lock 파일 기준 `npm ci`, `npm run build`, `npm start`를 사용합니다. 로컬 인증·환경변수 파일과 모델 가중치는 빌드 컨텍스트에서 제외합니다.

## 문서

- [TODO.md](docs/TODO.md): 앞으로 구현할 작업과 개선 후보
- [HISTORY.md](docs/HISTORY.md): 주요 개발 이력과 검증 기록
- [TRAINING.md](docs/TRAINING.md): 감성 분류 모델 학습 현황과 실험 비교
