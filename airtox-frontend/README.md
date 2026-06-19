# AirToxX Frontend

React dashboard for the AirToxX Industrial Air Quality Monitoring & Enforcement Platform (Punjab EPA).

## Quick Start

```bash
# 1. Install dependencies
npm install

# 2. Set up environment variables
cp .env.example .env
# Update API endpoints in .env as needed

# 3. Start development server
npm start
# Opens http://localhost:3000
```

## What's Included

| Screen | Description |
|--------|-------------|
| Login | Dark-theme auth screen with role switcher (Authority / Owner) |
| Signup | Factory owner registration with gov auth code |
| Dashboard | Live AQI stats, multi-gas charts, AI forecast, recent alerts |
| Zone Alerts | Real-time hazardous emission triggers by location |
| Violations/Enforcement | Ticket table with approve/reject (Authority) and appeal (Owner) |
| Historical Data | Date-range filtered sensor log with CSV export |
| Sensor Network | ESP32 node status, uptime, calibration info |
| Profile | User identity and security info |
| Settings | Dark mode, font size, notification toggles |
| Help & FAQ | PEQS guidelines and support contact |

## Hardware Integration

The platform supports direct integration with ESP32-based sensor devices. The hardware endpoints allow devices to post sensor data using device-specific authentication:

- `POST /api/telemetry/hardware/sensor-data/` - Accepts sensor readings with device ID and secret authentication
- `POST /api/telemetry/devices/register/` - Registers new sensor devices with unique secrets
- `GET /api/telemetry/devices/` - Lists registered devices with status information

The device management system provides unique authentication per device, replacing the need for shared API keys. Each registered device receives a unique secret that it uses for authentication.

## Connecting to Real Data

All mock data is clearly labeled in `App.jsx` (look for `const mock*` variables at the top).

To connect live data:
1. Set up your backend API (Flask/Django/Node.js)
2. Replace mock data calls with API calls to your backend
3. Update the API_BASE_URL in your .env file
4. Implement proper authentication with your backend

## Tech Stack

- React 18
- Tailwind CSS (utility classes)
- Recharts (charts)
- Lucide React (icons)
- DM Sans font (Google Fonts)

## Deployment

```bash
# Build production bundle
npm run build

# Deploy to your preferred hosting service
# Examples: Netlify, Vercel, AWS S3, etc.
```