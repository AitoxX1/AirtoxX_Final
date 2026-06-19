#include <WiFi.h>
#include <HTTPClient.h>
#include <WiFiClientSecure.h> // Added for Cloudflare HTTPS
#include <ArduinoJson.h>
#include <EEPROM.h>
#include <HardwareSerial.h>
#include <DHT.h>

// ==================== CONFIGURATION ====================

// WiFi Credentials
const char* ssid = "AirToxX";
const char* password = "airtoxx@29";

// =======================================================
// 🚀 ENVIRONMENT CONTROL PANEL (The "Two-Way Switch")
// Uncomment ONLY ONE of the lines below:
// =======================================================

#define USE_CLOUDFLARE
//#define USE_LOCAL_IP

#ifdef USE_CLOUDFLARE
  const char* apiBaseUrl = "https://api.airtoxx.site";
  bool isSecure = true;
#else
  const char* apiBaseUrl = "http://10.244.129.150:8000";
  bool isSecure = false;
#endif

// =======================================================

// Device Credentials (CHANGE FOR EACH DEVICE)
const String deviceId = "esp32_001";
const String deviceSecret = "test_secret_123";
const String firmwareVersion = "1.0.0";

// Facility ID - leave empty for unassigned devices
const String facilityId = "";

// Sensor Pins
const int MQ135_PIN = 34;
const int MQ7_PIN = 35;
const int DHT_PIN = 4;   // D4 = GPIO 4

// DHT sensor type
#define DHT_TYPE DHT22   // Change to DHT11 if using DHT11

// PMS5003 UART pins
#define PMS_RX 16
#define PMS_TX 17
HardwareSerial pmsSerial(2);

// Timing
const unsigned long TELEMETRY_INTERVAL = 30000;  // 30 seconds
const unsigned long REGISTRATION_RETRY_INTERVAL = 5000;

// EEPROM Configuration
#define EEPROM_SIZE 512
#define REGISTRATION_FLAG_ADDR 0
#define MQ7_R0_ADDR 4          // 4 bytes for float, stored at address 4
#define REGISTRATION_MAGIC 0xAA

// ==================== PMS5003 DATA STRUCTURE ====================

struct PMS5003Data {
  uint16_t pm1_0_atmos;
  uint16_t pm2_5_atmos;
  uint16_t pm10_atmos;
  bool valid;
};

// ==================== SENSOR OBJECTS ====================

DHT dht(DHT_PIN, DHT_TYPE);

// ==================== STATE VARIABLES ====================

// Device registration state
bool deviceRegistered = false;
bool isFirstBoot = true;
unsigned long lastTelemetryTime = 0;
unsigned long lastRegistrationAttempt = 0;

// Store calibrated R0 values (sent with telemetry)
float mq7_r0 = 0.0;

// ==================== EEPROM MANAGEMENT ====================

void initEEPROM() {
  EEPROM.begin(EEPROM_SIZE);
  Serial.println("[EEPROM] Initialized");
}

bool checkRegistrationStatus() {
  byte magicByte = EEPROM.read(REGISTRATION_FLAG_ADDR);
  if (magicByte == REGISTRATION_MAGIC) {
    Serial.println("[EEPROM] ✓ Valid registration found");
    return true;
  } else {
    Serial.println("[EEPROM] ✗ No registration found");
    return false;
  }
}

void saveRegistrationStatus() {
  EEPROM.write(REGISTRATION_FLAG_ADDR, REGISTRATION_MAGIC);
  EEPROM.commit();
  Serial.println("[EEPROM] Registration status saved");
}

float loadMQ7R0() {
  float r0;
  EEPROM.get(MQ7_R0_ADDR, r0);
  if (isnan(r0) || r0 <= 0 || r0 > 100000) {
    return 0.0;  // Not calibrated yet
  }
  Serial.printf("[EEPROM] MQ-7 R0 loaded: %.1f Ω\n", r0);
  return r0;
}

void saveMQ7R0(float r0) {
  EEPROM.put(MQ7_R0_ADDR, r0);
  EEPROM.commit();
  Serial.printf("[EEPROM] MQ-7 R0 saved: %.1f Ω\n", r0);
}

