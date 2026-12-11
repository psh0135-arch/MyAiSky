from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import requests
from datetime import datetime

app = FastAPI(title="myAISky")

app.mount("/images", StaticFiles(directory="images"), name="images")

# 기상청 API 연동 초안 (공개 테스트 도시: Seoul, Open-Meteo 무료 API 사용)
def fetch_weather(lat: float = 37.5665, lon: float = 126.9780) -> dict:
    """Open-Meteo 무료 API로 현재 기상 데이터를 가져옵니다."""
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weathercode"
        f"&timezone=Asia%2FSeoul"
    )
    try:
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        current = data["current"]
        code = current["weathercode"]
        status_map = {
            range(0, 1): "맑음 ☀️",
            range(1, 4): "구름 조금 🌤️",
            range(45, 48): "안개 🌫️",
            range(51, 68): "비 🌧️",
            range(71, 78): "눈 ❄️",
            range(80, 83): "소나기 🌦️",
            range(95, 100): "뇌우 ⛈️",
        }
        status = "흐림 ☁️"
        for r, label in status_map.items():
            if code in r:
                status = label
                break
        return {
            "temperature": current["temperature_2m"],
            "humidity": current["relative_humidity_2m"],
            "wind_speed": current["wind_speed_10m"],
            "status": status,
            "location": "Seoul, KR",
            "updated_at": current["time"],
        }
    except Exception as e:
        return {
            "temperature": "--",
            "humidity": "--",
            "wind_speed": "--",
            "status": "데이터 로딩 실패",
            "location": "Seoul, KR",
            "updated_at": datetime.now().strftime("%Y-%m-%dT%H:%M"),
            "error": str(e),
        }


@app.get("/api/weather")
def get_weather():
    """현재 기상 데이터를 JSON으로 반환합니다."""
    return fetch_weather()


DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>myAISky – AI Weather & Agent Monitoring Dashboard</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    min-height: 100vh;
    font-family: 'Segoe UI', system-ui, sans-serif;
    background-image: url('/images/sky.jpg');
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
    background-repeat: no-repeat;
    color: #2d2d2d;
  }

  .overlay {
    min-height: 100vh;
    padding: 24px;
    background: rgba(0, 0, 0, 0.18);
  }

  /* ── Header ── */
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(248, 245, 238, 0.90);
    border-radius: 16px;
    padding: 20px 28px;
    box-shadow: 0 8px 32px rgba(0,0,0,0.18);
    margin-bottom: 24px;
  }
  .header-left h1 {
    font-size: 2rem;
    font-weight: 800;
    letter-spacing: -1px;
    background: linear-gradient(135deg, #2563eb, #7c3aed);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }
  .header-left p {
    font-size: 0.85rem;
    color: #666;
    margin-top: 2px;
  }
  .badge {
    background: linear-gradient(135deg, #22c55e, #16a34a);
    color: #fff;
    font-size: 0.75rem;
    font-weight: 700;
    padding: 6px 14px;
    border-radius: 999px;
    letter-spacing: 0.5px;
    box-shadow: 0 2px 8px rgba(34,197,94,0.35);
    animation: pulse 2s infinite;
  }
  @keyframes pulse {
    0%, 100% { box-shadow: 0 2px 8px rgba(34,197,94,0.35); }
    50%       { box-shadow: 0 2px 20px rgba(34,197,94,0.65); }
  }

  /* ── Stats Cards ── */
  .stats-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 16px;
    margin-bottom: 24px;
  }
  .stat-card {
    background: rgba(248, 245, 238, 0.90);
    border-radius: 14px;
    padding: 20px 22px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.12);
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .stat-card .label {
    font-size: 0.75rem;
    color: #888;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
  .stat-card .value {
    font-size: 1.9rem;
    font-weight: 800;
    color: #1e293b;
  }
  .stat-card .sub { font-size: 0.78rem; color: #94a3b8; }

  /* ── Main Grid ── */
  .main-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 24px;
  }
  @media (max-width: 768px) { .main-grid { grid-template-columns: 1fr; } }

  /* ── Weather Card ── */
  .card {
    background: rgba(248, 245, 238, 0.90);
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 6px 28px rgba(0,0,0,0.14);
  }
  .card h2 {
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 18px;
    color: #334155;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .weather-main {
    display: flex;
    align-items: center;
    gap: 20px;
    margin-bottom: 18px;
  }
  .temp-big { font-size: 3.5rem; font-weight: 900; color: #1e293b; }
  .weather-details { display: flex; flex-direction: column; gap: 4px; }
  .weather-details span { font-size: 0.85rem; color: #64748b; }
  .trend-bar {
    height: 6px;
    border-radius: 999px;
    background: linear-gradient(90deg, #60a5fa, #a78bfa, #f472b6);
    margin-top: 14px;
    position: relative;
    overflow: hidden;
  }
  .trend-bar::after {
    content: '';
    position: absolute;
    top: 0; left: -100%;
    width: 100%; height: 100%;
    background: rgba(255,255,255,0.4);
    animation: shimmer 2.5s infinite;
  }
  @keyframes shimmer {
    to { left: 100%; }
  }
  .trend-label {
    display: flex;
    justify-content: space-between;
    font-size: 0.72rem;
    color: #94a3b8;
    margin-top: 6px;
  }

  /* ── Log Panel ── */
  .log-panel {
    background: #1e2330;
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 6px 28px rgba(0,0,0,0.30);
    color: #c9d1d9;
  }
  .log-panel h2 {
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 16px;
    color: #58a6ff;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .log-entry {
    font-size: 0.78rem;
    font-family: 'Cascadia Code', 'Consolas', monospace;
    padding: 6px 10px;
    border-radius: 6px;
    margin-bottom: 6px;
    line-height: 1.5;
    border-left: 3px solid;
  }
  .log-info  { background: rgba(88,166,255,0.08); border-color: #58a6ff; }
  .log-ok    { background: rgba(63,185,80,0.08);  border-color: #3fb950; }
  .log-warn  { background: rgba(255,197,61,0.08); border-color: #ffc53d; }
  .log-err   { background: rgba(248,81,73,0.08);  border-color: #f85149; }
  .log-ts    { color: #58a6ff; margin-right: 6px; }
  .dot-live  {
    display: inline-block;
    width: 8px; height: 8px;
    border-radius: 50%;
    background: #3fb950;
    animation: blink 1s infinite;
    margin-right: 4px;
  }
  @keyframes blink {
    0%, 100% { opacity: 1; } 50% { opacity: 0.2; }
  }

  /* ── Control Panel ── */
  .control-panel {
    background: rgba(248, 245, 238, 0.90);
    border-radius: 16px;
    padding: 24px;
    box-shadow: 0 4px 20px rgba(0,0,0,0.12);
  }
  .control-panel h2 {
    font-size: 1rem;
    font-weight: 700;
    margin-bottom: 18px;
    color: #334155;
  }
  .btn-row { display: flex; gap: 12px; flex-wrap: wrap; }
  .btn {
    padding: 10px 22px;
    border: none;
    border-radius: 10px;
    font-size: 0.85rem;
    font-weight: 700;
    cursor: pointer;
    transition: all 0.2s;
    letter-spacing: 0.3px;
  }
  .btn-primary {
    background: linear-gradient(135deg, #2563eb, #7c3aed);
    color: #fff;
    box-shadow: 0 2px 10px rgba(37,99,235,0.35);
  }
  .btn-primary:hover { transform: translateY(-2px); box-shadow: 0 6px 18px rgba(37,99,235,0.45); }
  .btn-secondary {
    background: #f1f5f9;
    color: #334155;
    border: 1px solid #e2e8f0;
  }
  .btn-secondary:hover { background: #e2e8f0; }
  .btn-success {
    background: linear-gradient(135deg, #22c55e, #16a34a);
    color: #fff;
  }
  .btn-success:hover { transform: translateY(-2px); }
  #sync-status { margin-top: 12px; font-size: 0.82rem; color: #64748b; min-height: 20px; }
</style>
</head>
<body>
<div class="overlay">

  <!-- Header -->
  <header>
    <div class="header-left">
      <h1>myAISky</h1>
      <p>AI Weather &amp; Agent Monitoring Dashboard</p>
    </div>
    <span class="badge">🛰️ 24/7 Sandbox Active</span>
  </header>

  <!-- Stats Row -->
  <div class="stats-row" id="stats-row">
    <div class="stat-card">
      <span class="label">현재 기온</span>
      <span class="value" id="s-temp">--°C</span>
      <span class="sub">Seoul, KR</span>
    </div>
    <div class="stat-card">
      <span class="label">습도</span>
      <span class="value" id="s-hum">--%</span>
      <span class="sub">상대 습도</span>
    </div>
    <div class="stat-card">
      <span class="label">풍속</span>
      <span class="value" id="s-wind">-- km/h</span>
      <span class="sub">지상 10m</span>
    </div>
    <div class="stat-card">
      <span class="label">날씨 상태</span>
      <span class="value" style="font-size:1.3rem" id="s-status">--</span>
      <span class="sub" id="s-updated">업데이트 중...</span>
    </div>
  </div>

  <!-- Main Grid -->
  <div class="main-grid">

    <!-- Weather Card -->
    <div class="card">
      <h2>🌡️ 실시간 기상 데이터 분석</h2>
      <div class="weather-main">
        <div class="temp-big" id="w-temp">--°</div>
        <div class="weather-details">
          <span id="w-status">데이터 로딩 중...</span>
          <span id="w-loc">📍 Seoul, KR</span>
          <span id="w-hum">💧 습도: --%</span>
          <span id="w-wind">💨 풍속: -- km/h</span>
        </div>
      </div>
      <p style="font-size:0.8rem;color:#94a3b8;margin-bottom:8px">온도 트렌드 (최근 24h)</p>
      <div class="trend-bar"></div>
      <div class="trend-label">
        <span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>NOW</span>
      </div>
    </div>

    <!-- AI Agent Log Panel -->
    <div class="log-panel">
      <h2><span class="dot-live"></span>AI 에이전트 실시간 로그</h2>
      <div id="log-container"></div>
    </div>

  </div>

  <!-- Manual Control Panel -->
  <div class="control-panel">
    <h2>🕹️ Manual Control Panel</h2>
    <div class="btn-row">
      <button class="btn btn-primary" onclick="syncData()">🔄 데이터 동기화</button>
      <button class="btn btn-success" onclick="generateReport()">📄 리포트 생성</button>
      <button class="btn btn-secondary" onclick="clearLogs()">🗑️ 로그 초기화</button>
    </div>
    <div id="sync-status"></div>
  </div>

</div>

<script>
  const logs = [];

  function addLog(type, msg) {
    const now = new Date().toLocaleTimeString('ko-KR', {hour12: false});
    const entry = { type, msg, ts: now };
    logs.unshift(entry);
    if (logs.length > 30) logs.pop();
    renderLogs();
  }

  function renderLogs() {
    const c = document.getElementById('log-container');
    c.innerHTML = logs.slice(0, 12).map(l =>
      `<div class="log-entry log-${l.type}">
        <span class="log-ts">[${l.ts}]</span>${l.msg}
      </div>`
    ).join('');
  }

  async function fetchWeather() {
    addLog('info', 'WeatherAgent → Open-Meteo API 요청 시작...');
    try {
      const res = await fetch('/api/weather');
      const d = await res.json();

      if (d.error) throw new Error(d.error);

      const temp = typeof d.temperature === 'number' ? d.temperature.toFixed(1) : '--';
      document.getElementById('s-temp').textContent  = temp + '°C';
      document.getElementById('s-hum').textContent   = d.humidity + '%';
      document.getElementById('s-wind').textContent  = d.wind_speed + ' km/h';
      document.getElementById('s-status').textContent = d.status;
      document.getElementById('s-updated').textContent = '갱신: ' + d.updated_at;

      document.getElementById('w-temp').textContent   = temp + '°';
      document.getElementById('w-status').textContent = d.status;
      document.getElementById('w-hum').textContent    = '💧 습도: ' + d.humidity + '%';
      document.getElementById('w-wind').textContent   = '💨 풍속: ' + d.wind_speed + ' km/h';
      document.getElementById('w-loc').textContent    = '📍 ' + d.location;

      addLog('ok', `WeatherAgent → 기온 ${temp}°C / ${d.status} 수신 완료`);
      addLog('ok', `DataSync → 대시보드 갱신 성공`);
    } catch (e) {
      addLog('err', 'WeatherAgent → API 오류: ' + e.message);
    }
  }

  function syncData() {
    document.getElementById('sync-status').textContent = '⏳ 동기화 중...';
    addLog('info', 'ManualSync → 사용자 요청으로 데이터 동기화 시작');
    fetchWeather().then(() => {
      document.getElementById('sync-status').textContent = '✅ 동기화 완료 – ' + new Date().toLocaleTimeString('ko-KR');
    });
  }

  function generateReport() {
    addLog('info', 'ReportAgent → 리포트 생성 요청 접수');
    setTimeout(() => addLog('ok', 'ReportAgent → 기상 요약 리포트 생성 완료'), 1200);
    setTimeout(() => addLog('ok', 'ReportAgent → PDF 렌더링 대기 중 (샌드박스 모드)'), 2200);
    document.getElementById('sync-status').textContent = '📄 리포트 생성 완료 (샌드박스 모드)';
  }

  function clearLogs() {
    logs.length = 0;
    renderLogs();
    addLog('info', 'System → 로그 초기화 완료');
  }

  // 초기 로그 & 자동 갱신
  addLog('info', 'System → myAISky 대시보드 초기화');
  addLog('info', 'AgentCore → 샌드박스 환경 활성화 완료');
  fetchWeather();
  setInterval(fetchWeather, 60000); // 1분마다 자동 갱신
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def dashboard():
    """메인 대시보드 HTML을 반환합니다."""
    return DASHBOARD_HTML
