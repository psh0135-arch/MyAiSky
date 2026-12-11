"""
기상청 초단기실황조회(getUltraSrtNcst) API 연동 모듈  [self-healed]
- 서울 격자 좌표: nx=55, ny=127
- serviceKey 이중 인코딩 방지: URL 문자열에 직접 삽입
- 캐시 폴백: API 실패 시 마지막 성공 응답(최대 2시간) 반환
- 에러 분류: HTTP_403 / NODATA / TIMEOUT / PARSE_ERROR / NETWORK_ERROR
- NODATA 시 base_time 2시간 전으로 자동 재시도
"""
import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

_API_KEY  = os.getenv("KMA_API_KEY", "")
_BASE_URL = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"

# 강수형태(PTY) 코드 → 상태 텍스트 + 색상
_PTY_MAP = {
    "0": ("맑음 ☀️",    "#f59e0b"),
    "1": ("비 🌧️",     "#3b82f6"),
    "2": ("비/눈 🌨️",  "#8b5cf6"),
    "3": ("눈 ❄️",     "#6ee7f7"),
    "5": ("빗방울 🌦️", "#60a5fa"),
    "6": ("눈날림 🌨️", "#a5b4fc"),
    "7": ("눈날림 ❄️", "#93c5fd"),
}

# ── 인메모리 캐시 (마지막 성공 응답 보존, TTL = 2시간) ──────────────
_CACHE: dict = {}
_CACHE_TTL_SECONDS = 7200  # 2시간


def _kst_now() -> datetime:
    return datetime.utcnow() + timedelta(hours=9)


def _base_dt(hours_back: int = 1) -> tuple[str, str]:
    """초단기실황 기준 시각: 현재 KST 기준 N시간 전 정시"""
    base = _kst_now() - timedelta(hours=hours_back)
    return base.strftime("%Y%m%d"), base.strftime("%H") + "00"


def _cached_response(error_type: str, error_msg: str) -> dict:
    """캐시가 유효하면 캐시 데이터에 경고 필드를 붙여 반환한다."""
    if _CACHE:
        cached_at = _CACHE.get("_cached_at")
        age_sec = (_kst_now() - cached_at).total_seconds() if cached_at else 9999
        if age_sec < _CACHE_TTL_SECONDS:
            result = dict(_CACHE)
            result.pop("_cached_at", None)
            result["from_cache"] = True
            result["cache_age_min"] = round(age_sec / 60, 1)
            result["error_type"] = error_type
            result["error"] = error_msg
            return result
    # 캐시도 없을 때 최소 응답
    return {
        "temperature": None,
        "humidity":    None,
        "wind_speed":  None,
        "condition":   "데이터 로딩 실패",
        "color":       "#ef4444",
        "location":    "서울특별시 (nx=55, ny=127)",
        "updated_at":  _kst_now().strftime("%Y-%m-%dT%H:%M"),
        "source":      "Korea Meteorological Administration (KMA)",
        "from_cache":  False,
        "error_type":  error_type,
        "error":       error_msg,
    }


def _call_api(nx: int, ny: int, hours_back: int) -> dict:
    """단일 base_time 기준으로 KMA API를 호출하고 파싱된 dict를 반환한다.
    실패 시 error_type 필드가 포함된 dict를 반환한다."""
    base_date, base_time = _base_dt(hours_back)
    url = (
        f"{_BASE_URL}"
        f"?serviceKey={_API_KEY}"
        f"&pageNo=1&numOfRows=100&dataType=JSON"
        f"&base_date={base_date}&base_time={base_time}"
        f"&nx={nx}&ny={ny}"
    )

    try:
        resp = requests.get(url, timeout=7)
    except requests.exceptions.Timeout:
        return {"error_type": "TIMEOUT", "error": f"API 응답 초과 (base_time={base_time})"}
    except requests.exceptions.ConnectionError as e:
        return {"error_type": "NETWORK_ERROR", "error": str(e)}

    # HTTP 상태 코드 분류 (raise_for_status 대신 명시적 처리)
    if resp.status_code == 403:
        return {"error_type": "HTTP_403",
                "error": "서비스키 인증 실패 (403) — .env의 KMA_API_KEY를 확인하세요."}
    if resp.status_code == 401:
        return {"error_type": "HTTP_401", "error": "인증 오류 (401)"}
    if resp.status_code != 200:
        return {"error_type": f"HTTP_{resp.status_code}",
                "error": f"예상치 못한 HTTP 상태 코드: {resp.status_code}"}

    try:
        body = resp.json()
    except ValueError:
        return {"error_type": "PARSE_ERROR", "error": "JSON 파싱 실패 — 응답이 JSON이 아닙니다."}

    try:
        header = body["response"]["header"]
        result_code = header.get("resultCode", "??")
        if result_code == "03":
            return {"error_type": "NODATA",
                    "error": f"데이터 없음 (NODATA, base_time={base_time})"}
        if result_code != "00":
            return {"error_type": f"API_{result_code}",
                    "error": f"기상청 API 오류: {header.get('resultMsg', 'unknown')}"}

        items = body["response"]["body"]["items"]["item"]
    except (KeyError, TypeError) as e:
        return {"error_type": "PARSE_ERROR", "error": f"응답 구조 오류: {e}"}

    try:
        obs = {item["category"]: item["obsrValue"] for item in items}
        temperature = float(obs.get("T1H", 0))
        humidity    = float(obs.get("REH", 0))
        wind_speed  = float(obs.get("WSD", 0))
        pty_code    = str(obs.get("PTY", "0"))
        condition, color = _PTY_MAP.get(pty_code, ("흐림 ☁️", "#64748b"))
    except (ValueError, TypeError, KeyError) as e:
        return {"error_type": "PARSE_ERROR", "error": f"데이터 파싱 오류: {e}"}

    hh, mm = base_time[:2], base_time[2:]
    return {
        "temperature": temperature,
        "humidity":    humidity,
        "wind_speed":  wind_speed,
        "condition":   condition,
        "color":       color,
        "location":    "서울특별시 (nx=55, ny=127)",
        "updated_at":  f"{base_date[:4]}-{base_date[4:6]}-{base_date[6:]}T{hh}:{mm}",
        "source":      "Korea Meteorological Administration (KMA)",
        "base_date":   base_date,
        "base_time":   base_time,
        "from_cache":  False,
    }


def fetch_weather(nx: int = 55, ny: int = 127) -> dict:
    """KMA 초단기실황 조회. NODATA 시 2시간 전으로 재시도. 실패 시 캐시 폴백."""

    # 1차 시도: 1시간 전
    result = _call_api(nx, ny, hours_back=1)

    # NODATA이면 2시간 전으로 재시도
    if result.get("error_type") == "NODATA":
        result = _call_api(nx, ny, hours_back=2)

    # 성공 시 캐시 갱신
    if "error_type" not in result:
        _CACHE.clear()
        _CACHE.update(result)
        _CACHE["_cached_at"] = _kst_now()
        return result

    # 실패 시 캐시 폴백
    return _cached_response(result["error_type"], result["error"])