// ==================== PMS5003 SENSOR READING ====================

bool readPMS5003(PMS5003Data &data) {
  data.valid = false;

  // Drain any stale partial frames from the buffer first
  pmsSerial.flush();
  delay(100);
  while (pmsSerial.available()) pmsSerial.read();

  // Wait for a fresh complete frame: find start marker 0x42 0x4D
  unsigned long start = millis();
  while (millis() - start < 3000) {
    if (pmsSerial.available()) {
      if (pmsSerial.read() == 0x42) {
        if (pmsSerial.available() && pmsSerial.peek() == 0x4D) {
          pmsSerial.read(); // consume 0x4D
          break;
        }
      }
    }
    delay(5); // yield to PMS5003 data stream (~800ms per frame)
  }

  // Wait for remaining 30 bytes with timeout
  unsigned long timeout = millis();
  while (pmsSerial.available() < 30) {
    if (millis() - timeout > 1000) {
      Serial.println("[PMS5003] Timeout waiting for frame");
      pmsSerial.flush();
      return false;
    }
    delay(1);
  }

  uint8_t buf[30];
  pmsSerial.readBytes(buf, 30);

  // Checksum: 0x42 + 0x4D + first 28 bytes
  uint16_t checksum = 0x42 + 0x4D;
  for (int i = 0; i < 28; i++) checksum += buf[i];
  uint16_t frameChecksum = (buf[28] << 8) | buf[29];
  if (checksum != frameChecksum) {
    Serial.println("[PMS5003] Checksum mismatch");
    pmsSerial.flush();
    return false;
  }

  // Parse atmospheric values (real environment, not CF=1 factory)
  data.pm1_0_atmos = (buf[6] << 8) | buf[7];
  data.pm2_5_atmos = (buf[8] << 8) | buf[9];
  data.pm10_atmos  = (buf[10] << 8) | buf[11];

  data.valid = true;
  pmsSerial.flush();
  return true;
}

// ==================== AUTO-REGISTRATION ====================

bool autoRegisterDevice() {
  HTTPClient http;
  WiFiClient client;
  WiFiClientSecure secureClient;
  
  Serial.println("\n[REGISTRATION] Auto-registering...");

  String url = String(apiBaseUrl) + "/api/telemetry/devices/auto-register/";
  
  // Smart Routing based on the switch
  if (isSecure) {
    secureClient.setInsecure(); // Bypass SSL check
    http.begin(secureClient, url);
  } else {
    http.begin(client, url);
  }
  
  http.addHeader("Content-Type", "application/json");

  StaticJsonDocument<256> doc;
  doc["device_id"] = deviceId;
  doc["device_secret"] = deviceSecret;
  doc["device_type"] = "esp32";
  doc["firmware_version"] = firmwareVersion;
  String jsonString;
  serializeJson(doc, jsonString);

  int httpCode = http.POST(jsonString);
  bool success = false;
  if (httpCode == 200 || httpCode == 201) {
    String response = http.getString();
    StaticJsonDocument<512> respDoc;
    DeserializationError error = deserializeJson(respDoc, response);
    if (!error && respDoc.containsKey("status") && strcmp(respDoc["status"], "success") == 0) {
      Serial.println("[REGISTRATION] ✓ Success");
      success = true;
    } else {
      Serial.printf("[REGISTRATION] Unexpected response: %s\n", response.substring(0, 200).c_str());
    }
  } else {
    Serial.printf("[REGISTRATION] HTTP %d\n", httpCode);
  }
  http.end();
  return success;
}

// ==================== TELEMETRY (raw data only) ====================

