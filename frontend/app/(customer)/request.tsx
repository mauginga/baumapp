import React, { useState } from 'react';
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
import { Ionicons } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';

export default function Request() {
  const [customerName, setCustomerName] = useState('');
  const [customerEmail, setCustomerEmail] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [partRequested, setPartRequested] = useState('');
  const [modelYear, setModelYear] = useState<'2011-2015' | '2016-present'>(
    '2016-present'
  );
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!customerName || !customerEmail || !partRequested || !message) {
      Alert.alert('Error', 'Por favor completa todos los campos obligatorios');
      return;
    }

    // Basic email validation
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(customerEmail)) {
      Alert.alert('Error', 'Por favor ingresa un email válido');
      return;
    }

    setLoading(true);
    try {
      await inquiriesAPI.create({
        customer_name: customerName,
        customer_email: customerEmail,
        customer_phone: customerPhone || undefined,
        part_requested: partRequested,
        model_year: modelYear,
        message,
      });

      Alert.alert(
        '¡Solicitud Enviada!',
        'Gracias por tu consulta. Nos pondremos en contacto contigo pronto.',
        [
          {
            text: 'OK',
            onPress: () => {
              // Reset form
              setCustomerName('');
              setCustomerEmail('');
              setCustomerPhone('');
              setPartRequested('');
              setMessage('');
            },
          },
        ]
      );
    } catch (error: any) {
      console.error('Error submitting inquiry:', error);
      Alert.alert(
        'Error',
        error.response?.data?.detail || 'No se pudo enviar la solicitud'
      );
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
        <ScrollView
          contentContainerStyle={styles.scrollContent}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.header}>
            <Ionicons name="document-text" size={48} color="#CC0000" />
            <Text style={styles.title}>Solicitar Repuesto</Text>
            <Text style={styles.subtitle}>
              Completa el formulario y te contactaremos pronto
            </Text>
          </View>

          <View style={styles.form}>
            <Text style={styles.label}>
              Nombre Completo <Text style={styles.required}>*</Text>
            </Text>
            <TextInput
              style={styles.input}
              placeholder="Juan Pérez"
              value={customerName}
              onChangeText={setCustomerName}
              editable={!loading}
            />

            <Text style={styles.label}>
              Email <Text style={styles.required}>*</Text>
            </Text>
            <TextInput
              style={styles.input}
              placeholder="tu@email.com"
              value={customerEmail}
              onChangeText={setCustomerEmail}
              keyboardType="email-address"
              autoCapitalize="none"
              editable={!loading}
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

            <Text style={styles.label}>
              Repuesto Solicitado <Text style={styles.required}>*</Text>
            </Text>
            <TextInput
              style={styles.input}
              placeholder="Ej: Filtro de aceite, Pastillas de freno"
              value={partRequested}
              onChangeText={setPartRequested}
              editable={!loading}
            />

            <Text style={styles.label}>
              Modelo de Hilux <Text style={styles.required}>*</Text>
            </Text>
            <View style={styles.modelSelector}>
              <TouchableOpacity
                style={[
                  styles.modelButton,
                  modelYear === '2011-2015' && styles.modelButtonActive,
                ]}
                onPress={() => setModelYear('2011-2015')}
                disabled={loading}
              >
                <Text
                  style={[
                    styles.modelButtonText,
                    modelYear === '2011-2015' && styles.modelButtonTextActive,
                  ]}
                >
                  2011-2015
                </Text>
              </TouchableOpacity>

              <TouchableOpacity
                style={[
                  styles.modelButton,
                  modelYear === '2016-present' && styles.modelButtonActive,
                ]}
                onPress={() => setModelYear('2016-present')}
                disabled={loading}
              >
                <Text
                  style={[
                    styles.modelButtonText,
                    modelYear === '2016-present' && styles.modelButtonTextActive,
                  ]}
                >
                  2016+
                </Text>
              </TouchableOpacity>
            </View>

            <Text style={styles.label}>
              Mensaje / Detalles <Text style={styles.required}>*</Text>
            </Text>
            <TextInput
              style={[styles.input, styles.textArea]}
              placeholder="Cuéntanos más sobre lo que necesitas..."
              value={message}
              onChangeText={setMessage}
              multiline
              numberOfLines={4}
              textAlignVertical="top"
              editable={!loading}
            />

            <TouchableOpacity
              style={[styles.submitButton, loading && styles.submitButtonDisabled]}
              onPress={handleSubmit}
              disabled={loading}
            >
              {loading ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <>
                  <Ionicons name="send" size={20} color="#fff" />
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
  safeArea: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  container: {
    flex: 1,
  },
  scrollContent: {
    padding: 24,
  },
  header: {
    alignItems: 'center',
    marginBottom: 32,
  },
  title: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#333',
    marginTop: 16,
    marginBottom: 8,
  },
  subtitle: {
    fontSize: 14,
    color: '#666',
    textAlign: 'center',
  },
  form: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 20,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
    marginTop: 16,
  },
  required: {
    color: '#F44336',
  },
  input: {
    backgroundColor: '#F5F5F5',
    borderRadius: 8,
    padding: 14,
    fontSize: 16,
    borderWidth: 1,
    borderColor: '#E0E0E0',
  },
  textArea: {
    minHeight: 100,
    paddingTop: 14,
  },
  modelSelector: {
    flexDirection: 'row',
    gap: 12,
  },
  modelButton: {
    flex: 1,
    padding: 16,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: '#E0E0E0',
    alignItems: 'center',
  },
  modelButtonActive: {
    borderColor: '#CC0000',
    backgroundColor: '#FFF5F5',
  },
  modelButtonText: {
    fontSize: 14,
    color: '#666',
    fontWeight: '600',
  },
  modelButtonTextActive: {
    color: '#CC0000',
  },
  submitButton: {
    flexDirection: 'row',
    backgroundColor: '#CC0000',
    borderRadius: 8,
    padding: 16,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 24,
    gap: 8,
  },
  submitButtonDisabled: {
    opacity: 0.6,
  },
  submitButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: 'bold',
  },
});
