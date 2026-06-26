import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
} from 'react-native';
import { useRouter } from 'expo-router';
import { useAuth } from '../../src/contexts/AuthContext';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';

export default function Home() {
  const { user } = useAuth();
  const router = useRouter();

  const features = [
    {
      icon: 'construct',
      title: 'Catálogo de Repuestos',
      description: 'Explora nuestro catálogo completo de repuestos genuinos Toyota',
      color: '#2196F3',
      action: () => router.push('/(customer)/parts'),
    },
    {
      icon: 'add-circle',
      title: 'Solicitar Repuesto',
      description: 'No encuentras lo que buscas? Solicítalo y te contactaremos',
      color: '#4CAF50',
      action: () => router.push('/(customer)/request'),
    },
    {
      icon: 'car',
      title: 'Hilux 2011-2015',
      description: 'Repuestos para modelos anteriores',
      color: '#FF9800',
      action: () => router.push({ pathname: '/(customer)/parts', params: { model: '2011-2015' } }),
    },
    {
      icon: 'car-sport',
      title: 'Hilux 2016+',
      description: 'Repuestos para modelos más recientes',
      color: '#9C27B0',
      action: () => router.push({ pathname: '/(customer)/parts', params: { model: '2016-present' } }),
    },
  ];

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.greeting}>Hola, {user?.name}!</Text>
          <Text style={styles.subtitle}>
            Bienvenido a BAUMA Repuestos Toyota Hilux
          </Text>
        </View>

        <View style={styles.banner}>
          <Ionicons name="shield-checkmark" size={32} color="#CC0000" />
          <View style={styles.bannerContent}>
            <Text style={styles.bannerTitle}>Repuestos Genuinos Toyota</Text>
            <Text style={styles.bannerText}>
              Garantía de calidad y compatibilidad perfecta
            </Text>
          </View>
        </View>

        <View style={styles.featuresGrid}>
          {features.map((feature, index) => (
            <TouchableOpacity
              key={index}
              style={styles.featureCard}
              onPress={feature.action}
            >
              <View
                style={[styles.featureIcon, { backgroundColor: feature.color }]}
              >
                <Ionicons name={feature.icon as any} size={32} color="#fff" />
              </View>
              <Text style={styles.featureTitle}>{feature.title}</Text>
              <Text style={styles.featureDescription}>
                {feature.description}
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        <View style={styles.infoSection}>
          <Text style={styles.sectionTitle}>Por qué elegirnos?</Text>
          
          <View style={styles.infoCard}>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={24} color="#4CAF50" />
              <Text style={styles.infoText}>Repuestos genuinos Toyota</Text>
            </View>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={24} color="#4CAF50" />
              <Text style={styles.infoText}>Garantía de calidad</Text>
            </View>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={24} color="#4CAF50" />
              <Text style={styles.infoText}>Entrega rápida</Text>
            </View>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={24} color="#4CAF50" />
              <Text style={styles.infoText}>Asesoramiento experto</Text>
            </View>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  container: {
    flex: 1,
  },
  header: {
    backgroundColor: '#fff',
    padding: 24,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  greeting: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 4,
  },
  subtitle: {
    fontSize: 14,
    color: '#666',
  },
  banner: {
    flexDirection: 'row',
    backgroundColor: '#FFE5E5',
    margin: 16,
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
    gap: 16,
  },
  bannerContent: {
    flex: 1,
  },
  bannerTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#CC0000',
    marginBottom: 4,
  },
  bannerText: {
    fontSize: 13,
    color: '#666',
  },
  featuresGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    padding: 8,
    gap: 8,
  },
  featureCard: {
    flex: 1,
    minWidth: '45%',
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 20,
    margin: 8,
    alignItems: 'center',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  featureIcon: {
    width: 64,
    height: 64,
    borderRadius: 32,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 12,
  },
  featureTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#333',
    textAlign: 'center',
    marginBottom: 8,
  },
  featureDescription: {
    fontSize: 12,
    color: '#666',
    textAlign: 'center',
    lineHeight: 16,
  },
  infoSection: {
    padding: 16,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 16,
  },
  infoCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 20,
  },
  infoItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    marginBottom: 16,
  },
  infoText: {
    fontSize: 15,
    color: '#333',
  },
});