bool sendTelemetryData() {
  HTTPClient http;
  WiFiClient client;
  WiFiClientSecure secureClient;

  // ----- Read MQ sensors (raw ADC only) -----
  int mq135_raw = analogRead(MQ135_PIN);
  int mq7_raw = analogRead(MQ7_PIN);

  float mq135_voltage = (mq135_raw / 4095.0) * 3.3;
  float mq7_voltage = (mq7_raw / 4095.0) * 3.3;

  float mq135_resistance = (mq135_voltage > 0) ? ((3.3 / mq135_voltage) - 1.0) * 10000.0 : 0;
  float mq7_resistance = (mq7_voltage > 0) ? ((3.3 / mq7_voltage) - 1.0) * 10000.0 : 0;

  // ----- Read DHT22 -----
  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  // Validate DHT readings (NaN means read failed)
  if (isnan(temperature) || isnan(humidity)) {
    Serial.println("[DHT22] Read failed — skipping temp/humidity this cycle");
    temperature = NAN;
    humidity = NAN;
  }

  // ----- Read PMS5003 -----
  PMS5003Data pmsData;
  bool pmsValid = readPMS5003(pmsData);

  // ----- Serial debug output -----
  Serial.println("\n[TELEMETRY] ========== Sensor Readings ==========");
  Serial.printf("  MQ-135: Raw=%d  V=%.3f  Rs=%.0f Ω\n", mq135_raw, mq135_voltage, mq135_resistance);
  Serial.printf("  MQ-7:   Raw=%d  V=%.3f  Rs=%.0f Ω\n", mq7_raw, mq7_voltage, mq7_resistance);
  if (!isnan(temperature)) {
    Serial.printf("  DHT22:  Temp=%.1f°C  Humidity=%.1f%%\n", temperature, humidity);
  } else {
    Serial.println("  DHT22:  No reading");
  }
  if (pmsValid) {
    Serial.printf("  PMS5003: PM1.0=%d  PM2.5=%d  PM10=%d µg/m³\n",
                  pmsData.pm1_0_atmos, pmsData.pm2_5_atmos, pmsData.pm10_atmos);
  } else {
    Serial.println("  PMS5003: No valid reading this cycle");
  }
  Serial.println("================================================\n");

  // ----- Build JSON payload -----
  String url = String(apiBaseUrl) + "/api/telemetry/hardware/sensor-data/";
  
  // Smart Routing based on the switch
  if (isSecure) {
    secureClient.setInsecure(); 
    http.begin(secureClient, url);
  } else {
    http.begin(client, url);
  }
  
  http.addHeader("X-Device-ID", deviceId);
  http.addHeader("X-Device-Secret", deviceSecret);
  http.addHeader("Content-Type", "application/json");

  StaticJsonDocument<768> doc;
  doc["device_id"] = deviceId;
  doc["sensor_node_id"] = deviceId;
  if (facilityId.length() > 0) doc["facility_id"] = facilityId;

  // Raw MQ data
  doc["mq135_raw_adc"] = mq135_raw;
  doc["mq135_voltage"] = mq135_voltage;
  doc["mq135_resistance"] = mq135_resistance;

  doc["mq7_raw_adc"] = mq7_raw;
  doc["mq7_voltage"] = mq7_voltage;
  doc["mq7_resistance"] = mq7_resistance;
  
  // Send calibrated MQ-7 R0
  if (mq7_r0 > 0) {
    doc["mq7_r0"] = mq7_r0;
  }

  // Temperature & humidity
  if (!isnan(temperature)) {
    doc["temperature"] = temperature;
    doc["humidity"] = humidity;
  }

  // Real PM data
  if (pmsValid) {
    doc["pm25"] = pmsData.pm2_5_atmos;
    doc["pm10"] = pmsData.pm10_atmos;
    doc["pm1_0"] = pmsData.pm1_0_atmos;
  }

  String jsonString;
  serializeJson(doc, jsonString);

  Serial.print("[TELEMETRY] Payload: ");
  Serial.println(jsonString);

  int httpCode = http.POST(jsonString);
  bool success = false;
  if (httpCode == 201 || httpCode == 200) {
    String response = http.getString();
    StaticJsonDocument<512> respDoc;
    DeserializationError error = deserializeJson(respDoc, response);
    if (!error) {
      float pm25 = respDoc["data"]["pm25"];
      float pm10 = respDoc["data"]["pm10"];
      const char* aqiCat = respDoc["data"]["aqi_category"];
      Serial.printf("[TELEMETRY] ✓ Stored — PM2.5=%.1f  PM10=%.1f  AQI=%s\n", pm25, pm10, aqiCat);
    } else {
      Serial.println("[TELEMETRY] ✓ Data sent (response parsed OK)");
    }
    success = true;
  } else {
    Serial.printf("[TELEMETRY] HTTP error: %d\n", httpCode);
  }
  http.end();
  return success;
}

