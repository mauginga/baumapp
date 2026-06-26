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
  Image,
} from 'react-native';
import { partsAPI } from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';
import { useLocalSearchParams } from 'expo-router';

interface Part {
  id: string;
  name: string;
  part_number: string;
  description: string;
  compatible_models: string[];
  price: number;
  in_stock: boolean;
  image_base64?: string;
}

export default function Parts() {
  const params = useLocalSearchParams();
  const [parts, setParts] = useState<Part[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [filter, setFilter] = useState<string>(
    (params.model as string) || 'all'
  );

  const loadParts = async () => {
    try {
      const queryParams = filter !== 'all' ? { model_year_range: filter } : {};
      const response = await partsAPI.getAll(queryParams);
      setParts(response.data);
    } catch (error) {
      console.error('Error loading parts:', error);
      Alert.alert('Error', 'No se pudieron cargar los repuestos');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadParts();
  }, [filter]);

  const onRefresh = () => {
    setRefreshing(true);
    loadParts();
  };

  const renderPart = ({ item }: { item: Part }) => (
    <View style={styles.card}>
      {item.image_base64 ? (
        <Image
          source={{ uri: item.image_base64 }}
          style={styles.partImage}
          resizeMode="cover"
        />
      ) : (
        <View style={styles.placeholderImage}>
          <Ionicons name="construct" size={48} color="#CCC" />
        </View>
      )}

      <View style={styles.cardContent}>
        <View style={styles.header}>
          <Text style={styles.partName}>{item.name}</Text>
          {item.in_stock ? (
            <View style={styles.stockBadge}>
              <Ionicons name="checkmark-circle" size={16} color="#4CAF50" />
              <Text style={styles.stockText}>En Stock</Text>
            </View>
          ) : (
            <View style={[styles.stockBadge, { backgroundColor: '#FFE5E5' }]}>
              <Ionicons name="close-circle" size={16} color="#F44336" />
              <Text style={[styles.stockText, { color: '#F44336' }]}>
                Agotado
              </Text>
            </View>
          )}
        </View>

        <Text style={styles.partNumber}>P/N: {item.part_number}</Text>
        <Text style={styles.description}>{item.description}</Text>

        <View style={styles.modelsContainer}>
          {item.compatible_models.map((model, index) => (
            <View key={index} style={styles.modelBadge}>
              <Text style={styles.modelText}>{model}</Text>
            </View>
          ))}
        </View>

        <View style={styles.footer}>
          <Text style={styles.price}>${item.price.toLocaleString('es-AR')}</Text>
          <TouchableOpacity style={styles.contactButton}>
            <Ionicons name="logo-whatsapp" size={18} color="#fff" />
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
      {/* Filters */}
      <View style={styles.filterContainer}>
        <TouchableOpacity
          style={[
            styles.filterButton,
            filter === 'all' && styles.filterButtonActive,
          ]}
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

      <FlatList
        data={parts}
        renderItem={renderPart}
        keyExtractor={(item) => item.id}
        contentContainerStyle={styles.listContent}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            colors={['#CC0000']}
          />
        }
        ListEmptyComponent={
          <View style={styles.emptyContainer}>
            <Ionicons name="construct" size={64} color="#CCC" />
            <Text style={styles.emptyText}>No hay repuestos disponibles</Text>
            <Text style={styles.emptySubtext}>
              Prueba con otro filtro o solicita un repuesto específico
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
  filterContainer: {
    flexDirection: 'row',
    padding: 16,
    gap: 8,
    backgroundColor: '#fff',
    borderBottomWidth: 1,
    borderBottomColor: '#E0E0E0',
  },
  filterButton: {
    flex: 1,
    paddingVertical: 8,
    paddingHorizontal: 16,
    borderRadius: 20,
    backgroundColor: '#F5F5F5',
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
  },
  card: {
    backgroundColor: '#fff',
    borderRadius: 12,
    marginBottom: 16,
    overflow: 'hidden',
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
  },
  partImage: {
    width: '100%',
    height: 200,
  },
  placeholderImage: {
    width: '100%',
    height: 200,
    backgroundColor: '#F5F5F5',
    justifyContent: 'center',
    alignItems: 'center',
  },
  cardContent: {
    padding: 16,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: 8,
  },
  partName: {
    flex: 1,
    fontSize: 18,
    fontWeight: 'bold',
    color: '#333',
  },
  stockBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    backgroundColor: '#E8F5E9',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 12,
  },
  stockText: {
    fontSize: 11,
    fontWeight: '600',
    color: '#4CAF50',
  },
  partNumber: {
    fontSize: 13,
    color: '#999',
    marginBottom: 8,
  },
  description: {
    fontSize: 14,
    color: '#666',
    lineHeight: 20,
    marginBottom: 12,
  },
  modelsContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginBottom: 16,
  },
  modelBadge: {
    backgroundColor: '#E3F2FD',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
  },
  modelText: {
    fontSize: 11,
    color: '#1976D2',
    fontWeight: '600',
  },
  footer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingTop: 16,
    borderTopWidth: 1,
    borderTopColor: '#F0F0F0',
  },
  price: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#CC0000',
  },
  contactButton: {
    flexDirection: 'row',
    backgroundColor: '#25D366',
    paddingHorizontal: 16,
    paddingVertical: 10,
    borderRadius: 8,
    alignItems: 'center',
    gap: 6,
  },
  contactButtonText: {
    color: '#fff',
    fontSize: 14,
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
