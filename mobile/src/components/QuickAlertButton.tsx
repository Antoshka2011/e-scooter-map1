import React from 'react';
import { TouchableOpacity, Text, StyleSheet } from 'react-native';
import * as Haptics from 'expo-haptics';
import * as Speech from 'expo-speech';
import { useRideStore } from '../store/useRideStore';

export const QuickAlertButton: React.FC = () => {
  const { currentCoords, addReport } = useRideStore();

  const handlePress = async () => {
    // Сильный тактильный отклик для райдера
    await Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Heavy);
    Speech.speak('Метка полиции установлена', { language: 'ru-RU' });

    if (currentCoords) {
      addReport({
        id: 'rep_' + Date.now(),
        type: 'police',
        latitude: currentCoords.latitude,
        longitude: currentCoords.longitude,
        title: 'Патруль полиции',
        confirmations: 1,
      });
    }
  };

  return (
    <TouchableOpacity
      activeOpacity={0.8}
      onPress={handlePress}
      style={styles.button}
    >
      <Text style={styles.icon}>🚨</Text>
      <Text style={styles.text}>ПОЛИЦИЯ ЗДЕСЬ (1 КЛИК)</Text>
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  button: {
    backgroundColor: '#ff3366',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 10,
    paddingVertical: 16,
    paddingHorizontal: 24,
    borderRadius: 20,
    shadowColor: '#ff3366',
    shadowOffset: { width: 0, height: 6 },
    shadowOpacity: 0.5,
    shadowRadius: 12,
    elevation: 8,
  },
  icon: {
    fontSize: 22,
  },
  text: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
});

