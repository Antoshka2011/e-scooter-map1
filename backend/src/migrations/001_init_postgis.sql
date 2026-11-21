-- Инициализация расширения PostGIS для геопространственных операций
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- Таблица пользователей / райдеров
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    device_id VARCHAR(128) UNIQUE NOT NULL,
    reputation_score INT DEFAULT 10,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Таблица меток (полиция, аварии, дорожные опасности)
CREATE TABLE IF NOT EXISTS reports (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    type VARCHAR(32) NOT NULL, -- 'police', 'accident', 'road_hazard', 'speed_trap'
    title VARCHAR(128) NOT NULL,
    description TEXT,
    location GEOMETRY(Point, 4326) NOT NULL,
    confirmations INT DEFAULT 1,
    dismissals INT DEFAULT 0,
    status VARCHAR(32) DEFAULT 'active', -- 'active', 'expired', 'dismissed'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL
);

-- Пространственный индекс для мгновенного поиска меток в радиусе N метров (ST_DWithin)
CREATE INDEX IF NOT EXISTS idx_reports_location ON reports USING GIST(location);
CREATE INDEX IF NOT EXISTS idx_reports_status ON reports(status);

-- Таблица красных зон повышенного риска
CREATE TABLE IF NOT EXISTS red_zones (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(128) NOT NULL,
    risk_level INT CHECK (risk_level BETWEEN 1 AND 5),
    zone_type VARCHAR(32) DEFAULT 'dynamic', -- 'dynamic', 'permanent'
    polygon GEOMETRY(Polygon, 4326) NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_red_zones_polygon ON red_zones USING GIST(polygon);

-- Таблица сохраненных поездок
CREATE TABLE IF NOT EXISTS rides (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    distance_km NUMERIC(6, 2) NOT NULL,
    max_speed_kmh NUMERIC(5, 1) NOT NULL,
    avg_speed_kmh NUMERIC(5, 1) NOT NULL,
    duration_seconds INT NOT NULL,
    track_path GEOMETRY(LineString, 4326),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

