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
} from 'react-native';
import { opportunitiesAPI, dashboardAPI, scrapingAPI } from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';

interface Opportunity {
  id: string;
  title: string;
  description: string;
  source: string;
  part_name: string;
  model_year_range: string;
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
  by_model_year: {
    '2011-2015': number;
    '2016-present': number;
  };
}

export default function Dashboard() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [filter, setFilter] = useState<'all' | '2011-2015' | '2016-present'>('all');
  const [triggeringScraping, setTriggeringScraping] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const params = filter !== 'all' ? { model_year_range: filter } : {};
      const [oppsRes, statsRes] = await Promise.all([
        opportunitiesAPI.getAll(params),
        dashboardAPI.getStats(),
      ]);
      setOpportunities(oppsRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error('Error loading data:', error);
      Alert.alert('Error', 'No se pudieron cargar las oportunidades');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [filter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  const handleTriggerScraping = async () => {
    setTriggeringScraping(true);
    try {
      await scrapingAPI.trigger();
      Alert.alert('Éxito', 'Rastreo iniciado. Los resultados aparecerán pronto.');
      setTimeout(() => loadData(), 2000);
    } catch (error) {
      Alert.alert('Error', 'No se pudo iniciar el rastreo');
    } finally {
      setTriggeringScraping(false);
    }
  };

  const getSourceIcon = (source: string) => {
    const icons: any = {
      mercadolibre: 'cart',
      olx: 'pricetag',
      forum: 'chatbubbles',
      facebook: 'logo-facebook',
      google_trends: 'trending-up',
    };
    return icons[source] || 'document';
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return '#4CAF50';
    if (score >= 60) return '#FF9800';
    return '#F44336';
  };

  const renderOpportunity = ({ item }: { item: Opportunity }) => (
    <View style={styles.card}>
      <View style={styles.cardHeader}>
        <View style={styles.sourceContainer}>
          <Ionicons
            name={getSourceIcon(item.source)}
            size={20}
            color="#666"
          />
          <Text style={styles.source}>{item.source}</Text>
        </View>
        <View
          style={[
            styles.scoreBadge,
            { backgroundColor: getScoreColor(item.demand_score) },
          ]}
        >
          <Text style={styles.scoreText}>{item.demand_score}</Text>
        </View>
      </View>

      <Text style={styles.cardTitle}>{item.title}</Text>
      <Text style={styles.partName}>{item.part_name}</Text>
      <Text style={styles.modelYear}>Modelo: {item.model_year_range}</Text>

      {item.location && (
        <View style={styles.infoRow}>
          <Ionicons name="location" size={14} color="#666" />
          <Text style={styles.infoText}>{item.location}</Text>
        </View>
      )}

      {item.price_mentioned && (
        <View style={styles.infoRow}>
          <Ionicons name="cash" size={14} color="#666" />
          <Text style={styles.infoText}>
            ${item.price_mentioned.toLocaleString()}
          </Text>
        </View>
      )}

      <View style={styles.cardFooter}>
        <Text style={styles.date}>
          {new Date(item.created_at).toLocaleDateString('es-AR')}
        </Text>
        <View
          style={[
            styles.statusBadge,
            { backgroundColor: item.status === 'new' ? '#E3F2FD' : '#F5F5F5' },
          ]}
        >
          <Text
            style={[
              styles.statusText,
              { color: item.status === 'new' ? '#1976D2' : '#666' },
            ]}
          >
            {item.status === 'new'
              ? 'Nueva'
              : item.status === 'contacted'
              ? 'Contactada'
              : 'Convertida'}
          </Text>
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
      {/* Stats Header */}
      {stats && (
        <View style={styles.statsContainer}>
          <View style={styles.statBox}>
            <Text style={styles.statNumber}>{stats.total_opportunities}</Text>
            <Text style={styles.statLabel}>Total</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statNumber, { color: '#4CAF50' }]}>
              {stats.new_opportunities}
            </Text>
            <Text style={styles.statLabel}>Nuevas</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statNumber, { color: '#FF9800' }]}>
              {stats.contacted}
            </Text>
            <Text style={styles.statLabel}>Contactadas</Text>
          </View>
          <View style={styles.statBox}>
            <Text style={[styles.statNumber, { color: '#2196F3' }]}>
              {stats.converted}
            </Text>
            <Text style={styles.statLabel}>Convertidas</Text>
          </View>
        </View>
      )}

      {/* Trigger Button */}
      <TouchableOpacity
        style={styles.triggerButton}
        onPress={handleTriggerScraping}
        disabled={triggeringScraping}
      >
        {triggeringScraping ? (
          <ActivityIndicator color="#fff" />
        ) : (
          <>
            <Ionicons name="refresh" size={20} color="#fff" />
            <Text style={styles.triggerButtonText}>Rastrear Ahora</Text>
          </>
        )}
      </TouchableOpacity>

      {/* Filters */}
      <View style={styles.filterContainer}>
        <TouchableOpacity
          style={[styles.filterButton, filter === 'all' && styles.filterButtonActive]}
          onPress={() => setFilter('all')}
        >
          <Text
            style={[
              styles.filterText,
              filter === 'all' && styles.filterTextActive,
            ]}
          >
            Todos
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[
            styles.filterButton,
            filter === '2011-2015' && styles.filterButtonActive,
          ]}
          onPress={() => setFilter('2011-2015')}
        >
          <Text
            style={[
              styles.filterText,
              filter === '2011-2015' && styles.filterTextActive,
            ]}
          >
            2011-2015
          </Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[
            styles.filterButton,
            filter === '2016-present' && styles.filterButtonActive,
          ]}
          onPress={() => setFilter('2016-present')}
        >
          <Text
            style={[
              styles.filterText,
              filter === '2016-present' && styles.filterTextActive,
            ]}
          >
            2016+
          </Text>
        </TouchableOpacity>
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
            <Text style={styles.emptyText}>No hay oportunidades aún</Text>
            <Text style={styles.emptySubtext}>
              Presiona "Rastrear Ahora" para buscar nuevas oportunidades
            </Text>
          </View>
        }
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#F5F5F5',
  },
  statsContainer: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    padding: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  statBox: {
    flex: 1,
    alignItems: 'center',
  },
  statNumber: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
  },
  statLabel: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  triggerButton: {
    flexDirection: 'row',
    backgroundColor: '#4CAF50',
    margin: 16,
    padding: 16,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
  },
  triggerButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
  filterContainer: {
    flexDirection: 'row',
    paddingHorizontal: 16,
    gap: 8,
    marginBottom: 16,
  },
  filterButton: {
    flex: 1,
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderRadius: 20,
    backgroundColor: '#fff',
    alignItems: 'center',
    borderWidth: 1,
    borderColor: '#E0E0E0',
  },
  filterButtonActive: {
    backgroundColor: '#CC0000',
    borderColor: '#CC0000',
  },
  filterText: {
    fontSize: 14,
    color: '#666',
    fontWeight: '600',
  },
  filterTextActive: {
    color: '#fff',
  },
  listContent: {
    padding: 16,
    paddingTop: 0,
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 16,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  cardHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sourceContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  source: {
    fontSize: 12,
    color: '#666',
    textTransform: 'capitalize',
  },
  scoreBadge: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
  },
  scoreText: {
    color: '#fff',
    fontSize: 12,
    fontWeight: 'bold',
  },
  cardTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 4,
  },
  partName: {
    fontSize: 14,
    color: '#CC0000',
    fontWeight: '600',
    marginBottom: 4,
  },
  modelYear: {
    fontSize: 13,
    color: '#666',
    marginBottom: 8,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginBottom: 4,
  },
  infoText: {
    fontSize: 12,
    color: '#666',
  },
  cardFooter: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#F0F0F0',
  },
  date: {
    fontSize: 12,
    color: '#999',
  },
  statusBadge: {
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
  },
  statusText: {
    fontSize: 11,
    fontWeight: '600',
  },
  emptyContainer: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 64,
  },
  emptyText: {
    fontSize: 18,
    fontWeight: '600',
    color: '#999',
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: '#999',
    marginTop: 8,
    textAlign: 'center',
    paddingHorizontal: 32,
  },
});