// ==================== WIFI CONNECTION ====================

void connectToWiFi() {
  Serial.print("\n[WIFI] Connecting to ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n[WIFI] ✓ Connected");
    Serial.print("[WIFI] IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\n[WIFI] ✗ Failed");
  }
}

// ==================== SETUP ====================

void setup() {
  Serial.begin(115200);
  delay(1000);

  // Configure ADC for MQ sensors
  analogSetAttenuation(ADC_11db);

  // Initialize DHT22
  dht.begin();
  Serial.println("[DHT22] Initialized on GPIO 4 (D4)");

  // Initialize PMS5003 UART
  pmsSerial.begin(9600, SERIAL_8N1, PMS_RX, PMS_TX);
  Serial.println("[PMS5003] UART initialized on RX=16, TX=17 at 9600 baud");

  // Initialize EEPROM
  initEEPROM();

  Serial.println("\n========================================");
  Serial.println("  AirToxX Sensor Node v3.1");
  Serial.println("  PMS5003 + MQ-135 + MQ-7 + DHT22");
  Serial.println("  Raw data → backend converts");
  Serial.println("========================================\n");

  // Step 1: Connect to WiFi
  connectToWiFi();
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[ERROR] No WiFi — restarting in 10s");
    delay(10000);
    ESP.restart();
  }

  // Step 2: Check / perform registration
  deviceRegistered = checkRegistrationStatus();
  if (!deviceRegistered || !autoRegisterDevice()) {
    for (int i = 0; i < 5; i++) {
      if (autoRegisterDevice()) {
        deviceRegistered = true;
        saveRegistrationStatus();
        break;
      }
      delay(REGISTRATION_RETRY_INTERVAL);
    }
  }

  // Step 3: Load or calibrate MQ-7 R0
  // mq7_r0 = loadMQ7R0();
  if (mq7_r0 <= 0) {
    Serial.println("[MQ-7] No R0 found — will calibrate during warmup");
  } else {
    Serial.printf("[MQ-7] Using stored R0: %.1f Ω\n", mq7_r0);
  }
  
  // Step 4: Warm up sensors
  Serial.println("[SENSORS] Warming up... (30 seconds)");
  for (int i = 30; i > 0; i--) {
    Serial.print(i);
    Serial.print(" ");
    while (pmsSerial.available()) pmsSerial.read();
    delay(1000);
  }
  Serial.println("\n[SENSORS] ✓ Warmup complete!");
  
  // Calibrate MQ-7 R0 if not already stored
  if (mq7_r0 <= 0) {
    Serial.println("[MQ-7] Calibrating R0 in clean air...");
    float sum = 0;
    const int samples = 10;
    for (int i = 0; i < samples; i++) {
      int raw = analogRead(MQ7_PIN);
      float voltage = (raw / 4095.0) * 3.3;
      float rs = (voltage > 0) ? ((3.3 / voltage) - 1.0) * 10000.0 : 0;
      sum += rs;
      delay(500);
    }
    float avg_rs = sum / samples;
    // MQ-7 clean air ratio from datasheet = 27.6
    mq7_r0 = avg_rs / 27.6;
    Serial.printf("[MQ-7] Calibrated R0: %.1f Ω (avg Rs=%.1f / 27.6)\n", mq7_r0, avg_rs);
    // saveMQ7R0(mq7_r0);
  }

  lastTelemetryTime = millis();
}

// ==================== LOOP ====================

void loop() {
  unsigned long now = millis();

  // Reconnect WiFi if needed
  if (WiFi.status() != WL_CONNECTED) {
    connectToWiFi();
    if (WiFi.status() == WL_CONNECTED && !deviceRegistered) {
      deviceRegistered = autoRegisterDevice();
      if (deviceRegistered) saveRegistrationStatus();
    }
  }

  // Send telemetry at regular intervals
  if (now - lastTelemetryTime >= TELEMETRY_INTERVAL) {
    if (sendTelemetryData()) {
      lastTelemetryTime = now;
    }
  }

  delay(100);
}