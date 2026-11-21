import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import { useRideStore } from '../store/useRideStore';

export const Speedometer: React.FC = () => {
  const { currentSpeed, speedLimit, maxSpeed, avgSpeed, distanceKm, tripSeconds } = useRideStore();

  const isDanger = currentSpeed > speedLimit;
  const isWarning = currentSpeed >= speedLimit - 4 && !isDanger;

  const speedColor = isDanger ? '#ff3366' : isWarning ? '#ffb703' : '#00ff88';

  const formatTime = (secs: number) => {
    const m = String(Math.floor(secs / 60)).padStart(2, '0');
    const s = String(secs % 60).padStart(2, '0');
    return `${m}:${s}`;
  };

  return (
    <View style={styles.container}>
      <View style={styles.speedRow}>
        <Text style={[styles.speedText, { color: speedColor }]}>{currentSpeed}</Text>
        <Text style={styles.unitText}>КМ/Ч</Text>
      </View>

      <View style={[styles.limitBadge, isDanger && styles.limitBadgeDanger]}>
        <Text style={[styles.limitBadgeText, isDanger && { color: '#ff3366' }]}>
          {isDanger ? '⚠️ ПРЕВЫШЕНИЕ!' : `Лимит: ${speedLimit} км/ч • В норме`}
        </Text>
      </View>

      <View style={styles.statsRow}>
        <View style={styles.statItem}>
          <Text style={styles.statValue}>{maxSpeed.toFixed(1)}</Text>
          <Text style={styles.statLabel}>МАКС. КМ/Ч</Text>
        </View>
        <View style={styles.statItem}>
          <Text style={styles.statValue}>{avgSpeed.toFixed(1)}</Text>
          <Text style={styles.statLabel}>СРЕД. КМ/Ч</Text>
        </View>
        <View style={styles.statItem}>
          <Text style={styles.statValue}>{distanceKm.toFixed(2)}</Text>
          <Text style={styles.statLabel}>ДИСТАНЦИЯ</Text>
        </View>
        <View style={styles.statItem}>
          <Text style={styles.statValue}>{formatTime(tripSeconds)}</Text>
          <Text style={styles.statLabel}>ВРЕМЯ</Text>
        </View>
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    backgroundColor: 'rgba(16, 22, 36, 0.95)',
    paddingVertical: 14,
    paddingHorizontal: 20,
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(255, 255, 255, 0.1)',
    alignItems: 'center',
  },
  speedRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    gap: 8,
  },
  speedText: {
    fontSize: 64,
    fontWeight: '900',
    fontVariant: ['tabular-nums'],
    letterSpacing: -1,
  },
  unitText: {
    fontSize: 16,
    fontWeight: '700',
    color: '#8a99b5',
  },
  limitBadge: {
    backgroundColor: 'rgba(255, 255, 255, 0.08)',
    paddingVertical: 4,
    paddingHorizontal: 12,
    borderRadius: 14,
    marginTop: 4,
  },
  limitBadgeDanger: {
    backgroundColor: 'rgba(255, 51, 102, 0.25)',
    borderWidth: 1,
    borderColor: '#ff3366',
  },
  limitBadgeText: {
    fontSize: 12,
    fontWeight: '700',
    color: '#f0f4fc',
  },
  statsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    width: '100%',
    marginTop: 12,
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.08)',
  },
  statItem: {
    alignItems: 'center',
  },
  statValue: {
    fontSize: 15,
    fontWeight: '700',
    color: '#f0f4fc',
  },
  statLabel: {
    fontSize: 10,
    color: '#8a99b5',
    marginTop: 2,
    fontWeight: '600',
  },
});

