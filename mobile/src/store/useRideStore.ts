import { create } from 'zustand';

export interface LocationPoint {
  latitude: number;
  longitude: number;
}

export interface HazardReport {
  id: string;
  type: 'police' | 'accident' | 'hazard';
  latitude: number;
  longitude: number;
  title: string;
  confirmations: number;
  distanceMeters?: number;
}

interface RideState {
  currentSpeed: number;
  maxSpeed: number;
  avgSpeed: number;
  distanceKm: number;
  tripSeconds: number;
  speedLimit: number;
  isRiding: boolean;
  currentCoords: LocationPoint | null;
  trackPath: LocationPoint[];
  reports: HazardReport[];
  activeProximityAlert: { report: HazardReport; distanceMeters: number } | null;

  // Actions
  updateSpeed: (speedKmh: number) => void;
  updateLocation: (coords: LocationPoint) => void;
  setSpeedLimit: (limit: number) => void;
  startRide: () => void;
  stopRide: () => void;
  addReport: (report: HazardReport) => void;
  setProximityAlert: (alert: { report: HazardReport; distanceMeters: number } | null) => void;
  incrementTripSecond: () => void;
  resetRide: () => void;
}

export const useRideStore = create<RideState>((set, get) => ({
  currentSpeed: 0,
  maxSpeed: 0,
  avgSpeed: 0,
  distanceKm: 0,
  tripSeconds: 0,
  speedLimit: 25,
  isRiding: false,
  currentCoords: null,
  trackPath: [],
  reports: [
    {
      id: 'demo_police_1',
      type: 'police',
      latitude: 43.582444,
      longitude: 7.126923,
      title: 'Police Nationale / Contrôle',
      confirmations: 3,
    }
  ],
  activeProximityAlert: null,

  updateSpeed: (speedKmh: number) => {
    const rounded = Math.round(speedKmh);
    const { maxSpeed, distanceKm, tripSeconds } = get();
    const newMax = Math.max(maxSpeed, rounded);
    const newAvg = tripSeconds > 0 && distanceKm > 0
      ? Number((distanceKm / (tripSeconds / 3600)).toFixed(1))
      : 0;

    set({
      currentSpeed: rounded,
      maxSpeed: newMax,
      avgSpeed: newAvg,
    });
  },

  updateLocation: (coords: LocationPoint) => {
    const { currentCoords, distanceKm, trackPath, reports } = get();
    let newDist = distanceKm;

    if (currentCoords) {
      const d = calculateDistanceMeters(
        currentCoords.latitude,
        currentCoords.longitude,
        coords.latitude,
        coords.longitude
      ) / 1000;
      if (d > 0.002 && d < 0.5) {
        newDist += d;
      }
    }

    // Проверка приближения к полиции
    let nearestAlert: { report: HazardReport; distanceMeters: number } | null = null;
    let minD = 99999;
    reports.forEach(r => {
      if (r.type === 'police') {
        const dist = calculateDistanceMeters(coords.latitude, coords.longitude, r.latitude, r.longitude);
        if (dist <= 250 && dist < minD) {
          minD = dist;
          nearestAlert = { report: r, distanceMeters: Math.round(dist) };
        }
      }
    });

    set({
      currentCoords: coords,
      distanceKm: Number(newDist.toFixed(2)),
      trackPath: [...trackPath, coords],
      activeProximityAlert: nearestAlert,
    });
  },

  setSpeedLimit: (limit: number) => set({ speedLimit: limit }),
  startRide: () => set({ isRiding: true }),
  stopRide: () => set({ isRiding: false, currentSpeed: 0 }),
  addReport: (report: HazardReport) => set(s => ({ reports: [...s.reports, report] })),
  setProximityAlert: (alert) => set({ activeProximityAlert: alert }),
  incrementTripSecond: () => set(s => ({ tripSeconds: s.tripSeconds + 1 })),
  resetRide: () => set({
    currentSpeed: 0,
    maxSpeed: 0,
    avgSpeed: 0,
    distanceKm: 0,
    tripSeconds: 0,
    trackPath: [],
    isRiding: false,
    activeProximityAlert: null,
  })
}));

function calculateDistanceMeters(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371e3;
  const phi1 = (lat1 * Math.PI) / 180;
  const phi2 = (lat2 * Math.PI) / 180;
  const deltaPhi = ((lat2 - lat1) * Math.PI) / 180;
  const deltaLambda = ((lon2 - lon1) * Math.PI) / 180;

  const a = Math.sin(deltaPhi / 2) ** 2 +
            Math.cos(phi1) * Math.cos(phi2) * (Math.sin(deltaLambda / 2) ** 2);
  const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  return R * c;
}

