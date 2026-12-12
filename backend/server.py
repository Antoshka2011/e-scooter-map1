import math
import time
import uuid
import os
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query, HTTPException, Header, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from pydantic import BaseModel, Field

from backend.db import (
    init_db,
    create_user,
    authenticate_user,
    create_session,
    get_user_by_token,
    delete_session,
    list_users,
    get_db_stats,
    get_connection
)

# --- МОДЕЛИ ДАННЫХ ДЛЯ АУТЕНТИФИКАЦИИ ---

class RegisterRequest(BaseModel):
    email: str = Field(..., description="Адрес электронной почты пользователя")
    password: str = Field(..., min_length=6, description="Пароль пользователя (минимум 6 символов)")
    name: str = Field(..., description="Имя райдера или позывной")
    scooter_model: Optional[str] = Field("", description="Модель электросамоката / транспорта")

class LoginRequest(BaseModel):
    email: str = Field(..., description="Адрес электронной почты")
    password: str = Field(..., description="Пароль")

# --- МОДЕЛИ ДАННЫХ ДЛЯ МЕТОК (Pydantic) ---

class ReportCreate(BaseModel):
    type: str = Field(..., description="Тип: police, accident, road_hazard, speed_trap")
    lat: float = Field(..., description="Широта (Latitude)")
    lng: float = Field(..., description="Долгота (Longitude)")
    title: Optional[str] = "Метка патруля / опасности"
    description: Optional[str] = None
    user_id: Optional[str] = None

class Report(BaseModel):
    id: str
    type: str
    lat: float
    lng: float
    title: str
    description: Optional[str] = None
    user_id: Optional[str] = None
    confirmations: int = 1
    dismissals: int = 0
    status: str = "active" # active, expired, dismissed
    created_at: float
    expires_at: float
    distance_meters: Optional[float] = None

class VoteRequest(BaseModel):
    is_confirmed: bool # True = на месте, False = уехали

# --- УТИЛИТЫ ГЕОМЕТРИИ (Формула гаверсинусов) ---

