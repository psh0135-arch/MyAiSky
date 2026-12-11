# myAISky ☀️

기상청 초단기실황 API 기반의 실시간 하늘 날씨 대시보드.
10분마다 자동으로 기상 데이터를 수집하고 SQLite에 적재합니다.

---

## 주요 기능

- **실시간 날씨 조회** — 기상청 초단기실황조회 API (서울 nx=55, ny=127)
- **10분 주기 자동 수집** — APScheduler BackgroundScheduler로 24/7 무인 운영
- **SQLite 로그 적재** — `backend/weather_logs.db`에 이력 자동 저장
- **캐시 폴백** — API 장애 시 최대 2시간 이전 데이터 반환
- **자율 운영** — `/heal` 커맨드로 self-healing + 배포 자동화

---

## 프로젝트 구조

```
MyAiSky/
├── backend/
│   ├── main.py          # FastAPI 앱, BackgroundScheduler, 라우터
│   ├── weather.py       # KMA API 연동, 에러 분류, 캐시 폴백
│   └── database.py      # SQLite init/insert/select
├── frontend/
│   ├── templates/
│   │   └── dashboard.html   # 메인 대시보드 UI
│   └── static/
│       └── images/
│           └── sky.jpg       # 배경 이미지
├── .claude/
│   ├── agents/
│   │   ├── weather-healer.md   # API 오류 자가 진단 에이전트
│   │   ├── ops-monitor.md      # 운영 상태 모니터링 에이전트
│   │   └── deploy-guardian.md  # 안전 배포 에이전트
│   └── commands/
│       └── heal.md             # /heal 마스터 오케스트레이터
├── .env                # KMA_API_KEY (커밋 금지)
├── .env.example        # 환경변수 템플릿
├── requirements.txt
├── run.bat             # Windows 서버 실행 스크립트
└── test_heal.py        # self-healing 검증 테스트
```

---

## 빠른 시작

### 1. 의존성 설치

```bash
pip install -r requirements.txt
```

### 2. 환경변수 설정

`.env.example`을 복사하여 `.env`를 만들고 KMA 서비스키를 입력합니다.

```bash
cp .env.example .env
# .env 편집 → KMA_API_KEY=<URL인코딩된 서비스키>
```

> KMA 서비스키는 [공공데이터포털](https://www.data.go.kr)에서 "기상청_단기예보" API를 신청해 발급받습니다.

### 3. 서버 실행

**Windows:**
```bat
run.bat
```

**또는 직접:**
```bash
uvicorn backend.main:app --reload --port 8000
```

브라우저에서 `http://localhost:8000` 접속.

---

## API 엔드포인트

| 메서드 | 경로 | 설명 |
|---|---|---|
| `GET` | `/` | 대시보드 HTML |
| `GET` | `/api/weather` | 현재 기상 데이터 조회 + DB 자동 저장 |
| `POST` | `/api/weather/save` | 명시적 DB 저장 |
| `GET` | `/api/weather/logs` | 최근 기상 로그 조회 (기본 50건) |
| `GET` | `/api/scheduler/status` | BackgroundScheduler 상태 확인 |

---

## 기상 데이터 응답 예시

```json
{
  "temperature": 5.8,
  "humidity": 67.0,
  "wind_speed": 2.4,
  "condition": "맑음 ☀️",
  "location": "서울특별시 (nx=55, ny=127)",
  "source": "Korea Meteorological Administration (KMA)",
  "base_date": "20261211",
  "base_time": "1300",
  "from_cache": false
}
```

---

## 자율 운영 — /heal 커맨드

Claude Code CLI에서 `/heal` 을 실행하면 3단계 자율 운영 사이클이 실행됩니다.

```
weather-healer → ops-monitor → deploy-guardian
```

| 단계 | 에이전트 | 역할 |
|---|---|---|
| PHASE 1 | `weather-healer` | API 오류 진단 및 코드 자가 수정 |
| PHASE 2 | `ops-monitor` | 서버/스케줄러/DB 종합 점검 (🟢/🟡/🔴) |
| PHASE 3 | `deploy-guardian` | 4-게이트 검증 → git commit → git push |

---

## 에러 분류

| 코드 | 원인 |
|---|---|
| `HTTP_403` | 서비스키 인증 실패 |
| `NODATA` | 해당 기준시각 데이터 없음 (2시간 전으로 자동 재시도) |
| `TIMEOUT` | API 응답 초과 (7초) |
| `PARSE_ERROR` | JSON 파싱 실패 |
| `NETWORK_ERROR` | 네트워크 연결 불가 |

API 실패 시 최대 2시간 이전 캐시 데이터를 `from_cache: true`로 반환합니다.

---

## 환경변수

| 변수 | 설명 |
|---|---|
| `KMA_API_KEY` | 기상청 Open API 서비스키 (URL 인코딩 형태) |

---

## 기술 스택

- **Backend:** FastAPI, APScheduler, SQLite (sqlite3), python-dotenv
- **Frontend:** Vanilla JS, CSS (sky.jpg 배경)
- **API:** 기상청 초단기실황조회 (`getUltraSrtNcst`)
- **자율 운영:** Claude Code Agents (weather-healer / ops-monitor / deploy-guardian)
