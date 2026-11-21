import { Report, RedZone } from './report.types';
import { LatLng } from './geo.types';

export enum SocketEvents {
  // Клиент -> Сервер
  JOIN_GEO_ROOM = 'join_geo_room',         // Присоединиться к квадрату карты (geohash)
  LEAVE_GEO_ROOM = 'leave_geo_room',
  REPORT_INCIDENT = 'report_incident',     // Быстрая отправка метки через сокет

  // Сервер -> Клиент
  NEW_REPORT = 'new_report',               // Новая метка поблизости
  REPORT_UPDATED = 'report_updated',       // Метка подтверждена / отозвана
  REPORT_EXPIRED = 'report_expired',       // Метка снята (истекло время)
  RED_ZONE_ALERT = 'red_zone_alert',       // Пользователь вошел в зону риска
  PROXIMITY_ALERT = 'proximity_alert',     // Ближайший патруль/опасность в радиусе < 250м
}

export interface JoinGeoRoomPayload {
  geohash: string;
  currentLocation: LatLng;
}

export interface ProximityAlertPayload {
  report: Report;
  distanceMeters: number;
  message: string;
}

export interface RedZoneAlertPayload {
  zone: RedZone;
  message: string;
}

