import requests
from datetime import datetime

WEATHER_CODE_MAP = {
    range(0, 1):   "맑음 ☀️",
    range(1, 4):   "구름 조금 🌤️",
    range(45, 48): "안개 🌫️",
    range(51, 68): "비 🌧️",
    range(71, 78): "눈 ❄️",
    range(80, 83): "소나기 🌦️",
    range(95, 100): "뇌우 ⛈️",
}


def fetch_weather(lat: float = 37.5665, lon: float = 126.9780) -> dict:
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weathercode"
        f"&timezone=Asia%2FSeoul"
    )
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        current = resp.json()["current"]
        code = current["weathercode"]

        condition = "흐림 ☁️"
        for r, label in WEATHER_CODE_MAP.items():
            if code in r:
                condition = label
                break

        return {
            "temperature": current["temperature_2m"],
            "humidity":    current["relative_humidity_2m"],
            "wind_speed":  current["wind_speed_10m"],
            "condition":   condition,
            "location":    "Seoul, KR",
            "updated_at":  current["time"],
        }
    except Exception as e:
        return {
            "temperature": None,
            "humidity":    None,
            "wind_speed":  None,
            "condition":   "데이터 로딩 실패",
            "location":    "Seoul, KR",
            "updated_at":  datetime.now().strftime("%Y-%m-%dT%H:%M"),
            "error":       str(e),
        }
