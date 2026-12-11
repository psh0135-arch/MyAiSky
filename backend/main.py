import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import JSONResponse

from backend.database import init_db, insert_weather, get_recent_logs
from backend.weather import fetch_weather

BASE_DIR     = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, "frontend", "templates")
STATIC_DIR   = os.path.join(BASE_DIR, "frontend", "static")

app = FastAPI(title="myAISky")

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATE_DIR)

init_db()


@app.get("/")
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})


@app.get("/api/weather")
def api_weather():
    """기상청 초단기실황 데이터를 조회하고 DB에 자동 저장합니다."""
    data = fetch_weather()
    if not data.get("error") and data.get("temperature") is not None:
        insert_weather(
            temperature=data["temperature"],
            humidity=data["humidity"],
            wind_speed=data["wind_speed"],
            condition=data["condition"],
            location=data["location"],
        )
    return data


@app.post("/api/weather/save")
def api_weather_save():
    """현재 기상 데이터를 명시적으로 DB에 저장합니다."""
    data = fetch_weather()
    if data.get("error"):
        return JSONResponse(status_code=502, content={"detail": data["error"]})
    insert_weather(
        temperature=data["temperature"],
        humidity=data["humidity"],
        wind_speed=data["wind_speed"],
        condition=data["condition"],
        location=data["location"],
    )
    return {"status": "saved", "data": data}


@app.get("/api/weather/logs")
def api_weather_logs(limit: int = 50):
    """저장된 기상 로그를 최신순으로 반환합니다."""
    return get_recent_logs(limit=limit)
