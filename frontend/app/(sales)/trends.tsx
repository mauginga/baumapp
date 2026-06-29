import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  ActivityIndicator,
  RefreshControl,
} from 'react-native';
import { analyticsAPI } from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';

interface TrendsData {
  top_parts: Array<{ name: string; count: number; avg_score: number; max_score: number }>;
  by_source: Array<{ source: string; count: number; avg_score: number }>;
  by_model_year: Array<{ model: string; count: number; avg_score: number }>;
  by_location: Array<{ location: string; count: number }>;
  daily_trend: Array<{ date: string; count: number }>;
}

export default function Trends() {
  const [data, setData] = useState<TrendsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const response = await analyticsAPI.getTrends();
      setData(response.data);
    } catch (error) {
      console.error('Error loading trends:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  if (loading) {
    return (
      <View style={styles.centerContainer}>
        <ActivityIndicator size="large" color="#CC0000" />
      </View>
    );
  }

  if (!data) {
    return (
      <View style={styles.centerContainer}>
        <Text style={styles.errorText}>No se pudieron cargar las tendencias</Text>
      </View>
    );
  }

  const maxPartCount = Math.max(...data.top_parts.map((p) => p.count), 1);
  const maxLocationCount = Math.max(...(data.by_location || []).map((l) => l.count), 1);
  const maxDailyCount = Math.max(...(data.daily_trend || []).map((d) => d.count), 1);

  const sourceColors: any = {
    mercadolibre: '#FFE600',
    google_trends: '#4285F4',
    forum: '#9C27B0',
  };

  return (
    <ScrollView
      style={styles.container}
      contentContainerStyle={styles.content}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={['#CC0000']} />}
    >
      {/* Top Parts */}
      <View style={styles.card}>
        <View style={styles.cardHeader}>
          <Ionicons name="bar-chart" size={20} color="#CC0000" />
          <Text style={styles.cardTitle}>Repuestos Más Demandados</Text>
        </View>
        {data.top_parts.slice(0, 8).map((part, idx) => (
          <View key={idx} style={styles.barRow}>
            <Text style={styles.barLabel} numberOfLines={1}>{part.name}</Text>
            <View style={styles.barContainer}>
              <View
                style={[
                  styles.bar,
                  {
                    width: `${(part.count / maxPartCount) * 100}%`,
                    backgroundColor: part.avg_score > 75 ? '#4CAF50' : part.avg_score > 60 ? '#FF9800' : '#2196F3',
                  },
                ]}
              />
              <Text style={styles.barValue}>{part.count}</Text>
            </View>
          </View>
        ))}
      </View>

      {/* By Source */}
      <View style={styles.card}>
        <View style={styles.cardHeader}>
          <Ionicons name="layers" size={20} color="#CC0000" />
          <Text style={styles.cardTitle}>Por Fuente</Text>
        </View>
        <View style={styles.sourceGrid}>
          {data.by_source.map((src, idx) => (
            <View
              key={idx}
              style={[styles.sourceCard, { borderLeftColor: sourceColors[src.source] || '#999' }]}
            >
              <Text style={styles.sourceName}>{src.source.replace('_', ' ')}</Text>
              <Text style={styles.sourceCount}>{src.count}</Text>
              <Text style={styles.sourceScore}>Score: {src.avg_score}</Text>
            </View>
          ))}
        </View>
      </View>

      {/* Daily Trend Chart */}
      {data.daily_trend && data.daily_trend.length > 0 && (
        <View style={styles.card}>
          <View style={styles.cardHeader}>
            <Ionicons name="trending-up" size={20} color="#CC0000" />
            <Text style={styles.cardTitle}>Tendencia 30 Días</Text>
          </View>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.dailyChart}>
            {data.daily_trend.map((day, idx) => {
              const heightPercent = (day.count / maxDailyCount) * 100;
              const dateObj = new Date(day.date);
              const dayLabel = `${dateObj.getDate()}/${dateObj.getMonth() + 1}`;
              return (
                <View key={idx} style={styles.dailyBar}>
                  <Text style={styles.dailyCount}>{day.count}</Text>
                  <View style={[styles.dailyBarFill, { height: `${Math.max(heightPercent, 5)}%` }]} />
                  <Text style={styles.dailyLabel}>{dayLabel}</Text>
                </View>
              );
            })}
          </ScrollView>
        </View>
      )}

      {/* Top Locations */}
      {data.by_location && data.by_location.length > 0 && (
        <View style={styles.card}>
          <View style={styles.cardHeader}>
            <Ionicons name="location" size={20} color="#CC0000" />
            <Text style={styles.cardTitle}>Principales Ubicaciones</Text>
          </View>
          {data.by_location.map((loc, idx) => (
            <View key={idx} style={styles.barRow}>
              <Text style={styles.barLabel} numberOfLines={1}>{loc.location}</Text>
              <View style={styles.barContainer}>
                <View
                  style={[styles.bar, { width: `${(loc.count / maxLocationCount) * 100}%`, backgroundColor: '#2196F3' }]}
                />
                <Text style={styles.barValue}>{loc.count}</Text>
              </View>
            </View>
          ))}
        </View>
      )}

      <View style={{ height: 32 }} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#F5F5F5' },
  centerContainer: { flex: 1, justifyContent: 'center', alignItems: 'center', backgroundColor: '#F5F5F5' },
  content: { padding: 16 },
  errorText: { fontSize: 16, color: '#999' },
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
  cardHeader: { flexDirection: 'row', alignItems: 'center', gap: 8, marginBottom: 16 },
  cardTitle: { fontSize: 16, fontWeight: 'bold', color: '#333' },
  barRow: { flexDirection: 'row', alignItems: 'center', marginBottom: 12, gap: 8 },
  barLabel: { width: 100, fontSize: 12, color: '#666' },
  barContainer: {
    flex: 1,
    height: 24,
    backgroundColor: '#F5F5F5',
    borderRadius: 4,
    flexDirection: 'row',
    alignItems: 'center',
    overflow: 'hidden',
  },
  bar: { height: '100%', borderRadius: 4 },
  barValue: { position: 'absolute', right: 8, fontSize: 12, fontWeight: 'bold', color: '#333' },
  sourceGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  sourceCard: {
    flex: 1,
    minWidth: '45%',
    backgroundColor: '#FAFAFA',
    borderRadius: 8,
    padding: 12,
    borderLeftWidth: 4,
  },
  sourceName: { fontSize: 11, color: '#666', textTransform: 'capitalize', marginBottom: 4 },
  sourceCount: { fontSize: 24, fontWeight: 'bold', color: '#333' },
  sourceScore: { fontSize: 11, color: '#999', marginTop: 4 },
  dailyChart: { height: 160 },
  dailyBar: { width: 40, height: 140, alignItems: 'center', justifyContent: 'flex-end', marginRight: 4 },
  dailyCount: { fontSize: 10, color: '#999', marginBottom: 4 },
  dailyBarFill: { width: 28, backgroundColor: '#CC0000', borderTopLeftRadius: 4, borderTopRightRadius: 4, minHeight: 8 },
  dailyLabel: { fontSize: 10, color: '#999', marginTop: 4 },
});
