import React, { useState, useEffect } from 'react';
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
import { inquiriesAPI } from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';

interface Inquiry {
  id: string;
  customer_name: string;
  customer_email: string;
  customer_phone?: string;
  part_requested: string;
  model_year: string;
  message: string;
  status: string;
  created_at: string;
}

export default function Inquiries() {
  const [inquiries, setInquiries] = useState<Inquiry[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadInquiries = async () => {
    try {
      const response = await inquiriesAPI.getAll();
      setInquiries(response.data);
    } catch (error) {
      console.error('Error loading inquiries:', error);
      Alert.alert('Error', 'No se pudieron cargar las consultas');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadInquiries();
  }, []);

  const onRefresh = () => {
    setRefreshing(true);
    loadInquiries();
  };

  const updateStatus = async (id: string, status: string) => {
    try {
      await inquiriesAPI.update(id, status);
      await loadInquiries();
    } catch (error) {
      Alert.alert('Error', 'No se pudo actualizar el estado');
    }
  };

  const renderInquiry = ({ item }: { item: Inquiry }) => (
    <View style={styles.card}>
      <View style={styles.header}>
        <Text style={styles.name}>{item.customer_name}</Text>
        <View
          style={[
            styles.statusBadge,
            {
              backgroundColor:
                item.status === 'pending'
                  ? '#FFF3E0'
                  : item.status === 'responded'
                  ? '#E3F2FD'
                  : '#E8F5E9',
            },
          ]}
        >
          <Text
            style={[
              styles.statusText,
              {
                color:
                  item.status === 'pending'
                    ? '#F57C00'
                    : item.status === 'responded'
                    ? '#1976D2'
                    : '#388E3C',
              },
            ]}
          >
            {item.status === 'pending'
              ? 'Pendiente'
              : item.status === 'responded'
              ? 'Respondida'
              : 'Convertida'}
          </Text>
        </View>
      </View>

      <View style={styles.infoRow}>
        <Ionicons name="mail" size={16} color="#666" />
        <Text style={styles.infoText}>{item.customer_email}</Text>
      </View>

      {item.customer_phone && (
        <View style={styles.infoRow}>
          <Ionicons name="call" size={16} color="#666" />
          <Text style={styles.infoText}>{item.customer_phone}</Text>
        </View>
      )}

      <View style={styles.divider} />

      <Text style={styles.partRequested}>{item.part_requested}</Text>
      <Text style={styles.modelYear}>Modelo: {item.model_year}</Text>
      <Text style={styles.message}>{item.message}</Text>

      <Text style={styles.date}>
        {new Date(item.created_at).toLocaleString('es-AR')}
      </Text>

      {item.status === 'pending' && (
        <View style={styles.actions}>
          <TouchableOpacity
            style={[styles.actionButton, { backgroundColor: '#2196F3' }]}
            onPress={() => updateStatus(item.id, 'responded')}
          >
            <Text style={styles.actionButtonText}>Marcar Respondida</Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.actionButton, { backgroundColor: '#4CAF50' }]}
            onPress={() => updateStatus(item.id, 'converted')}
            >
            <Text style={styles.actionButtonText}>Convertir</Text>
          </TouchableOpacity>
        </View>
      )}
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
      <FlatList
        data={inquiries}
        renderItem={renderInquiry}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={['#CC0000']} />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="mail-open" size={64} color="#CCC" />
            <Text style={styles.emptyText}>No hay consultas aún</Text>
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
  listContent: {
    padding: 16,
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
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  name: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333',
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
  infoRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 6,
  },
  infoText: {
    fontSize: 14,
    color: '#666',
  },
  divider: {
    height: 1,
    backgroundColor: '#E0E0E0',
    marginVertical: 12,
  },
  partRequested: {
    fontSize: 16,
    fontWeight: '600',
    color: '#CC0000',
    marginBottom: 4,
  },
  modelYear: {
    fontSize: 14,
    color: '#666',
    marginBottom: 8,
  },
  message: {
    fontSize: 14,
    color: '#333',
    lineHeight: 20,
    marginBottom: 12,
  },
  date: {
    fontSize: 12,
    color: '#999',
  },
  actions: {
    flexDirection: 'row',
    gap: 8,
    marginTop: 12,
  },
  actionButton: {
    flex: 1,
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  actionButtonText: {
    color: '#fff',
    fontSize: 13,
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
});
