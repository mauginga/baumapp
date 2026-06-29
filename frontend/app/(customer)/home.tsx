import React from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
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
      title: 'Catálogo Multi-Marca',
      description: 'Repuestos para Toyota, VW, Ford, Chevrolet y más',
      color: '#2196F3',
      action: () => router.push('/(customer)/parts'),
    },
    {
      icon: 'add-circle',
      title: 'Solicitar Repuesto',
      description: 'Pedí cualquier repuesto y te contactamos',
      color: '#4CAF50',
      action: () => router.push('/(customer)/request'),
    },
  ];

  const topBrands = [
    { name: 'Toyota', icon: 'car-sport' },
    { name: 'Volkswagen', icon: 'car' },
    { name: 'Ford', icon: 'car-sport' },
    { name: 'Chevrolet', icon: 'car' },
    { name: 'Fiat', icon: 'car-sport' },
    { name: 'Peugeot', icon: 'car' },
    { name: 'Renault', icon: 'car-sport' },
    { name: 'Nissan', icon: 'car' },
  ];

  return (
    <SafeAreaView style={styles.safeArea}>
      <ScrollView style={styles.container}>
        <View style={styles.header}>
          <Text style={styles.greeting}>Hola, {user?.name}!</Text>
          <Text style={styles.subtitle}>BAUMA - Repuestos automotrices Argentina</Text>
        </View>

        <View style={styles.banner}>
          <Ionicons name="shield-checkmark" size={32} color="#CC0000" />
          <View style={styles.bannerContent}>
            <Text style={styles.bannerTitle}>Top 20 vehículos cubiertos</Text>
            <Text style={styles.bannerText}>Detectamos demanda diaria de todo el parque automotor</Text>
          </View>
        </View>

        <View style={styles.featuresGrid}>
          {features.map((feature, index) => (
            <TouchableOpacity key={index} style={styles.featureCard} onPress={feature.action}>
              <View style={[styles.featureIcon, { backgroundColor: feature.color }]}>
                <Ionicons name={feature.icon as any} size={28} color="#fff" />
              </View>
              <Text style={styles.featureTitle}>{feature.title}</Text>
              <Text style={styles.featureDescription}>{feature.description}</Text>
            </TouchableOpacity>
          ))}
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Marcas Disponibles</Text>
          <View style={styles.brandsGrid}>
            {topBrands.map((brand) => (
              <TouchableOpacity
                key={brand.name}
                style={styles.brandChip}
                onPress={() => router.push({ pathname: '/(customer)/parts', params: { brand: brand.name } })}
              >
                <Ionicons name={brand.icon as any} size={20} color="#CC0000" />
                <Text style={styles.brandText}>{brand.name}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Por qué elegirnos?</Text>
          <View style={styles.infoCard}>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={22} color="#4CAF50" />
              <Text style={styles.infoText}>Cobertura de todo el parque automotor</Text>
            </View>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={22} color="#4CAF50" />
              <Text style={styles.infoText}>Garantía de calidad</Text>
            </View>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={22} color="#4CAF50" />
              <Text style={styles.infoText}>Entrega rápida en Argentina</Text>
            </View>
            <View style={styles.infoItem}>
              <Ionicons name="checkmark-circle" size={22} color="#4CAF50" />
              <Text style={styles.infoText}>Asesoramiento experto</Text>
            </View>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: '#F5F5F5' },
  container: { flex: 1 },
  header: { backgroundColor: '#fff', padding: 24, borderBottomWidth: 1, borderBottomColor: '#E0E0E0' },
  greeting: { fontSize: 26, fontWeight: 'bold', color: '#333', marginBottom: 4 },
  subtitle: { fontSize: 13, color: '#666' },
  banner: {
    flexDirection: 'row',
    backgroundColor: '#FFE5E5',
    margin: 16,
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
    gap: 16,
  },
  bannerContent: { flex: 1 },
  bannerTitle: { fontSize: 16, fontWeight: 'bold', color: '#CC0000', marginBottom: 4 },
  bannerText: { fontSize: 12, color: '#666' },
  featuresGrid: { flexDirection: 'row', padding: 8, gap: 8 },
  featureCard: {
    flex: 1,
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
    width: 56,
    height: 56,
    borderRadius: 28,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 12,
  },
  featureTitle: { fontSize: 13, fontWeight: 'bold', color: '#333', textAlign: 'center', marginBottom: 6 },
  featureDescription: { fontSize: 11, color: '#666', textAlign: 'center', lineHeight: 16 },
  section: { padding: 16 },
  sectionTitle: { fontSize: 18, fontWeight: 'bold', color: '#333', marginBottom: 12 },
  brandsGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  brandChip: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    backgroundColor: '#fff',
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 20,
    borderWidth: 1,
    borderColor: '#FFE5E5',
  },
  brandText: { fontSize: 13, fontWeight: '600', color: '#333' },
  infoCard: { backgroundColor: '#fff', borderRadius: 12, padding: 20 },
  infoItem: { flexDirection: 'row', alignItems: 'center', gap: 12, marginBottom: 14 },
  infoText: { fontSize: 14, color: '#333', flex: 1 },
});
