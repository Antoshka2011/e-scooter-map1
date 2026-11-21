/**
 * Географические координаты и структуры области видимости
 */

export interface LatLng {
  latitude: number;
  longitude: number;
}

export interface Coordinates extends LatLng {
  altitude?: number | null;
  accuracy?: number | null;
  speed?: number | null; // в м/с от GPS
  heading?: number | null; // угол направления движения
}

export interface BoundingBox {
  minLat: number;
  minLng: number;
  maxLat: number;
  maxLng: number;
}

export interface GeoRadiusQuery {
  latitude: number;
  longitude: number;
  radiusMeters: number;
}

