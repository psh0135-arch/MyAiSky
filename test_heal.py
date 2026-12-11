"""weather-healer self-healing verification suite"""
import sys
sys.path.insert(0, ".")

from backend.weather import fetch_weather, _cached_response, _base_dt
import backend.weather as _w
from datetime import datetime, timedelta

PASS = "PASS"
FAIL = "FAIL"
results = []

# ── TEST 1: 정상 호출 ───────────────────────────────────────
print("=== TEST 1: 정상 KMA API 호출 ===")
r = fetch_weather()
t1_ok = r.get("temperature") is not None and "error_type" not in r
print(f"  temperature : {r.get('temperature')}")
print(f"  condition   : {r.get('condition')}")
print(f"  from_cache  : {r.get('from_cache')}")
print(f"  error       : {r.get('error', 'none')}")
print(f"  >> {PASS if t1_ok else FAIL}")
results.append(t1_ok)

# ── TEST 2: 캐시 폴백 ──────────────────────────────────────
print("\n=== TEST 2: 캐시 폴백 (HTTP_403 시뮬레이션) ===")
_w._CACHE.clear()
_w._CACHE.update({
    "temperature": 9.9, "humidity": 70.0, "wind_speed": 2.1,
    "condition": "test-clear", "color": "#000",
    "location": "Seoul", "updated_at": "2026-12-11T13:00",
    "source": "KMA", "from_cache": False,
})
_w._CACHE["_cached_at"] = datetime.utcnow() + timedelta(hours=9)

fb = _cached_response("HTTP_403", "403 test")
t2_ok = fb.get("from_cache") is True and fb.get("temperature") == 9.9
print(f"  from_cache  : {fb.get('from_cache')}")
print(f"  temperature : {fb.get('temperature')}  (expect 9.9)")
print(f"  error_type  : {fb.get('error_type')}")
print(f"  cache_age_min: {fb.get('cache_age_min')}")
print(f"  >> {PASS if t2_ok else FAIL}")
results.append(t2_ok)

# ── TEST 3: NODATA 재시도 base_time ─────────────────────────
print("\n=== TEST 3: NODATA 재시도 — base_time 2시간 전 생성 ===")
bd1, bt1 = _base_dt(hours_back=1)
bd2, bt2 = _base_dt(hours_back=2)
t3_ok = bt1 != bt2
print(f"  1시간 전 base_time: {bd1} {bt1}")
print(f"  2시간 전 base_time: {bd2} {bt2}")
print(f"  >> {PASS if t3_ok else FAIL}")
results.append(t3_ok)

# ── TEST 4: 에러 타입 분류 필드 존재 ───────────────────────
print("\n=== TEST 4: 에러 타입 분류 필드 ===")
_w._CACHE.clear()
no_cache = _cached_response("TIMEOUT", "timeout test")
t4_ok = (
    no_cache.get("error_type") == "TIMEOUT" and
    no_cache.get("from_cache") is False and
    no_cache.get("temperature") is None
)
print(f"  error_type  : {no_cache.get('error_type')}")
print(f"  from_cache  : {no_cache.get('from_cache')}")
print(f"  temperature : {no_cache.get('temperature')}  (expect None)")
print(f"  >> {PASS if t4_ok else FAIL}")
results.append(t4_ok)

# ── 종합 ────────────────────────────────────────────────────
passed = sum(results)
total  = len(results)
print(f"\n{'='*40}")
print(f"  종합 결과: {passed}/{total} PASS")
print(f"  {'ALL PASS' if passed == total else 'FAIL 있음'}")
print(f"{'='*40}")
sys.exit(0 if passed == total else 1)
