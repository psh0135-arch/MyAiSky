"""
기상청 초단기실황조회(getUltraSrtNcst) API 연동 모듈
- 서울 격자 좌표: nx=55, ny=127
- 매시 약 10분 후 갱신 → 안전하게 1시간 전 base_time 사용
- serviceKey 이중 인코딩 방지: URL 문자열에 직접 삽입
"""
import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

_API_KEY  = os.getenv("KMA_API_KEY", "")
_BASE_URL = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtNcst"

# 강수형태(PTY) 코드 → 한국어 상태
_PTY_MAP = {
    "0": ("맑음 ☀️",    "#f59e0b"),
    "1": ("비 🌧️",     "#3b82f6"),
    "2": ("비/눈 🌨️",  "#8b5cf6"),
    "3": ("눈 ❄️",     "#6ee7f7"),
    "5": ("빗방울 🌦️", "#60a5fa"),
    "6": ("눈날림 🌨️", "#a5b4fc"),
    "7": ("눈날림 ❄️", "#93c5fd"),
}


def _kst_now() -> datetime:
    return datetime.utcnow() + timedelta(hours=9)


def _base_dt() -> tuple[str, str]:
    """초단기실황 기준 시각: 현재 KST 기준 1시간 전 정시"""
    base = _kst_now() - timedelta(hours=1)
    return base.strftime("%Y%m%d"), base.strftime("%H") + "00"


def fetch_weather(nx: int = 55, ny: int = 127) -> dict:
    base_date, base_time = _base_dt()

    # requests params 사용 시 serviceKey 이중 인코딩 발생 → URL에 직접 삽입
    url = (
        f"{_BASE_URL}"
        f"?serviceKey={_API_KEY}"
        f"&pageNo=1&numOfRows=100&dataType=JSON"
        f"&base_date={base_date}&base_time={base_time}"
        f"&nx={nx}&ny={ny}"
    )

    try:
        resp = requests.get(url, timeout=7)
        resp.raise_for_status()
        body = resp.json()

        header = body["response"]["header"]
        if header["resultCode"] != "00":
            raise ValueError(f"기상청 API 오류: {header['resultMsg']}")

        items = body["response"]["body"]["items"]["item"]
        obs = {item["category"]: item["obsrValue"] for item in items}

        temperature = float(obs.get("T1H", 0))
        humidity    = float(obs.get("REH", 0))
        wind_speed  = float(obs.get("WSD", 0))
        pty_code    = obs.get("PTY", "0")
        condition, color = _PTY_MAP.get(pty_code, ("흐림 ☁️", "#64748b"))

        hh, mm = base_time[:2], base_time[2:]
        updated_at = f"{base_date[:4]}-{base_date[4:6]}-{base_date[6:]}T{hh}:{mm}"

        return {
            "temperature": temperature,
            "humidity":    humidity,
            "wind_speed":  wind_speed,
            "condition":   condition,
            "color":       color,
            "location":    "서울특별시 (nx=55, ny=127)",
            "updated_at":  updated_at,
            "source":      "Korea Meteorological Administration (KMA)",
            "base_date":   base_date,
            "base_time":   base_time,
        }

    except Exception as e:
        now_str = _kst_now().strftime("%Y-%m-%dT%H:%M")
        return {
            "temperature": None,
            "humidity":    None,
            "wind_speed":  None,
            "condition":   "데이터 로딩 실패",
            "color":       "#ef4444",
            "location":    "서울특별시 (nx=55, ny=127)",
            "updated_at":  now_str,
            "source":      "Korea Meteorological Administration (KMA)",
            "error":       str(e),
        }
