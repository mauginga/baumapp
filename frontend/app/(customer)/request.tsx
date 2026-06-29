import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  KeyboardAvoidingView,
  Platform,
  Alert,
  ActivityIndicator,
} from 'react-native';
import { inquiriesAPI } from '../../src/services/api';
import api from '../../src/services/api';
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';

export default function Request() {
  const [customerName, setCustomerName] = useState('');
  const [customerEmail, setCustomerEmail] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [partRequested, setPartRequested] = useState('');
  const [vehicleMake, setVehicleMake] = useState('');
  const [vehicleModel, setVehicleModel] = useState('');
  const [vehicleYear, setVehicleYear] = useState('');
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [brands, setBrands] = useState<string[]>([]);
  const [models, setModels] = useState<string[]>([]);

  useEffect(() => {
    api.get('/vehicles/brands').then((r) => setBrands(r.data.brands || [])).catch(() => {});
  }, []);

  useEffect(() => {
    if (vehicleMake) {
      api.get(`/vehicles/brands/${vehicleMake}/models`)
        .then((r) => setModels(r.data.models || []))
        .catch(() => setModels([]));
    } else {
      setModels([]);
    }
  }, [vehicleMake]);

  const handleSubmit = async () => {
    if (!customerName || !customerEmail || !partRequested || !message || !vehicleMake || !vehicleModel) {
      Alert.alert('Error', 'Por favor completa todos los campos obligatorios');
      return;
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(customerEmail)) {
      Alert.alert('Error', 'Email inválido');
      return;
    }

    setLoading(true);
    try {
      await inquiriesAPI.create({
        customer_name: customerName,
        customer_email: customerEmail,
        customer_phone: customerPhone || undefined,
        part_requested: partRequested,
        model_year: `${vehicleMake} ${vehicleModel}${vehicleYear ? ` ${vehicleYear}` : ''}`,
        message,
      });

      Alert.alert('¡Solicitud Enviada!', 'Gracias por tu consulta. Nos pondremos en contacto pronto.', [
        {
          text: 'OK',
          onPress: () => {
            setCustomerName('');
            setCustomerEmail('');
            setCustomerPhone('');
            setPartRequested('');
            setVehicleMake('');
            setVehicleModel('');
            setVehicleYear('');
            setMessage('');
          },
        },
      ]);
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'No se pudo enviar la solicitud');
    } finally {
      setLoading(false);
    }
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.container}
      >
        <ScrollView contentContainerStyle={styles.scrollContent} keyboardShouldPersistTaps="handled">
          <View style={styles.header}>
            <Ionicons name="document-text" size={40} color="#CC0000" />
            <Text style={styles.title}>Solicitar Repuesto</Text>
            <Text style={styles.subtitle}>Cualquier marca, cualquier modelo</Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.label}>Nombre Completo <Text style={styles.required}>*</Text></Text>
            <TextInput
              style={styles.input}
              placeholder="Juan Pérez"
              value={customerName}
              onChangeText={setCustomerName}
              editable={!loading}
              testID="input-name"
            />

            <Text style={styles.label}>Email <Text style={styles.required}>*</Text></Text>
            <TextInput
              style={styles.input}
              placeholder="tu@email.com"
              value={customerEmail}
              onChangeText={setCustomerEmail}
              keyboardType="email-address"
              autoCapitalize="none"
              editable={!loading}
              testID="input-email"
            />

            <Text style={styles.label}>Teléfono (Opcional)</Text>
            <TextInput
              style={styles.input}
              placeholder="+54 9 11 1234-5678"
              value={customerPhone}
              onChangeText={setCustomerPhone}
              keyboardType="phone-pad"
              editable={!loading}
            />

            <Text style={styles.label}>Marca del Vehículo <Text style={styles.required}>*</Text></Text>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={styles.chipRow}
            >
              {brands.map((brand) => (
                <TouchableOpacity
                  key={brand}
                  style={[styles.chip, vehicleMake === brand && styles.chipActive]}
                  onPress={() => {
                    setVehicleMake(brand);
                    setVehicleModel('');
                  }}
                  disabled={loading}
                  testID={`req-brand-${brand}`}
                >
                  <Text style={[styles.chipText, vehicleMake === brand && styles.chipTextActive]}>
                    {brand}
                  </Text>
                </TouchableOpacity>
              ))}
            </ScrollView>

            {vehicleMake && (
              <>
                <Text style={styles.label}>Modelo <Text style={styles.required}>*</Text></Text>
                <ScrollView
                  horizontal
                  showsHorizontalScrollIndicator={false}
                  contentContainerStyle={styles.chipRow}
                >
                  {models.map((model) => (
                    <TouchableOpacity
                      key={model}
                      style={[styles.chip, vehicleModel === model && styles.chipActive]}
                      onPress={() => setVehicleModel(model)}
                      disabled={loading}
                      testID={`req-model-${model}`}
                    >
                      <Text style={[styles.chipText, vehicleModel === model && styles.chipTextActive]}>
                        {model}
                      </Text>
                    </TouchableOpacity>
                  ))}
                </ScrollView>
              </>
            )}

            <Text style={styles.label}>Año (Opcional)</Text>
            <TextInput
              style={styles.input}
              placeholder="Ej: 2020"
              value={vehicleYear}
              onChangeText={setVehicleYear}
              keyboardType="numeric"
              maxLength={4}
              editable={!loading}
            />

            <Text style={styles.label}>Repuesto Solicitado <Text style={styles.required}>*</Text></Text>
            <TextInput
              style={styles.input}
              placeholder="Ej: Filtro de aceite, Pastillas de freno"
              value={partRequested}
              onChangeText={setPartRequested}
              editable={!loading}
              testID="input-part"
            />

            <Text style={styles.label}>Mensaje / Detalles <Text style={styles.required}>*</Text></Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              placeholder="Contanos más sobre lo que necesitás..."
              value={message}
              onChangeText={setMessage}
              multiline
              numberOfLines={4}
              textAlignVertical="top"
              editable={!loading}
              testID="input-message"
            />

            <TouchableOpacity
              style={[styles.submitButton, loading && styles.submitButtonDisabled]}
              onPress={handleSubmit}
              disabled={loading}
              testID="submit-request"
            >
              {loading ? <ActivityIndicator color="#fff" /> : (
                <>
                  <Ionicons name="send" size={18} color="#fff" />
                  <Text style={styles.submitButtonText}>Enviar Solicitud</Text>
                </>
              )}
            </TouchableOpacity>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safeArea: { flex: 1, backgroundColor: '#F5F5F5' },
  container: { flex: 1 },
  scrollContent: { padding: 20 },
  header: { alignItems: 'center', marginBottom: 24 },
  title: { fontSize: 22, fontWeight: 'bold', color: '#333', marginTop: 12, marginBottom: 4 },
  subtitle: { fontSize: 13, color: '#666' },
  form: { backgroundColor: '#fff', borderRadius: 12, padding: 18 },
  label: { fontSize: 13, fontWeight: '600', color: '#333', marginBottom: 6, marginTop: 14 },
  required: { color: '#F44336' },
  input: {
    backgroundColor: '#F5F5F5',
    borderRadius: 8,
    padding: 12,
    fontSize: 15,
    borderWidth: 1,
    borderColor: '#E0E0E0',
  },
  textArea: { minHeight: 90, paddingTop: 12 },
  chipRow: { gap: 6, paddingVertical: 4 },
  chip: {
    height: 36,
    paddingHorizontal: 14,
    borderRadius: 18,
    backgroundColor: '#F5F5F5',
    borderWidth: 1,
    borderColor: '#E0E0E0',
    flexShrink: 0,
    justifyContent: 'center',
  },
  chipActive: { backgroundColor: '#CC0000', borderColor: '#CC0000' },
  chipText: { fontSize: 12, color: '#666', fontWeight: '600' },
  chipTextActive: { color: '#fff' },
  submitButton: {
    flexDirection: 'row',
    backgroundColor: '#CC0000',
    borderRadius: 8,
    padding: 14,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 24,
    gap: 8,
  },
  submitButtonDisabled: { opacity: 0.6 },
  submitButtonText: { color: '#fff', fontSize: 15, fontWeight: 'bold' },
});
