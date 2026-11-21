import { LatLng } from './geo.types';

export type ReportType = 'police' | 'accident' | 'road_hazard' | 'speed_trap' | 'custom';

export type ReportStatus = 'active' | 'expired' | 'rejected';

export interface Report {
  id: string;
  userId?: string;
  type: ReportType;
  title: string;
  description?: string;
  location: LatLng;
  confirmations: number; // Количество подтверждений "всё ещё здесь"
  dismissals: number;    // Количество отметок "уехали/нет"
  status: ReportStatus;
  createdAt: string;     // ISO timestamp
  expiresAt: string;     // ISO timestamp
  distanceMeters?: number; // Вычисляется динамически относительно текущей геопозиции пользователя
}

export interface CreateReportDto {
  type: ReportType;
  latitude: number;
  longitude: number;
  title?: string;
  description?: string;
}

export interface VerifyReportDto {
  reportId: string;
  isConfirmed: boolean; // true = подтвердить, false = опровергнуть
}

export interface RedZone {
  id: string;
  title: string;
  riskLevel: 1 | 2 | 3 | 4 | 5; // 1 - слабый, 5 - высокий
  type: 'permanent' | 'dynamic';
  coordinates: LatLng[]; // Полигон
  activeReportsCount: number;
  updatedAt: string;
}

