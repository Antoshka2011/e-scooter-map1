import React from 'react';
import { View, StyleSheet, Text, TouchableOpacity } from 'react-native';
import MapView, { Marker, Polyline, Circle } from 'react-native-maps';
import { useRideStore } from '../store/useRideStore';
import { useLocationTracking } from '../hooks/useLocationTracking';
import { Speedometer } from '../components/Speedometer';
import { QuickAlertButton } from '../components/QuickAlertButton';

export const RideScreen: React.FC = () => {
  useLocationTracking();
  const {
    currentCoords,
    reports,
    trackPath,
    activeProximityAlert,
    isRiding,
    startRide,
    stopRide,
    setSpeedLimit,
    speedLimit,
  } = useRideStore();

  const initialRegion = {
    latitude: currentCoords?.latitude || 43.580418,
    longitude: currentCoords?.longitude || 7.125102,
    latitudeDelta: 0.008,
    longitudeDelta: 0.008,
  };

  return (
    <View style={styles.container}>
      {/* Спидометр */}
      <Speedometer />

      {/* Выбор лимита скорости */}
      <View style={styles.limitsRow}>
        <Text style={styles.limitLabel}>Лимит:</Text>
        {[15, 20, 25].map((val) => (
          <TouchableOpacity
            key={val}
            onPress={() => setSpeedLimit(val)}
            style={[styles.limitBtn, speedLimit === val && styles.limitBtnActive]}
          >
            <Text style={[styles.limitBtnText, speedLimit === val && styles.limitBtnTextActive]}>
              {val} км/ч
            </Text>
          </TouchableOpacity>
        ))}
      </View>

      {/* Верхний радар-алерт */}
      {activeProximityAlert && (
        <View style={styles.alertBanner}>
          <Text style={styles.alertIcon}>🚨</Text>
          <View>
            <Text style={styles.alertTitle}>ВНИМАНИЕ: ПАТРУЛЬ ПОЛИЦИИ!</Text>
            <Text style={styles.alertSubtitle}>
              Впереди в {activeProximityAlert.distanceMeters} м • Снизьте скорость
            </Text>
          </View>
        </View>
      )}

      {/* Карта */}
      <MapView
        style={styles.map}
        initialRegion={initialRegion}
        showsUserLocation
        showsMyLocationButton={false}
        customMapStyle={darkMapStyle}
      >
        {/* Трек движения */}
        {trackPath.length > 1 && (
          <Polyline
            coordinates={trackPath}
            strokeColor="#00d2ff"
            strokeWidth={4}
          />
        )}

        {/* Метки полиции и опасности: внешний радиус 45 м, внутренний 20 м */}
        {reports.map((report) => (
          <React.Fragment key={report.id}>
            {report.type === 'police' && (
              <>
                {/* Внешний розовый круг (радиус 45 м) */}
                <Circle
                  center={{ latitude: report.latitude, longitude: report.longitude }}
                  radius={45}
                  strokeColor="rgba(255, 34, 85, 0.85)"
                  strokeWidth={2}
                  fillColor="rgba(255, 34, 85, 0.15)"
                />
                {/* Внутренний розовый круг (радиус 20 м) */}
                <Circle
                  center={{ latitude: report.latitude, longitude: report.longitude }}
                  radius={20}
                  strokeColor="rgba(255, 34, 85, 0.95)"
                  strokeWidth={2.5}
                  fillColor="rgba(255, 34, 85, 0.35)"
                />
              </>
            )}
            <Marker
              coordinate={{ latitude: report.latitude, longitude: report.longitude }}
              title={report.title}
              description={report.type === 'police' ? "Зона контроля полиции (R 45м / R 20м)" : "Опасность на дороге"}
            >
              <View style={styles.markerBadge}>
                <Text style={styles.markerEmoji}>{report.type === 'police' ? '🚨' : '⚠️'}</Text>
              </View>
            </Marker>
          </React.Fragment>
        ))}
      </MapView>

      {/* Нижняя панель действий */}
      <View style={styles.bottomControls}>
        <View style={styles.auxRow}>
          <TouchableOpacity
            style={[styles.auxBtn, isRiding && styles.auxBtnStop]}
            onPress={isRiding ? stopRide : startRide}
          >
            <Text style={styles.auxBtnText}>{isRiding ? '⏹️ Стоп' : '▶️ Старт поездки'}</Text>
          </TouchableOpacity>
        </View>

        <QuickAlertButton />
      </View>
    </View>
  );
};

const darkMapStyle = [
  { elementType: 'geometry', stylers: [{ color: '#1d2c4d' }] },
  { elementType: 'labels.text.fill', stylers: [{ color: '#8ec3b9' }] },
  { featureType: 'road', elementType: 'geometry', stylers: [{ color: '#304a7d' }] },
  { featureType: 'water', elementType: 'geometry', stylers: [{ color: '#0e1626' }] },
];

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0a0d14',
  },
  limitsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    backgroundColor: 'rgba(16, 22, 36, 0.95)',
    paddingBottom: 10,
  },
  limitLabel: {
    color: '#8a99b5',
    fontSize: 12,
    fontWeight: '600',
  },
  limitBtn: {
    paddingVertical: 4,
    paddingHorizontal: 10,
    borderRadius: 10,
    backgroundColor: 'rgba(255, 255, 255, 0.08)',
  },
  limitBtnActive: {
    backgroundColor: 'rgba(0, 210, 255, 0.25)',
    borderWidth: 1,
    borderColor: '#00d2ff',
  },
  limitBtnText: {
    color: '#8a99b5',
    fontSize: 12,
    fontWeight: '700',
  },
  limitBtnTextActive: {
    color: '#00d2ff',
  },
  map: {
    flex: 1,
  },
  alertBanner: {
    position: 'absolute',
    top: 130,
    left: 16,
    right: 16,
    backgroundColor: 'rgba(255, 51, 102, 0.95)',
    borderRadius: 16,
    padding: 14,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    zIndex: 100,
    shadowColor: '#ff3366',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.6,
    shadowRadius: 12,
    elevation: 10,
  },
  alertIcon: {
    fontSize: 26,
  },
  alertTitle: {
    color: '#fff',
    fontWeight: '900',
    fontSize: 13,
    letterSpacing: 0.5,
  },
  alertSubtitle: {
    color: '#fff',
    fontSize: 12,
    opacity: 0.9,
  },
  markerBadge: {
    backgroundColor: '#141c2e',
    borderWidth: 2,
    borderColor: '#ff3366',
    borderRadius: 20,
    width: 36,
    height: 36,
    alignItems: 'center',
    justifyContent: 'center',
  },
  markerEmoji: {
    fontSize: 18,
  },
  bottomControls: {
    position: 'absolute',
    bottom: 24,
    left: 16,
    right: 16,
    gap: 10,
  },
  auxRow: {
    flexDirection: 'row',
    justifyContent: 'center',
  },
  auxBtn: {
    backgroundColor: 'rgba(16, 22, 36, 0.92)',
    paddingVertical: 10,
    paddingHorizontal: 20,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.15)',
  },
  auxBtnStop: {
    backgroundColor: 'rgba(255, 51, 102, 0.3)',
    borderColor: '#ff3366',
  },
  auxBtnText: {
    color: '#f0f4fc',
    fontSize: 13,
    fontWeight: '700',
  },
});

