import sqlite3
import os
import hashlib
import secrets
import uuid
import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List

BASE_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_DIR = os.path.join(BASE_BACKEND_DIR, "data")


def get_data_dir() -> str:
    """Возвращает путь к директории данных из DATA_DIR (по умолчанию backend/data) и создаёт её при необходимости."""
    data_dir = os.environ.get("DATA_DIR", "").strip()
    if not data_dir:
        data_dir = DEFAULT_DATA_DIR
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_db_path() -> str:
    """Возвращает путь к файлу базы данных SQLite внутри DATA_DIR."""
    custom_db_path = os.environ.get("DATABASE_PATH", "").strip()
    if custom_db_path:
        db_dir = os.path.dirname(os.path.abspath(custom_db_path))
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)
        return custom_db_path
    return os.path.join(get_data_dir(), "rideradar.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    """Инициализация базы данных SQLite с таблицами пользователей, сессий и меток"""
    get_db_path()
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            name TEXT NOT NULL,
            scooter_model TEXT DEFAULT '',
            reputation_score INTEGER DEFAULT 10,
            created_at TEXT NOT NULL,
            last_login_at TEXT,
            is_active INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS reports (
            id TEXT PRIMARY KEY,
            user_id TEXT,
            type TEXT NOT NULL,
            lat REAL NOT NULL,
            lng REAL NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            confirmations INTEGER DEFAULT 1,
            dismissals INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        );

        CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
        CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token);
        CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id);
        CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status);
        """)

# --- ХЭШИРОВАНИЕ ПАРОЛЕЙ (PBKDF2-HMAC-SHA256) ---

def hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    """Генерация криптографически стойкого хэша с солью"""
    if not salt:
        salt = secrets.token_hex(16)
    pw_hash = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    ).hex()
    return pw_hash, salt

def verify_password(password: str, stored_hash: str, salt: str) -> bool:
    """Безопасная проверка пароля с защитой от тайминг-атак"""
    test_hash, _ = hash_password(password, salt)
    return secrets.compare_digest(test_hash, stored_hash)

def is_valid_email(email: str) -> bool:
    """Проверка валидности формата email"""
    pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return bool(re.match(pattern, email.strip()))

# --- ОПЕРАЦИИ С ПОЛЬЗОВАТЕЛЯМИ ---

def create_user(email: str, password: str, name: str, scooter_model: Optional[str] = "") -> Dict[str, Any]:
    """Создание нового пользователя в базе данных"""
    email_clean = email.strip().lower()
    name_clean = name.strip()
    scooter_clean = (scooter_model or "").strip()

    if not is_valid_email(email_clean):
        raise ValueError("Некорректный формат адреса электронной почты")

    if len(password) < 6:
        raise ValueError("Пароль должен содержать не менее 6 символов")

    if not name_clean:
        raise ValueError("Укажите имя или позывной райдера")

    pw_hash, salt = hash_password(password)
    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    now_str = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE email = ?", (email_clean,))
        if cursor.fetchone():
            raise ValueError("Пользователь с таким email уже зарегистрирован")

        cursor.execute("""
            INSERT INTO users (id, email, password_hash, salt, name, scooter_model, reputation_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 10, ?)
        """, (user_id, email_clean, pw_hash, salt, name_clean, scooter_clean, now_str))
        conn.commit()

    return {
        "id": user_id,
        "email": email_clean,
        "name": name_clean,
        "scooter_model": scooter_clean,
        "reputation_score": 10,
        "created_at": now_str
    }

def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    """Аутентификация пользователя по email и паролю"""
    email_clean = email.strip().lower()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, email, password_hash, salt, name, scooter_model, reputation_score, created_at, is_active
            FROM users WHERE email = ?
        """, (email_clean,))
        row = cursor.fetchone()

        if not row:
            return None

        if not row["is_active"]:
            raise ValueError("Аккаунт заблокирован")

        if not verify_password(password, row["password_hash"], row["salt"]):
            return None

        now_str = datetime.now(timezone.utc).isoformat()
        cursor.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (now_str, row["id"]))
        conn.commit()

        return {
            "id": row["id"],
            "email": row["email"],
            "name": row["name"],
            "scooter_model": row["scooter_model"],
            "reputation_score": row["reputation_score"],
            "created_at": row["created_at"],
            "last_login_at": now_str
        }

def create_session(user_id: str, days_valid: int = 30) -> str:
    """Создание сессионного токена"""
    token = f"rr_tok_{secrets.token_hex(24)}"
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(days=days_valid)).isoformat()
    now_str = now.isoformat()

    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO sessions (token, user_id, created_at, expires_at)
            VALUES (?, ?, ?, ?)
        """, (token, user_id, now_str, expires_at))
        conn.commit()

    return token

def get_user_by_token(token: str) -> Optional[Dict[str, Any]]:
    """Получение данных пользователя по токену сессии"""
    if not token:
        return None

    now_str = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.id, u.email, u.name, u.scooter_model, u.reputation_score, u.created_at, u.last_login_at
            FROM sessions s
            JOIN users u ON s.user_id = u.id
            WHERE s.token = ? AND s.expires_at > ? AND u.is_active = 1
        """, (token, now_str))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None

def delete_session(token: str) -> bool:
    """Удаление сессионного токена при выходе"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()
        return cursor.rowcount > 0

def list_users(limit: int = 50) -> List[Dict[str, Any]]:
    """Список зарегистрированных пользователей (без паролей и солей)"""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, email, name, scooter_model, reputation_score, created_at, last_login_at
            FROM users
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))
        return [dict(r) for r in cursor.fetchall()]

def get_db_stats() -> Dict[str, Any]:
    """Статистика БД: количество пользователей, сессий, размер файла"""
    db_path = get_db_path()
    db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
    with get_connection() as conn:
        cursor = conn.cursor()
        user_count = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        session_count = cursor.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        report_count = cursor.execute("SELECT COUNT(*) FROM reports").fetchone()[0]

    return {
        "status": "connected",
        "database_file": os.path.basename(db_path),
        "database_size_bytes": db_size,
        "users_count": user_count,
        "active_sessions": session_count,
        "saved_reports": report_count
    }

