# AirToxX Backend

Django REST API for the AirToxX Industrial Air Quality Monitoring & Enforcement Platform (Punjab EPA).

## Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment variables
cp .env.example .env
# Configure your environment variables

# 4. Run the server
python manage.py runserver
```

## Architecture

The backend uses Django REST Framework with MongoDB via MongoEngine. It's designed to handle large volumes of sensor data and provide real-time enforcement capabilities.

## API Structure

The API is organized into several modules:

- `accounts`: User authentication, authorization, and management
- `telemetry`: Sensor data ingestion and processing
- `facilities`: Industrial facility management
- `enforcement`: Violation detection, ticketing, and appeals
- `ml_service`: Machine learning-powered analytics

## Hardware Integration

The system provides dedicated endpoints for ESP32 sensors to post data:

### Hardware Sensor Endpoint
- `POST /api/telemetry/hardware/sensor-data/`
- Authentication: Device-specific credentials in headers
- Headers required: `X-DEVICE-ID` and `X-DEVICE-SECRET`
- Data format: JSON with sensor readings

Example request:
```json
{
  "X-DEVICE-ID": "esp32-device-001",
  "X-DEVICE-SECRET": "device-specific-secret-key",
  "sensor_node_id": "node-001",
  "facility_id": "facility-uuid",
  "pm25": 45.2,
  "pm10": 65.8,
  "temperature": 25.3,
  "humidity": 60.2,
  "pressure": 1013.25,
  "timestamp": "2026-04-26T04:30:00Z"
}
```

### Device Management Endpoints

#### Register New Device
- `POST /api/telemetry/devices/register/`
- Authentication: User JWT (admin/authority roles)
- Requires: device_id, device_name, facility_id

Response:
```json
{
  "status": "success",
  "message": "Device registered successfully",
  "data": {
    "device_id": "esp32-device-001",
    "device_name": "Air Quality Monitor 1",
    "device_secret": "generated-device-secret",
    "registration_date": "2026-04-26T04:30:00Z"
  }
}
```

#### List Devices
- `GET /api/telemetry/devices/`
- Authentication: User JWT
- Query params: facility_id, device_type, is_active

### Device Model Features
- Unique authentication per device using device-specific secrets
- Registration and activation workflow
- Last seen tracking and online status
- Firmware version management
- Security level classification

## Data Models

### GasReading
Stores sensor data from ESP32 devices with automatic PEQS compliance checking and AQI calculation.

### SensorDevice
Represents individual sensor devices with unique authentication and management features.

### ViolationTicket
Automatically generated when sensor readings exceed PEQS thresholds.

### SensorNode
Represents physical sensor nodes with calibration and health monitoring.

## Environment Variables

- `SECRET_KEY`: Django secret key
- `MONGO_*`: MongoDB connection settings
- `JWT_*`: JWT configuration
- `HARDWARE_API_KEY`: Legacy API key for backward compatibility
- `SENDGRID_API_KEY`: For email notifications

## Running in Production

```bash
# Collect static files
python manage.py collectstatic

# Run with gunicorn
gunicorn core.wsgi:application --bind 0.0.0.0:8000
```

## License

This project is part of the AirToxX Enforcement Platform for Punjab EPA.