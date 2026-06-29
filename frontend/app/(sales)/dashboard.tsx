import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  FlatList,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
  Alert,
  ScrollView,
  Linking,
  Platform,
} from 'react-native';
import { opportunitiesAPI, dashboardAPI, scrapingAPI, exportAPI } from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';
import api from '../../src/services/api';

interface Opportunity {
  id: string;
  title: string;
  description: string;
  source: string;
  url?: string;
  part_name: string;
  vehicle_make: string;
  vehicle_model: string;
  vehicle_year?: string;
  vehicle_category: string;
  demand_score: number;
  status: string;
  created_at: string;
  location?: string;
  price_mentioned?: number;
}

interface Stats {
  total_opportunities: number;
  new_opportunities: number;
  contacted: number;
  converted: number;
  by_make: Array<{ make: string; count: number }>;
}

const SOURCES = [
  { key: 'all', label: 'Todos' },
  { key: 'mercadolibre', label: 'ML' },
  { key: 'google_trends', label: 'G.Trends' },
  { key: 'forum', label: 'Foros' },
];

export default function Dashboard() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [brands, setBrands] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [selectedBrand, setSelectedBrand] = useState<string>('all');
  const [selectedSource, setSelectedSource] = useState<string>('all');
  const [triggering, setTriggering] = useState(false);

  const loadBrands = useCallback(async () => {
    try {
      const res = await api.get('/vehicles/brands');
      setBrands(res.data.brands || []);
    } catch (e) {
      console.error('Error loading brands:', e);
    }
  }, []);

  const loadData = useCallback(async () => {
    try {
      const params: any = {};
      if (selectedBrand !== 'all') params.vehicle_make = selectedBrand;
      if (selectedSource !== 'all') params.source = selectedSource;
      
      const [oppsRes, statsRes] = await Promise.all([
        opportunitiesAPI.getAll(params),
        dashboardAPI.getStats(),
      ]);
      setOpportunities(oppsRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [selectedBrand, selectedSource]);

  useEffect(() => {
    loadBrands();
  }, [loadBrands]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  const handleTrigger = async () => {
    setTriggering(true);
    try {
      await scrapingAPI.trigger();
      Alert.alert('✅ Iniciado', 'El rastreo está corriendo en segundo plano. Tomará unos minutos.');
      setTimeout(() => loadData(), 3000);
    } catch {
      Alert.alert('Error', 'No se pudo iniciar el rastreo');
    } finally {
      setTriggering(false);
    }
  };

  const handleExport = async () => {
    const params: any = {};
    if (selectedBrand !== 'all') params.vehicle_make = selectedBrand;
    if (selectedSource !== 'all') params.source = selectedSource;
    const url = exportAPI.opportunitiesCSV(params);
    try {
      const supported = await Linking.canOpenURL(url);
      if (supported) {
        await Linking.openURL(url);
      } else {
        Alert.alert('Export URL', url);
      }
    } catch {
      Alert.alert('Export URL', url);
    }
  };

  const openOpportunity = async (item: Opportunity) => {
    if (item.url) {
      try {
        await Linking.openURL(item.url);
      } catch {
        Alert.alert('URL', item.url);
      }
    }
  };

  const getSourceColor = (source: string) => {
    const colors: any = {
      mercadolibre: '#FFE600',
      google_trends: '#4285F4',
      forum: '#9C27B0',
    };
    return colors[source] || '#999';
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return '#4CAF50';
    if (score >= 60) return '#FF9800';
    return '#F44336';
  };

  const renderOpportunity = ({ item }: { item: Opportunity }) => (
    <TouchableOpacity style={styles.card} onPress={() => openOpportunity(item)} activeOpacity={0.7}>
      <View style={styles.cardHeader}>
        <View style={[styles.sourceTag, { backgroundColor: getSourceColor(item.source) + '20', borderLeftColor: getSourceColor(item.source) }]}>
          <Text style={styles.sourceTagText}>{item.source}</Text>
        </View>
        <View style={[styles.scoreBadge, { backgroundColor: getScoreColor(item.demand_score) }]}>
          <Text style={styles.scoreText}>{item.demand_score}</Text>
        </View>
      </View>

      <Text style={styles.cardTitle} numberOfLines={2}>{item.title}</Text>
      
      <View style={styles.vehicleInfo}>
        <Ionicons name="car-sport" size={14} color="#CC0000" />
        <Text style={styles.vehicleText}>
          {item.vehicle_make} {item.vehicle_model}
          {item.vehicle_year ? ` (${item.vehicle_year})` : ''}
        </Text>
      </View>

      <Text style={styles.partName}>🔧 {item.part_name}</Text>

      <View style={styles.cardFooter}>
        {item.location && (
          <View style={styles.metaRow}>
            <Ionicons name="location" size={12} color="#999" />
            <Text style={styles.metaText}>{item.location}</Text>
          </View>
        )}
        {item.price_mentioned ? (
          <View style={styles.metaRow}>
            <Ionicons name="cash" size={12} color="#4CAF50" />
            <Text style={[styles.metaText, { color: '#4CAF50', fontWeight: 'bold' }]}>
              ${item.price_mentioned.toLocaleString('es-AR')}
            </Text>
          </View>
        ) : null}
        <View style={[styles.statusPill, item.status === 'new' && styles.statusNew]}>
          <Text style={[styles.statusText, item.status === 'new' && styles.statusNewText]}>
            {item.status === 'new' ? 'Nueva' : item.status === 'contacted' ? 'Contactada' : 'Convertida'}
          </Text>
        </View>
      </View>
    </TouchableOpacity>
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
      {/* Stats */}
      {stats && (
        <View style={styles.statsContainer}>
          <View style={styles.statBox}>
            <Text style={styles.statNumber}>{stats.total_opportunities}</Text>
            <Text style={styles.statLabel}>Total</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statNumber, { color: '#4CAF50' }]}>{stats.new_opportunities}</Text>
            <Text style={styles.statLabel}>Nuevas</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statNumber, { color: '#FF9800' }]}>{stats.contacted}</Text>
            <Text style={styles.statLabel}>Contactadas</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statNumber, { color: '#2196F3' }]}>{stats.converted}</Text>
            <Text style={styles.statLabel}>Convertidas</Text>
          </View>
        </View>
      )}

      {/* Actions */}
      <View style={styles.actionRow}>
        <TouchableOpacity
          style={[styles.triggerButton, triggering && styles.buttonDisabled]}
          onPress={handleTrigger}
          disabled={triggering}
          testID="trigger-scraping-btn"
        >
          {triggering ? <ActivityIndicator color="#fff" /> : (
            <>
              <Ionicons name="refresh" size={18} color="#fff" />
              <Text style={styles.triggerButtonText}>Rastrear</Text>
            </>
          )}
        </TouchableOpacity>
        <TouchableOpacity style={styles.exportButton} onPress={handleExport} testID="export-csv-btn">
          <Ionicons name="download" size={18} color="#fff" />
          <Text style={styles.triggerButtonText}>Exportar CSV</Text>
        </TouchableOpacity>
      </View>

      {/* Brand Filter - Horizontal Chips */}
      <View style={styles.filterSection}>
        <Text style={styles.filterLabel}>Marca:</Text>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.chipRow}
        >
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
              testID={`brand-filter-${brand}`}
            >
              <Text style={[styles.chipText, selectedBrand === brand && styles.chipTextActive]}>
                {brand}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      </View>

      {/* Source Filter */}
      <View style={styles.filterSection}>
        <Text style={styles.filterLabel}>Fuente:</Text>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.chipRow}
        >
          {SOURCES.map((src) => (
            <TouchableOpacity
              key={src.key}
              style={[styles.chip, selectedSource === src.key && styles.chipActive]}
              onPress={() => setSelectedSource(src.key)}
              testID={`source-filter-${src.key}`}
            >
              <Text style={[styles.chipText, selectedSource === src.key && styles.chipTextActive]}>
                {src.label}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      </View>

      {/* Opportunities List */}
      <FlatList
        data={opportunities}
        renderItem={renderOpportunity}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={['#CC0000']} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="search" size={64} color="#CCC" />
            <Text style={styles.emptyText}>Sin resultados</Text>
            <Text style={styles.emptySubtext}>Cambiá los filtros o presioná "Rastrear"</Text>
          </View>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F5F5F5' },
  centerContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#F5F5F5' },
  statsContainer: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  statBox: { flex: 1, alignItems: 'center' },
  statNumber: { fontSize: 22, fontWeight: 'bold', color: '#333' },
  statLabel: { fontSize: 11, color: '#666', marginTop: 2 },
  actionRow: {
    flexDirection: 'row',
    gap: 8,
    padding: 16,
    paddingBottom: 8,
  },
  triggerButton: {
    flex: 1,
    flexDirection: 'row',
    backgroundColor: '#4CAF50',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  exportButton: {
    flex: 1,
    flexDirection: 'row',
    backgroundColor: '#2196F3',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 6,
  },
  buttonDisabled: { opacity: 0.6 },
  triggerButtonText: { color: '#fff', fontSize: 14, fontWeight: 'bold' },
  filterSection: {
    paddingHorizontal: 16,
    paddingVertical: 6,
  },
  filterLabel: {
    fontSize: 11,
    color: '#666',
    fontWeight: '600',
    marginBottom: 4,
  },
  chipRow: { gap: 6, paddingRight: 16, height: 36, alignItems: 'center' },
  chip: {
    height: 32,
    paddingHorizontal: 12,
    borderRadius: 16,
    backgroundColor: '#fff',
    borderWidth: 1,
    borderColor: '#E0E0E0',
    flexShrink: 0,
    justifyContent: 'center',
  },
  chipActive: {
    backgroundColor: '#CC0000',
    borderColor: '#CC0000',
  },
  chipText: { fontSize: 12, color: '#666', fontWeight: '600' },
  chipTextActive: { color: '#fff' },
  listContent: { padding: 12, paddingBottom: 80 },
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 14,
    marginBottom: 10,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.08,
    shadowRadius: 3,
    elevation: 2,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  sourceTag: {
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: 4,
    borderLeftWidth: 3,
  },
  sourceTagText: { fontSize: 10, color: '#333', fontWeight: '600', textTransform: 'capitalize' },
  scoreBadge: {
    paddingHorizontal: 10,
    paddingVertical: 3,
    borderRadius: 12,
  },
  scoreText: { color: '#fff', fontSize: 12, fontWeight: 'bold' },
  cardTitle: { fontSize: 14, fontWeight: '600', color: '#333', marginBottom: 6 },
  vehicleInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginBottom: 4,
  },
  vehicleText: { fontSize: 13, color: '#CC0000', fontWeight: '600' },
  partName: { fontSize: 12, color: '#666', marginBottom: 8 },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: 6,
  },
  metaRow: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  metaText: { fontSize: 11, color: '#999' },
  statusPill: {
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 8,
    backgroundColor: '#F5F5F5',
  },
  statusNew: { backgroundColor: '#E3F2FD' },
  statusText: { fontSize: 10, color: '#666', fontWeight: '600' },
  statusNewText: { color: '#1976D2' },
  emptyContainer: { alignItems: 'center', paddingVertical: 64 },
  emptyText: { fontSize: 18, fontWeight: '600', color: '#999', marginTop: 16 },
  emptySubtext: { fontSize: 13, color: '#999', marginTop: 8, textAlign: 'center' },
});
