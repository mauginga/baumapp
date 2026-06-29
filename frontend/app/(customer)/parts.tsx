import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
  ScrollView,
} from 'react-native';
import { partsAPI } from '../../src/services/api';
import api from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams } from 'expo-router';

interface Part {
  id: string;
  name: string;
  part_number: string;
  description: string;
  vehicle_make: string;
  vehicle_model: string;
  compatible_years: string[];
  vehicle_category: string;
  price: number;
  in_stock: boolean;
  image_base64?: string;
}

export default function Parts() {
  const params = useLocalSearchParams();
  const [parts, setParts] = useState<Part[]>([]);
  const [brands, setBrands] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedBrand, setSelectedBrand] = useState<string>(
    (params.brand as string) || 'all'
  );

  const loadBrands = useCallback(async () => {
    try {
      const res = await api.get('/vehicles/brands');
      setBrands(res.data.brands || []);
    } catch {}
  }, []);

  const loadParts = useCallback(async () => {
    try {
      const queryParams: any = {};
      if (selectedBrand !== 'all') queryParams.vehicle_make = selectedBrand;
      const response = await partsAPI.getAll(queryParams);
      setParts(response.data);
    } catch (error) {
      console.error('Error loading parts:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [selectedBrand]);

  useEffect(() => {
    loadBrands();
  }, [loadBrands]);

  useEffect(() => {
    loadParts();
  }, [loadParts]);

  const onRefresh = () => {
    setRefreshing(true);
    loadParts();
  };

  const renderPart = ({ item }: { item: Part }) => (
    <View style={styles.card}>
      <View style={styles.cardContent}>
        <View style={styles.header}>
          <View style={{ flex: 1 }}>
            <Text style={styles.partName}>{item.name}</Text>
            <View style={styles.vehicleRow}>
              <Ionicons name="car-sport" size={14} color="#CC0000" />
              <Text style={styles.vehicleText}>{item.vehicle_make} {item.vehicle_model}</Text>
            </View>
          </View>
          {item.in_stock ? (
            <View style={styles.stockBadge}>
              <Ionicons name="checkmark-circle" size={14} color="#4CAF50" />
              <Text style={styles.stockText}>Stock</Text>
            </View>
          ) : (
            <View style={[styles.stockBadge, { backgroundColor: '#FFE5E5' }]}>
              <Ionicons name="close-circle" size={14} color="#F44336" />
              <Text style={[styles.stockText, { color: '#F44336' }]}>Agotado</Text>
            </View>
          )}
        </View>

        <Text style={styles.partNumber}>P/N: {item.part_number}</Text>
        <Text style={styles.description}>{item.description}</Text>

        {item.compatible_years && item.compatible_years.length > 0 && (
          <Text style={styles.yearsText}>
            📅 Años: {item.compatible_years[0]}-{item.compatible_years[item.compatible_years.length - 1]}
          </Text>
        )}

        <View style={styles.footer}>
          <Text style={styles.price}>${item.price.toLocaleString('es-AR')}</Text>
          <TouchableOpacity style={styles.contactButton} testID={`contact-part-${item.id}`}>
            <Ionicons name="logo-whatsapp" size={16} color="#fff" />
            <Text style={styles.contactButtonText}>Consultar</Text>
          </TouchableOpacity>
        </View>
      </View>
    </View>
  );

  if (loading) {
    return (
      <View style={styles.centerContainer}>
        <ActivityIndicator size="large" color="#CC0000" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      {/* Brand Filter */}
      <View style={styles.filterContainer}>
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipRow}>
          <TouchableOpacity
            style={[styles.chip, selectedBrand === 'all' && styles.chipActive]}
            onPress={() => setSelectedBrand('all')}
          >
            <Text style={[styles.chipText, selectedBrand === 'all' && styles.chipTextActive]}>Todas</Text>
          </TouchableOpacity>
          {brands.map((brand) => (
            <TouchableOpacity
              key={brand}
              style={[styles.chip, selectedBrand === brand && styles.chipActive]}
              onPress={() => setSelectedBrand(brand)}
              testID={`parts-brand-${brand}`}
            >
              <Text style={[styles.chipText, selectedBrand === brand && styles.chipTextActive]}>
                {brand}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      </View>

      <FlatList
        data={parts}
        renderItem={renderPart}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={['#CC0000']} />}
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="construct" size={64} color="#CCC" />
            <Text style={styles.emptyText}>Sin repuestos disponibles</Text>
            <Text style={styles.emptySubtext}>Probá otra marca o solicitá un repuesto</Text>
          </View>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F5F5F5' },
  centerContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#F5F5F5' },
  filterContainer: { backgroundColor: '#fff', borderBottomWidth: 1, borderBottomColor: '#E0E0E0', paddingVertical: 12 },
  chipRow: { gap: 6, paddingHorizontal: 16, height: 36, alignItems: 'center' },
  chip: {
    height: 32,
    paddingHorizontal: 14,
    borderRadius: 16,
    backgroundColor: '#F5F5F5',
    borderWidth: 1,
    borderColor: '#E0E0E0',
    flexShrink: 0,
    justifyContent: 'center',
  },
  chipActive: { backgroundColor: '#CC0000', borderColor: '#CC0000' },
  chipText: { fontSize: 12, color: '#666', fontWeight: '600' },
  chipTextActive: { color: '#fff' },
  listContent: { padding: 12 },
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    marginBottom: 12,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.08,
    shadowRadius: 3,
    elevation: 2,
  },
  cardContent: { padding: 14 },
  header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 6 },
  partName: { fontSize: 15, fontWeight: 'bold', color: '#333', marginBottom: 4 },
  vehicleRow: { flexDirection: 'row', alignItems: 'center', gap: 4 },
  vehicleText: { fontSize: 12, color: '#CC0000', fontWeight: '600' },
  stockBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 3,
    backgroundColor: '#E8F5E9',
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 10,
  },
  stockText: { fontSize: 10, fontWeight: '600', color: '#4CAF50' },
  partNumber: { fontSize: 11, color: '#999', marginBottom: 6 },
  description: { fontSize: 13, color: '#666', lineHeight: 18, marginBottom: 6 },
  yearsText: { fontSize: 11, color: '#999', marginBottom: 12 },
  footer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 10,
    borderTopWidth: 1,
    borderTopColor: '#F0F0F0',
  },
  price: { fontSize: 20, fontWeight: 'bold', color: '#CC0000' },
  contactButton: {
    flexDirection: 'row',
    backgroundColor: '#25D366',
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 8,
    alignItems: 'center',
    gap: 5,
  },
  contactButtonText: { color: '#fff', fontSize: 13, fontWeight: '600' },
  emptyContainer: { alignItems: 'center', paddingVertical: 64 },
  emptyText: { fontSize: 18, fontWeight: '600', color: '#999', marginTop: 16 },
  emptySubtext: { fontSize: 13, color: '#999', marginTop: 8, textAlign: 'center' },
});
