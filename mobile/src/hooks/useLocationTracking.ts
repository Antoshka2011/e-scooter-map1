import { useEffect, useRef } from 'react';
import * as Location from 'expo-location';
import * as Speech from 'expo-speech';
import * as Haptics from 'expo-haptics';
import { useRideStore } from '../store/useRideStore';

export function useLocationTracking() {
  const { isRiding, speedLimit, updateSpeed, updateLocation, incrementTripSecond } = useRideStore();
  const locationSubRef = useRef<Location.LocationSubscription | null>(null);
  const timerRef = useRef<NodeJS.Timeout | null>(null);
  const lastSpokenWarningRef = useRef<number>(0);

  useEffect(() => {
    let isMounted = true;

    async function startTracking() {
      const { status } = await Location.requestForegroundPermissionsAsync();
      if (status !== 'granted') {
        console.warn('Доступ к геолокации не предоставлен');
        return;
      }

      // Запуск таймера поездки
      if (!timerRef.current) {
        timerRef.current = setInterval(() => {
          incrementTripSecond();
        }, 1000);
      }

      // Непрерывный GPS-трекинг высокой точности
      locationSubRef.current = await Location.watchPositionAsync(
        {
          accuracy: Location.Accuracy.BestForNavigation,
          timeInterval: 800,
          distanceInterval: 1,
        },
        (loc) => {
          if (!isMounted) return;

          const lat = loc.coords.latitude;
          const lng = loc.coords.longitude;
          // Скорость из GPS (м/с -> км/ч)
          const speedKmh = loc.coords.speed ? Math.max(0, loc.coords.speed * 3.6) : 0;

          updateLocation({ latitude: lat, longitude: lng });
          updateSpeed(speedKmh);

          // Предупреждение о превышении скорости
          if (speedKmh > speedLimit) {
            triggerSpeedWarning(speedLimit);
          }
        }
      );
    }

    if (isRiding) {
      startTracking();
    } else {
      if (locationSubRef.current) {
        locationSubRef.current.remove();
        locationSubRef.current = null;
      }
      if (timerRef.current) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }

    return () => {
      isMounted = false;
      if (locationSubRef.current) locationSubRef.current.remove();
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [isRiding, speedLimit]);

  function triggerSpeedWarning(limit: number) {
    const now = Date.now();
    if (now - lastSpokenWarningRef.current > 7000) {
      lastSpokenWarningRef.current = now;
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Warning);
      Speech.speak(`Снизьте скорость! Лимит ${limit}`, { language: 'ru-RU', rate: 1.05 });
    }
  }
}