def calculate_distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Вычисляет расстояние в метрах между двумя точками на Земле."""
    R = 6371000.0  # радиус Земли в метрах
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return R * c

# --- МЕНЕДЖЕР WEBSOCKET СОЕДИНЕНИЙ ---

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        # Limit to 15 simultaneous clients for small deployment
        if len(self.active_connections) >= 15:
            # Refuse additional connections gracefully
            await websocket.close(code=1000, reason='Connection limit reached')
            return
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                dead_connections.append(connection)
        for dc in dead_connections:
            self.disconnect(dc)

manager = ConnectionManager()

# --- УПРАВЛЕНИЕ ЖИЗНЕННЫМ ЦИКЛОМ (LIFESPAN) ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Инициализация базы данных SQLite при старте
    init_db()
    print("База данных SQLite (users, sessions, reports) успешно инициализирована.")
    yield

# --- ИНИЦИАЛИЗАЦИЯ FASTAPI ---

app = FastAPI(
    title="RideRadar API & Auth",
    description="Гео-бэкенд и система регистрации пользователей с базой данных SQLite",
    version="1.1.0",
    lifespan=lifespan
)

# Настройка CORS (для Same-Origin заголовки CORS не требуются; при необходимости можно задать CORS_ORIGINS через запятую)
_cors_origins = [origin.strip() for origin in os.environ.get("CORS_ORIGINS", "").split(",") if origin.strip()]
if _cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Хранилище меток в оперативной памяти (In-Memory кэш с синхронизацией)
REPORTS_DB: Dict[str, Report] = {}

# Начальная тестовая метка патруля в г. Антиб (Antibes, France)
initial_report_id = "initial_police_1"
REPORTS_DB[initial_report_id] = Report(
    id=initial_report_id,
    type="police",
    lat=43.582444,
    lng=7.126923,
    title="Police Nationale / Contrôle Trottinettes",
    description="Проверка мощности электросамокатов и скоростного режима",
    confirmations=3,
    dismissals=0,
    status="active",
    created_at=time.time(),
    expires_at=time.time() + 3600 # 60 минут
)

# --- ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ АВТОРИЗАЦИИ ---

def extract_token_from_header(authorization: Optional[str] = Header(None)) -> Optional[str]:
    """Извлечение Bearer токена из заголовка Authorization"""
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return authorization

# --- REST ЭНДПОИНТЫ: СИСТЕМА РЕГИСТРАЦИИ И АУТЕНТИФИКАЦИИ ---

@app.post("/api/auth/register", status_code=201)
def api_register(payload: RegisterRequest):
    """
    Регистрация пользователя по email.
    Все данные (email, хэш пароля с солью, имя, модель самоката)
    сохраняются в постоянную базу данных на сервере.
    """
    try:
        user = create_user(
            email=payload.email,
            password=payload.password,
            name=payload.name,
            scooter_model=payload.scooter_model
        )
        token = create_session(user["id"])
        return {
            "success": True,
            "message": "Регистрация прошла успешно!",
            "token": token,
            "user": user
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка сервера при регистрации: {str(e)}")

@app.post("/api/auth/login")
def api_login(payload: LoginRequest):
    """
    Авторизация пользователя по email и паролю.
    Проверяет существование в базе данных и валидирует хэш пароля.
    """
    try:
        user = authenticate_user(payload.email, payload.password)
        if not user:
            raise HTTPException(status_code=401, detail="Неверный email или пароль")

        token = create_session(user["id"])
        return {
            "success": True,
            "message": "Вход выполнен успешно!",
            "token": token,
            "user": user
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/auth/me")
def api_get_current_user(
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None)
):
    """
    Получение данных текущего авторизованного пользователя из базы данных
    по переданному токену сессии.
    """
    auth_token = extract_token_from_header(authorization) or token
    if not auth_token:
        raise HTTPException(status_code=401, detail="Токен авторизации не предоставлен")

    user = get_user_by_token(auth_token)
    if not user:
        raise HTTPException(status_code=401, detail="Сессия недействительна или истекла")

    return {
        "success": True,
        "user": user
    }

@app.post("/api/auth/logout")
def api_logout(
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None)
):
    """
    Выход из аккаунта и удаление активной сессии из базы данных
    """
    auth_token = extract_token_from_header(authorization) or token
    if auth_token:
        delete_session(auth_token)
    return {"success": True, "message": "Сессия успешно завершена"}

@app.get("/api/users")
def api_get_users(
    limit: int = 50,
    authorization: Optional[str] = Header(None),
    token: Optional[str] = Query(None)
):
    """
    Список зарегистрированных пользователей (только для авторизованных пользователей, без email и секретов).
    """
    auth_token = extract_token_from_header(authorization) or token
    if not auth_token or not get_user_by_token(auth_token):
        raise HTTPException(status_code=401, detail="Требуется авторизация")

    users = [
        {
            "id": u["id"],
            "name": u["name"],
            "scooter_model": u["scooter_model"],
            "reputation_score": u["reputation_score"],
            "created_at": u["created_at"],
        }
        for u in list_users(limit=limit)
    ]
    return {
        "count": len(users),
        "users": users
    }

@app.get("/api/db/status")
def api_get_db_status():
    """
    Проверка состояния и статистики базы данных на сервере
    """
    return get_db_stats()

@app.get("/api/health", status_code=200)
def health_check():
    """Публичный healthcheck-эндпоинт для проверки доступности сервера."""
    return {"status": "ok"}

# --- REST ЭНДПОИНТЫ МЕТОК ---

@app.post("/api/reports", response_model=Report, status_code=201)
async def create_report(
    payload: ReportCreate,
    authorization: Optional[str] = Header(None)
):
    """
    Создание отметки (полиция в 1 клик, авария, препятствие).
    Мгновенно уведомляет всех подключенных пользователей по WebSocket.
    Сохраняет в оперативную память и в SQLite.
    """
    report_id = f"rep_{uuid.uuid4().hex[:8]}"
    now = time.time()
    ttl_seconds = 3600  # Время жизни 60 минут

    # Проверяем, авторизован ли пользователь, создающий метку
    user_id = payload.user_id
    if not user_id:
        token = extract_token_from_header(authorization)
        if token:
            user = get_user_by_token(token)
            if user:
                user_id = user["id"]

    new_report = Report(
        id=report_id,
        type=payload.type,
        lat=payload.lat,
        lng=payload.lng,
        title=payload.title or "Метка патруля",
        description=payload.description,
        user_id=user_id,
        confirmations=1,
        dismissals=0,
        status="active",
        created_at=now,
        expires_at=now + ttl_seconds
    )

    REPORTS_DB[report_id] = new_report

    # Также сохраняем метку в базу данных SQLite
    try:
        with get_connection() as conn:
            conn.execute("""
                INSERT INTO reports (id, user_id, type, lat, lng, title, description, confirmations, dismissals, status, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 1, 0, 'active', ?, ?)
            """, (report_id, user_id, payload.type, payload.lat, payload.lng, payload.title or "Метка", payload.description, now, now + ttl_seconds))
            conn.commit()
    except Exception as e:
        print(f"Ошибка сохранения метки в БД: {e}")

    # Рассылаем всем клиентам сообщение о новой метке
    await manager.broadcast({
        "event": "NEW_REPORT",
        "report": new_report.model_dump()
    })

    return new_report

@app.get("/api/reports/nearby", response_model=List[Report])
def get_nearby_reports(
    lat: float = Query(..., description="Текущая широта райдера"),
    lng: float = Query(..., description="Текущая долгота райдера"),
    radius_meters: float = Query(3000.0, description="Радиус поиска в метрах")
):
    """
    Возвращает все активные метки в заданном радиусе (по умолчанию 3 км),
    отсортированные по удаленности от райдера.
    """
    now = time.time()
    results = []

    for report in list(REPORTS_DB.values()):
        # Проверяем не истек ли срок
        if report.expires_at < now or report.status != "active":
            report.status = "expired"
            continue

        dist = calculate_distance_meters(lat, lng, report.lat, report.lng)
        if dist <= radius_meters:
            report_copy = report.model_copy()
            report_copy.distance_meters = round(dist, 1)
            results.append(report_copy)

    # Сортируем от ближайшей к самой дальней
    results.sort(key=lambda r: r.distance_meters if r.distance_meters is not None else 999999)
    return results

@app.post("/api/reports/{report_id}/vote", response_model=Report)
async def vote_report(report_id: str, vote: VoteRequest):
    """
    Подтверждение («Все еще на месте») или опровержение («Уехали / нет ничего»).
    """
    if report_id not in REPORTS_DB:
        raise HTTPException(status_code=404, detail="Метка не найдена")

    report = REPORTS_DB[report_id]
    if vote.is_confirmed:
        report.confirmations += 1
        report.expires_at = max(report.expires_at, time.time() + 1800)
    else:
        report.dismissals += 1
        if report.dismissals >= 3 and report.dismissals > report.confirmations:
            report.status = "dismissed"

    await manager.broadcast({
        "event": "REPORT_VOTE_UPDATE",
        "report": report.model_dump()
    })

    return report

@app.get("/api/zones")
def get_red_zones():
    """
    Возвращает «Красные зоны» высокой плотности проверок и опасных мест.
    """
    zones = []
    for r in REPORTS_DB.values():
        if r.status == "active" and r.type == "police":
            zones.append({
                "id": f"zone_{r.id}",
                "report_id": r.id,
                "center": {"lat": r.lat, "lng": r.lng},
                "radius_meters": 200,
                "risk_level": min(5, 1 + r.confirmations)
            })
    return {"zones": zones}

# --- WEBSOCKET ДЛЯ МГНОВЕННЫХ ОПОВЕЩЕНИЙ ---

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            if data.get("action") == "ping_location":
                user_lat = data.get("lat")
                user_lng = data.get("lng")
                if user_lat and user_lng:
                    for r in REPORTS_DB.values():
                        if r.status == "active" and r.type == "police":
                            d = calculate_distance_meters(user_lat, user_lng, r.lat, r.lng)
                            if d <= 250:
                                await websocket.send_json({
                                    "event": "PROXIMITY_ALERT",
                                    "distance_meters": round(d),
                                    "report": r.model_dump()
                                })
                                break
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

# --- РАЗДАЧА FRONTEND (SAME-ORIGIN) ---
# Регистрируется строго ПОСЛЕ всех маршрутов /api/* и /ws, чтобы не перехватывать API.

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.realpath(os.path.join(BASE_DIR, "frontend"))

def _resolve_frontend_file(filename: str) -> Optional[str]:
    """Безопасно ищет статический файл строго внутри frontend/."""
    safe_name = filename.lstrip("/")
    if not safe_name or safe_name.startswith("api/") or safe_name == "api":
        return None
    candidate = os.path.realpath(os.path.join(FRONTEND_DIR, safe_name))
    if candidate.startswith(FRONTEND_DIR + os.sep) and os.path.isfile(candidate):
        return candidate
    return None

def _serve_html_with_env(path: str) -> HTMLResponse:
    """Отдаёт HTML-страницу, подставляя настройки из переменных окружения."""
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    maps_key = os.getenv("GOOGLE_MAPS_API_KEY", "")
    html = html.replace("__GOOGLE_MAPS_API_KEY__", maps_key)
    return HTMLResponse(content=html)

@app.get("/", include_in_schema=False)
def get_root():
    for name in ("google_maps.html", "index.html"):
        path = _resolve_frontend_file(name)
        if path:
            return _serve_html_with_env(path)
    return {
        "service": "RideRadar API",
        "status": "online",
        "active_reports": len([r for r in REPORTS_DB.values() if r.status == "active"]),
        "docs_url": "/docs"
    }

@app.get("/manifest.json", include_in_schema=False)
def get_manifest():
    path = _resolve_frontend_file("manifest.json")
    if path:
        return FileResponse(path, media_type="application/manifest+json")
    raise HTTPException(status_code=404, detail="manifest.json not found")

@app.get("/google", include_in_schema=False)
def get_google_view():
    for name in ("google_maps.html", "index.html"):
        path = _resolve_frontend_file(name)
        if path:
            return _serve_html_with_env(path)
    raise HTTPException(status_code=404, detail="Frontend entry point not found")

@app.get("/{full_path:path}", include_in_schema=False)
def serve_frontend_spa(full_path: str):
    """Отдаёт статические файлы из frontend/ и не перехватывает /api/* и системные маршруты."""
    if full_path.startswith("api/") or full_path in ("api", "ws", "docs", "redoc", "openapi.json"):
        raise HTTPException(status_code=404, detail="Not found")

    asset_path = _resolve_frontend_file(full_path)
    if asset_path:
        if asset_path.endswith(".html"):
            return _serve_html_with_env(asset_path)
        return FileResponse(asset_path)

    index_path = _resolve_frontend_file("index.html")
    if index_path:
        return _serve_html_with_env(index_path)
    raise HTTPException(status_code=404, detail="Frontend not found")


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port, reload=False)
