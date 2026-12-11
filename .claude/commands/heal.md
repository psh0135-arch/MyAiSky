myAISky 프로젝트의 자율 운영 사이클을 실행한다.
아래 3단계를 순서대로 수행하되, 각 단계가 완료된 뒤 다음 단계로 넘어간다.
중간에 치명적 오류(RED 판정)가 발생하면 해당 단계에서 멈추고 사용자에게 명확히 보고한다.

---

## /heal 마스터 오케스트레이터

**실행 순서: weather-healer → ops-monitor → deploy-guardian**

---

### PHASE 1 — 에러 진단 및 자가 치유 (`weather-healer`)

Use the weather-healer sub-agent to:

1. `http://localhost:8000/api/weather` 호출 → 응답 상태 확인
2. 오류 감지 시 `backend/weather.py`, `backend/main.py` 자율 수정
3. 수정 후 재검증 → 성공/실패 보고

**통과 조건:** `/api/weather`가 `temperature` 숫자값을 정상 반환할 것
**실패 시:** 이 단계에서 멈추고 `❌ PHASE 1 실패 — 수동 개입 필요` 보고 후 종료

---

### PHASE 2 — 운영 상태 점검 (`ops-monitor`)

Use the ops-monitor sub-agent to:

1. 서버 생존 여부 (`GET /`) 확인
2. `weather_logs.db` 최근 적재 시각 및 총 건수 확인
3. 🟢 / 🟡 / 🔴 판정 출력

**통과 조건:** 종합 판정이 🟢 GREEN 또는 🟡 YELLOW일 것
**🔴 RED 시:** `❌ PHASE 2 장애 감지 — deploy-guardian 스킵, weather-healer 재실행 권고` 후 종료

---

### PHASE 3 — 검증 및 배포 (`deploy-guardian`)

Use the deploy-guardian sub-agent to:

1. `git status`로 변경 사항 확인
2. 임포트 / API / DB 쓰기 / 정적 파일 게이트 검증
3. 전체 ✅ 통과 시 `git commit` → `git push origin master`
4. 변경 없으면 스킵

**통과 조건:** 게이트 전체 통과 후 GitHub 푸시 성공 (또는 변경 없어 스킵)
**실패 시:** `❌ PHASE 3 배포 실패 — [원인]` 보고

---

## 최종 종합 보고서

세 단계가 모두 끝나면 아래 형식으로 결과를 출력한다:

```
╔════════════════════════════════════════════╗
║          /heal 자율 운영 사이클 완료        ║
╠════════════════════════════════════════════╣
║ 실행 시각  : YYYY-MM-DD HH:MM KST          ║
║ PHASE 1   : ✅ weather-healer 치유 완료     ║
║             또는 ❌ [오류 요약]             ║
║ PHASE 2   : 🟢 ops-monitor 정상            ║
║             또는 🟡/🔴 [상태 요약]         ║
║ PHASE 3   : ✅ 커밋 abc1234 / 푸시 완료    ║
║             또는 ℹ️ 변경 없음 스킵          ║
║             또는 ❌ [배포 실패 원인]         ║
╠════════════════════════════════════════════╣
║ 전체 판정  : ✅ 정상 운영 중               ║
║ 다음 실행  : 10분 후 ops-monitor 자동 점검  ║
╚════════════════════════════════════════════╝
```
