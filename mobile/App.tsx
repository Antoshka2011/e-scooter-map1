import React from 'react';
import { SafeAreaView, StatusBar, StyleSheet } from 'react-native';
import { RideScreen } from './src/screens/RideScreen';

export default function App() {
  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="light-content" backgroundColor="#0a0d14" />
      <RideScreen />
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0a0d14',
  },
});

