# Airtox — Environmental Monitoring & Compliance Platform

## Table of Contents
1. [Project Overview](#project-overview)
2. [System Architecture](#system-architecture)
3. [Technology Stack](#technology-stack)
4. [User Roles & Permissions](#user-roles--permissions)
5. [Key Features by Role](#key-features-by-role)
6. [Data Flow](#data-flow)
7. [Sensor Hardware Configuration](#sensor-hardware-configuration)
8. [Backend Processing Pipeline](#backend-processing-pipeline)
9. [Compliance & Enforcement](#compliance--enforcement)
10. [API Endpoints](#api-endpoints)
11. [Frontend Pages](#frontend-pages)
12. [Configuration Reference](#configuration-reference)

---

## Project Overview

**Airtox** is a real-time environmental air quality monitoring and regulatory compliance enforcement platform. It connects ESP32 IoT sensor nodes to a Django backend, processes sensor data into actionable air quality metrics, and enforces Punjab Environmental Quality Standards (PEQS) through an automated violation detection, ticketing, fine calculation, and appeal management system.

**Core capabilities:**
- Real-time air quality monitoring via ESP32 sensor nodes (MQ-135, MQ-7, PMS5003, DHT22)
- Multi-tenant architecture with organizations, facilities, and zones
- Role-based access control with 5 distinct user roles
- Automated PEQS compliance checking and violation detection
- Fine calculation with configurable severity/duration multipliers
- Appeal process with full workflow (submission → review → hearing → decision)
- Device registration (manual + auto-detection) and online/offline tracking
- Pakistan Standard Time (UTC+5) timestamps throughout
- Responsive React frontend with real-time dashboard updates

---

## System Architecture

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   ESP32 Node     │────▶│  Django Backend  │────▶│  React Frontend  │
│                  │     │                  │     │                  │
│ MQ-135 (NO₂,CO,  │     │ REST API         │     │ Dashboard        │
│  NH₃)            │     │ JWT Auth         │     │ Historical Data  │
│ MQ-7 (CO)        │     │ MongoEngine      │     │ Sensor Network   │
│ PMS5003 (PM1.0,  │     │ (MongoDB)        │     │ Violations       │
│  PM2.5, PM10)    │     │                  │     │ Appeals          │
│ DHT22 (Temp,Hum) │     │ Gas Conversion    │     │ Fines            │
│                  │     │ AQI Calculation   │     │ Organizations    │
│ JSON over HTTP   │     │ PEQS Compliance   │     │ Users/Roles      │
│ every 30 seconds │     │ Violations/Auto   │     │ Settings          │
└──────────────────┘     └──────────────────┘     └──────────────────┘
```

**Data flow summary:**
1. ESP32 reads raw sensor data every 30 seconds
2. Sends JSON payload to `/api/telemetry/hardware/sensor-data/` with device authentication
3. Backend converts raw ADC/resistance to gas concentrations (ppm/ppb)
4. Uses real PMS5003 PM data when available; falls back to gas-based PM estimation when offline
5. Calculates AQI from PM2.5 breakpoints, checks PEQS compliance thresholds
6. Violations automatically trigger ticket creation with auto-calculated fines
7. Frontend polls dashboard stats every 30 seconds for live updates

---

## Technology Stack

| Layer | Technology | Details |
|-------|-----------|---------|
| **Hardware** | ESP32 | WiFi-enabled microcontroller |
| **Sensors** | MQ-135, MQ-7, PMS5003, DHT22 | Gas, PM, Temperature/Humidity |
| **Backend** | Django + Django REST Framework | Python REST API |  
| **Database** | MongoDB via MongoEngine | NoSQL document store |
| **Auth** | JWT (JSON Web Tokens) | Custom JWT authentication |
| **Frontend** | React + Tailwind CSS | SPA with Recharts for visuals |
| **Time** | Asia/Karachi (UTC+5) | Pakistan Standard Time |

---

## User Roles & Permissions

### Role Hierarchy

| # | Role | Scope | System Role |
|---|------|-------|-------------|
| 1 | **Super Admin** | Full system access | Yes (undeletable) |
| 2 | **EPA Authority** | Cross-organization oversight | Yes (undeletable) |
| 3 | **Enforcement Officer** | Field monitoring & violation issuance | Yes (undeletable) |
| 4 | **Facility Owner** | Own organization management | Yes (undeletable) |
| 5 | **Facility Manager** | Day-to-day facility operations | Yes (undeletable) |

### Detailed Permission Matrix

#### Super Admin (22 permissions)
```
User Management:     manage_users, manage_roles, manage_organizations
Facility:            manage_facilities, view_all_facilities, create_facilities,
                     update_facilities, delete_facilities
Zone:                manage_zones
Enforcement:         create_violations, view_all_violations, issue_fines,
                     manage_appeals, view_audit_logs
Data:                view_all_telemetry, view_all_sensors, view_all_alerts,
                     export_data
System:              system_settings, backup_restore, manage_integrations
```

#### EPA Authority (16 permissions)
```
Facility:            manage_facilities, view_all_facilities, create_facilities,
                     update_facilities, delete_facilities, manage_zones
Enforcement:         create_violations, view_all_violations, issue_fines,
                     manage_appeals, view_audit_logs
Data:                view_all_telemetry, view_all_sensors, view_all_alerts,
                     export_data
```

#### Enforcement Officer (6 permissions)
```
Enforcement:         create_violations, view_all_violations
Data:                view_all_facilities, view_all_telemetry, view_all_sensors,
                     view_all_alerts
```

#### Facility Owner (8 permissions)
```
Facility:            view_own_facilities, update_own_facilities,
                     manage_own_sensors
Users:               manage_own_users
Data:                view_own_telemetry, view_own_sensors, view_own_alerts,
                     view_own_violations
Appeals:             submit_appeals
```

#### Facility Manager (7 permissions)
```
Facility:            view_own_facilities, update_own_facilities,
                     manage_own_sensors
Data:                view_own_telemetry, view_own_sensors, view_own_alerts,
                     view_own_violations
Appeals:             submit_appeals
```

### Permission Categories
| Category | Permissions |
|----------|------------|
| **User Management** | manage_users, manage_roles, manage_organizations, manage_own_users |
| **Facility Management** | manage_facilities, view_all_facilities, create_facilities, update_facilities, delete_facilities, view_own_facilities, update_own_facilities |
| **Zone Management** | manage_zones |
| **Enforcement** | create_violations, view_all_violations, issue_fines, manage_appeals, view_own_violations, submit_appeals |
| **Telemetry** | view_all_telemetry, view_all_sensors, view_own_telemetry, view_own_sensors, manage_own_sensors |
| **Alerts** | view_all_alerts, view_own_alerts |
| **Data & Reports** | export_data, view_audit_logs |
| **System** | system_settings, backup_restore, manage_integrations |

---

## Key Features by Role

### Navigation Menu Per Role

Each role gets a tailored sidebar menu loaded from `NAV_ITEMS` in `src/utils/permissions.js`:

| Role | Items | Menu |
|------|-------|------|
| **Super Admin** | 17 |  Admin Dashboard, User Management, Organizations, Role Permissions, Appeal Management, Enforcement Dashboard, Violations, Fine Management, Regulatory Reports,  Sensor Network, Historical Data, My Identity, Settings, Help & FAQ |
| **EPA Authority** | 12 | Enforcement Dashboard, Violations, Appeal Management, Fine Management, Regulatory Reports,  Sensor Network,  My Identity, Settings, Help & FAQ |
| **Enforcement Officer** | 10 |  Enforcement Dashboard, Violations, Appeal Management,  Sensor Network, My Identity, Settings, Help & FAQ |
| **Facility Owner** | 10 | My Facility, My Violations, My Appeals, Historical Data, Facility Managers, Sensor Network, My Identity, Settings, Help & FAQ |
| **Facility Manager** | 9 | Dashboard, Violations, My Appeals, Historical Data, Sensor Network, My Identity, Settings, Help & FAQ |

### Route-to-View Mapping (App.jsx)

```
/login          → LoginPage
/dashboard      → DashboardPage          (Facility Manager PM stats dashboard)
/owner-dashboard→ OwnerDashboardPage     (Facility Owner AQI summary)
/admin-dashboard→ AdminDashboardPage     (Super Admin system overview)
/enforcement    → EnforcementDashboardPage
/violations     → ViolationsPage
/fines          → FinesPage
/alerts         → AlertsPage
/appeals        → AppealManagementPage   (EPA/Super Admin review)
/my-appeals     → MyAppealsPage          (Facility roles submit/check)
/sensors        → SensorsPage            (Device network + registration)
/historical     → HistoricalDataPage     (Full sensor readings table)
/regulatory     → RegulatoryReportsPage
/managers       → FacilityManagersPage   (Facility Owner only)
/profile        → ProfilePage
/settings       → SettingsPage           (Font size, dark mode)
/help           → HelpPage
/organizations  → OrganizationsPage      (Super Admin only)
/users          → UsersPage              (User management)
/zones          → ZonesPage              (Zone CRUD)
/permissions    → RolePermissionsPage    (Super Admin only)
```

### Default Landing Pages

On login, users are automatically routed based on role:
- `super_admin` → Admin Dashboard
- `facility_owner` → Owner Dashboard
- All others → Facility Dashboard

### Super Admin

- Full CRUD on facilities, zones, organizations, users
- View all telemetry data across all organizations
- Configure role permissions dynamically via the Role Permissions page
- View permission audit logs (who changed what, when)
- Access system settings
- **Historical data limit**: Unlimited

### EPA Authority

- Create and manage industrial facilities and zones
- Issue violations and fines for non-compliance
- Review and decide on facility appeals (Appeal Management page)
- View all telemetry and sensor data across all organizations
- Export system data to CSV
- **Historical data limit**: Unlimited

### Enforcement Officer

- Monitor air quality across all facilities (enforcement dashboard)
- Create violation tickets based on sensor data
- View all facilities and telemetry (read-only for raw data; can create enforcement actions)
- **Historical data limit**: Unlimited

### Facility Owner

- **Owner Dashboard** with live AQI, active sensors count, latest temperature/humidity, violation summary, fine summary
- View own facility violations and fines
- Submit appeals for disputed violations via My Appeals page
- Register and manage sensor devices for own facilities
- Manage facility managers under own organization (invite, edit, deactivate)
- **Historical data limit**: 365 days (1 year)

### Facility Manager

- **Facility Dashboard** with PM1.0/PM2.5/PM10/CO/NO₂/NH₃ stats, 24h trend chart
- Historical data table with all sensor readings, AQI, compliance status
- View own violations and submit appeals
- Manage own sensors (read/update only)
- **Historical data limit**: 30 days

---

## Data Flow

### 1. Sensor Data Ingestion Flow

```
ESP32 Boot
  │
  ├─1─ Connect WiFi
  ├─2─ Auto-register device (POST /api/telemetry/devices/auto-register/)
  │     └─ Backend creates SensorDevice record with unique secret
  ├─3─ 30-second sensor warmup
  │
  └─4─ Every 30 seconds:
        ├─ Read MQ-135 ADC (GPIO34) → voltage → resistance
        ├─ Read MQ-7 ADC (GPIO35) → voltage → resistance
        ├─ Read DHT22 (GPIO4) → temperature, humidity
        ├─ Read PMS5003 (UART2: RX16, TX17) → PM1.0, PM2.5, PM10
        └─ POST JSON to /api/telemetry/hardware/sensor-data/
             Headers: X-Device-ID, X-Device-Secret
```

### 2. Backend Processing Pipeline

```
hardware_sensor_data view:
  │
  ├─ Authenticate device (X-Device-ID + X-Device-Secret)
  ├─ Auto-register if not registered
  ├─ Validate serializer
  │
  ├─ [Gas Conversion] Raw ADC/Resistance → Gas Concentrations
  │   ├─ MQ-135: ratio = Rs/10000Ω → NO₂ (ppb), CO (ppm), NH₃ (ppm)
  │   │   └─ gas = A × ratio^B  (power-law from datasheet)
  │   └─ MQ-7:  ratio = Rs/10000Ω → CO (ppm)
  │
  ├─ [PM Strategy]
  │   ├─ IF PMS5003 sent real PM → use directly (has_real_pm guard)
  │   └─ IF PMS5003 offline → estimate PM2.5 from gas mixture
  │       └─ total = NO₂×0.3 + CO×0.3 + NH₃×0.2 + MQ7_CO×0.2
  │           PM2.5 = total × 1.2
  │
  ├─ [AQI Calculation] US EPA breakpoint formula
  │   └─ Linear interpolation between PM2.5 breakpoints → AQI (0-500)
  │
  ├─ [PEQS Compliance]
  │   ├─ PM2.5 > 75 µg/m³ → violation
  │   ├─ PM10 > 150 µg/m³ → violation
  │   ├─ CO > 10 ppm → violation
  │   └─ NO₂ > 80 ppb → violation
  │
  ├─ [Data Quality Validation]
  │   └─ Score based on valid/total reading ratio (excellent/good/fair/poor)
  │
  ├─ [Device Status]
  │   └─ update_last_seen() only if sensors return plausible data
  │       (MQ resistance 500-500kΩ range OR valid PMS5003 reading)
  │
  └─ Save GasReading → return response
```

### 3. Online/Offline Determination

```
Sensors disconnected → MQ resistance outside 500-500kΩ range
                    → PMS5003 returns no valid reading
                    → update_last_seen() SKIPPED
                    → last_seen stays at old timestamp

is_online() check:
  now - last_seen < 65 seconds → 🟢 Online
  now - last_seen ≥ 65 seconds → 🔴 Offline

65s = 2 telemetry cycles (2×30s) + 5s network buffer
```

### 5. Device Registration & Assignment Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     DEVICE LIFECYCLE                             │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1️⃣ AUTO-REGISTRATION (ESP32 first boot)                        │
│     ESP32 → POST /api/telemetry/devices/auto-register/          │
│              { device_id, device_secret }                        │
│     Backend → Creates SensorDevice with:                        │
│                - device_secret (32-char random)                  │
│                - is_active = true                                │
│                - last_seen = now                                 │
│                - facility_id = null (UNASSIGNED)                 │
│                                                                  │
│  2️⃣ MANUAL REGISTRATION (Admin/Facility Owner)                  │
│     User   → POST /api/telemetry/devices/register/              │
│              { device_id, device_name, facility_id, device_type }│
│     Backend → Creates SensorDevice with facility assignment     │
│                                                                  │
│  3️⃣ UNASSIGNED DEVICE DETECTION                                 │
│     GET /api/telemetry/devices/online-unassigned/               │
│     Scans for devices that:                                     │
│      - Have no facility_id assigned                             │
│      - Are online (last_seen within 65s)                        │
│      - Have sent telemetry data                                 │
│     → Shows in "Auto-Detected" section on Sensors page          │
│                                                                  │
│  4️⃣ DEVICE ASSIGNMENT                                           │
│     POST /api/telemetry/devices/<id>/assign/                    │
│              { facility_id }                                     │
│     → Links device to facility                                  │
│     → From this point, device's telemetry is scoped to facility │
│                                                                  │
│  5️⃣ FACILITY NAME DISPLAY                                       │
│     GET /api/telemetry/devices/ returns facility_name           │
│     (Backend looks up IndustrialFacility by facility_id)        │
│     → Sensors page shows "Main Factory" not UUID                │
│                                                                  │
│  6️⃣ DEVICE DECOMMISSIONING                                      │
│     DELETE /api/telemetry/devices/<id>/                         │
│     → Removes device from system (confirmation dialog)          │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 4. Violation → Fine → Appeal Flow

```
GasReading saved with violations[]
  │
  └─ check_and_create_violation_tickets()
       │
       ├─ For each violation:
       │   ├─ Create ViolationTicket
       │   ├─ calculate_penalty()
       │   │   └─ base × severity × duration × repeat_offense
       │   │       rounded to nearest 1000 PKR
       │   └─ Set payment_due_date = issued_at + 30 days
       │
       └─ Facility Owner can:
            ├─ View violation on dashboard
            ├─ Submit appeal (submit_appeals permission)
            │   └─ AppealProcess created → under_review
            │       └─ EPA reviews → schedules hearing → makes decision
            │           ├─ appeal_granted → penalty waived/reduced
            │           ├─ appeal_partially_granted → partial reduction
            │           └─ appeal_denied → penalty stands
            └─ Pay fine (payment_status: pending → paid)
```

---

## Sensor Hardware Configuration

### ESP32 Pin Map

| Sensor | Pin | Protocol | Details |
|--------|-----|----------|---------|
| MQ-135 | GPIO34 | Analog (ADC) | 11dB attenuation, 3.3V reference |
| MQ-7 | GPIO35 | Analog (ADC) | 11dB attenuation, 3.3V reference |
| PMS5003 | RX16, TX17 | UART2, 9600 baud | 32-byte frame, checksum validated |
| DHT22 | GPIO4 (D4) | One-wire digital | Temp + Humidity every cycle |

### ESP32 Payload (JSON)

```json
{
  "device_id": "esp32_001",
  "sensor_node_id": "esp32_001",
  "mq135_raw_adc": 183,
  "mq135_voltage": 0.147,
  "mq135_resistance": 213770.5,
  "mq7_raw_adc": 2960,
  "mq7_voltage": 2.385,
  "mq7_resistance": 3834.46,
  "temperature": 37.0,
  "humidity": 38.6,
  "pm25": 70,
  "pm10": 103,
  "pm1_0": 178
}
```

### Key Design Decisions
- **Raw data transmission preferred**: ESP32 sends raw ADC/voltage/resistance only. All conversion to ppm/ppb happens in the backend. This keeps firmware simple and allows calibration changes without re-flashing.
- **Real PM over estimation**: When PMS5003 provides real PM data, the backend uses it directly. Gas-based PM estimation only activates when PMS5003 is disconnected or fails.
- **No local AQI computation**: AQI is calculated server-side to maintain a single source of truth.

---

## Backend Processing Pipeline

### Gas Conversion Formulas

| Sensor | Gas | Formula | Output Range |
|--------|-----|---------|-------------|
| MQ-135 | NO₂ | `100 × (Rs/10000)^(-1.5)` | 0.1 - 1000 ppb |
| MQ-135 | CO | `50 × (Rs/10000)^(-1.7)` | 0.1 - 100 ppm |
| MQ-135 | NH₃ | `75 × (Rs/10000)^(-1.6)` | 0.1 - 100 ppm |
| MQ-7 | CO | `25 × (Rs/10000)^(-1.5)` | 0.1 - 100 ppm |

Where `Rs` is the sensor resistance in Ohms (calculated from voltage divider with 10kΩ reference).

### PM2.5 Estimation (Gas-Based Fallback)

When PMS5003 is offline, PM2.5 is estimated from gas readings:
```
no2_ppm = NO₂_ppb / 1000
total = no2_ppm × 0.3 + MQ135_CO × 0.3 + NH₃ × 0.2 + MQ7_CO × 0.2
PM2.5 = total × 1.2
```

### AQI Breakpoints (US EPA Standard)

| PM2.5 Range (µg/m³) | AQI Range | Category |
|---------------------|-----------|----------|
| 0.0 - 12.0 | 0 - 50 | Good |
| 12.1 - 35.4 | 51 - 100 | Moderate |
| 35.5 - 55.4 | 101 - 150 | Unhealthy for Sensitive |
| 55.5 - 150.4 | 151 - 200 | Unhealthy |
| 150.5 - 250.4 | 201 - 300 | Very Unhealthy |
| 250.5 - 500.0 | 301 - 500 | Hazardous |

Formula: `AQI = ((AQI_high - AQI_low) / (PM_high - PM_low)) × (PM - PM_low) + AQI_low`

### PEQS Thresholds (Punjab Standards)

| Parameter | Limit | Averaging Period |
|-----------|-------|-----------------|
| PM2.5 | 75 µg/m³ | 24-hour |
| PM10 | 150 µg/m³ | 24-hour |
| CO | 10 ppm | 8-hour |
| NO₂ | 80 ppb | 1-hour |

---

## Compliance & Enforcement

### Automated Violation Detection

A background scheduler (`violation_detector.py`, APScheduler) runs every **5 minutes**:

1. Queries `GasReading` documents from the last 5 minutes where `violation_severity ≠ 'none'`
2. For each reading, iterates over the `violations[]` array (e.g., `['pm25', 'pm10', 'co', 'no2']`)
3. Maps short violation names to full types (`pm25` → `pm25_exceeded`)
4. Checks if an open ticket already exists for that facility + violation type (dedup)
5. Creates a `ViolationTicket` with:
   - Auto-generated ticket number: `AUTO-YYYYMMDDHHMMSS-{reading_id[:8]}`
   - Facility ID, name, organization
   - Actual reading value and severity level
   - Status `open`, source `auto_detected`
6. Marks reading as processed via `reading.metadata['violation_ticket_created'] = True`

```python
# From violation_detector.py
scheduler.add_job(
    check_and_create_violation_tickets,
    'interval', minutes=5,
    id='violation_detection',
    replace_existing=True
)
```

### Violation Severity Classification

| Violations Count | Severity | Multiplier |
|-----------------|----------|------------|
| 0 | none | — |
| 1-2 | minor | 1.0× |
| 3-4 | major | 2.0× |
| 5+ | critical | 3.0× |

### Fine Calculation System

#### Database-Driven Configuration (`FineConfiguration` model)

Fine amounts are stored in MongoDB (not hardcoded), allowing Super Admins to adjust penalties via the API without code changes:

| Violation Type | Base Penalty (PKR) |
|---------------|-------------------|
| pm25_exceeded | 50,000 |
| pm10_exceeded | 30,000 |
| co_exceeded | 25,000 |
| no2_exceeded | 35,000 |
| voc_exceeded | 40,000 |
| license_expired | 100,000 |
| sensor_offline | 20,000 |
| data_tampering | 200,000 |
| unauthorized_discharge | 150,000 |
| other | 25,000 |

#### Multiplier Logic

```
Fine = base_penalty × severity_multiplier × duration_multiplier × repeat_offense_multiplier

severity_multiplier:
  minor=1.0, moderate=1.5, major=2.0, critical=3.0

duration_multiplier (based on threshold % exceeded):
  >200% → 2.0,  >150% → 1.5,  >125% → 1.25,  else → 1.0

repeat_offense_multiplier (based on prior violations):
  ≥3 priors → 1.5,  ≥2 priors → 1.2,  else → 1.0

Final amount: rounded to nearest 1,000 PKR, due in 30 days
```

#### Fine Calculation API

```
GET  /api/enforcement/config/fines/           → Get all fine configurations
PUT  /api/enforcement/config/fines/update/    → Update single config
PUT  /api/enforcement/config/fines/bulk-update/→ Bulk update
POST /api/enforcement/violations/calculate-fine/ → Preview calculation
POST /api/enforcement/violations/<id>/mark-paid/ → Mark violation as paid
```

### Violation Ticket Lifecycle

```
open → under_review → appealed → resolved → closed
  │         │            │
  │         │            └─ AppealProcess states:
  │         │                submitted → under_review → additional_info_requested
  │         │                → hearing_scheduled → in_deliberation → decision_made → closed
  │         │                (or withdrawn at any point)
  │         │
  │         └─ Facility acknowledges → payment pending → paid/waived/disputed
  │
  └─ EPA issues fine → 30-day payment window
```

### Appeal Decisions

| Decision | Effect |
|----------|--------|
| `appeal_granted` | Penalty waived completely |
| `appeal_partially_granted` | Penalty reduced (calculates reduction %) |
| `appeal_denied` | Penalty stands |
| `appeal_dismissed` | Appeal dismissed on procedural grounds |
| `remanded_for_reconsideration` | Sent back for further review |

### Enforcement Actions (Beyond Fines)

| Action Type | Description |
|------------|-------------|
| warning | Formal written warning |
| fine | Monetary penalty |
| suspension | License suspended for N days |
| revocation | License permanently revoked |
| shutdown | Facility ordered to cease operations |
| corrective_order | Mandatory corrective actions with 30-day deadline |
| legal_action | Legal proceedings initiated |
| public_notice | Public disclosure of violation |

### Payment Tracking

- Payment due date: `issued_at + 30 days`
- Payment statuses: `pending`, `partially_paid`, `paid`, `waived`, `disputed`
- Late fee: 2% per month after 7-day grace period (configurable)
- Overdue tracking: `is_payment_overdue()` method on `ViolationTicket`
- Payment history stored in ticket metadata

---

## API Endpoints

### Telemetry (`/api/telemetry/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/dashboard/` | JWT | Dashboard stats (24h summary) |
| GET/POST | `/` | JWT | List/create telemetry readings |
| GET/PUT/DELETE | `/<uuid>/` | JWT | Single reading CRUD |
| POST | `/hardware/sensor-data/` | Device headers | ESP32 data ingestion |
| POST | `/devices/register/` | JWT | Manual device registration |
| POST | `/devices/auto-register/` | None | ESP32 auto-registration |
| GET | `/devices/` | JWT | List all sensor devices |
| DELETE | `/devices/<id>/` | JWT | Delete sensor device |
| GET | `/devices/online-unassigned/` | JWT | Auto-detect unassigned devices |
| POST | `/devices/<id>/assign/` | JWT | Assign device to facility |

### Accounts (`/api/accounts/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/register/` | None | User registration |
| POST | `/login/` | None | JWT login (returns access + refresh tokens) |
| POST | `/logout/` | JWT | Session logout |
| GET | `/profile/` | JWT | Get user profile |
| PUT | `/profile/update/` | JWT | Update profile |
| POST | `/profile/change-password/` | JWT | Change password |
| GET | `/organization/users/` | JWT | Users in own organization |
| GET | `/organization/my-organization/` | JWT | Own organization details |
| GET | `/sessions/` | JWT | Active user sessions |
| GET | `/admin/users/` | SuperAdmin | List all users |
| POST | `/admin/users/create/` | SuperAdmin | Create user |
| GET/PUT/DELETE | `/admin/users/<user_id>/` | SuperAdmin | Manage single user |
| GET | `/admin/stats/` | SuperAdmin | System statistics |
| GET/POST | `/admin/organizations/` | SuperAdmin | List/create organizations |
| GET/PUT/DELETE | `/admin/organizations/<org_id>/` | SuperAdmin | Manage organization |
| GET | `/managers/` | Facility Owner | List facility managers |
| POST | `/managers/invite/` | Facility Owner | Invite facility manager |
| GET/PUT/DELETE | `/managers/<manager_id>/` | Facility Owner | Manage facility manager |
| GET | `/admin/permissions/` | SuperAdmin | List all available permissions |
| GET | `/admin/permissions/roles/` | SuperAdmin | Get all role permissions |
| GET | `/admin/permissions/roles/<role>/` | SuperAdmin | Get specific role permissions |
| PUT | `/admin/permissions/roles/<role>/update/` | SuperAdmin | Update role permissions (with audit log) |
| GET | `/admin/permissions/audit/` | SuperAdmin | Permission change audit logs |
| POST | `/admin/permissions/seed/` | SuperAdmin | Seed default permissions |
| * | `/audit/` | SuperAdmin | Audit logging endpoints |

### Facilities (`/api/facilities/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET/POST | `/` | JWT | List/create facilities |
| GET/PUT/DELETE | `/<id>/` | JWT | Single facility CRUD |
| GET/POST | `/zones/` | JWT | List/create zones |
| GET/PUT/DELETE | `/zones/<zone_id>/` | JWT | Zone detail |

### Enforcement (`/api/enforcement/`)

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/violations/` | JWT | List violation tickets (scoped to role) |
| POST | `/violations/create/` | JWT | Create violation ticket |
| GET | `/violations/<id>/` | JWT | Ticket detail |
| PUT | `/violations/<id>/update/` | JWT | Update ticket |
| DELETE | `/violations/<id>/delete/` | JWT | Delete ticket |
| POST | `/violations/<id>/approve/` | JWT | Approve violation (EPA) |
| POST | `/violations/<id>/reject/` | JWT | Reject violation (EPA) |
| POST | `/violations/<id>/mark-paid/` | JWT | Mark as paid |
| GET | `/violations/<id>/timeline/` | JWT | Violation timeline |
| POST | `/violations/calculate-fine/` | JWT | Preview fine calculation |
| GET | `/violations/overdue/` | JWT | Get overdue violations |
| GET | `/appeals/` | JWT | List appeals |
| POST | `/appeals/create/` | JWT | Submit appeal |
| GET | `/appeals/<id>/` | JWT | Appeal detail |
| PUT | `/appeals/<id>/update/` | JWT | Update appeal |
| POST | `/appeals/<id>/approve/` | JWT | Approve appeal |
| POST | `/appeals/<id>/reject/` | JWT | Reject appeal |
| GET | `/appeals/<id>/timeline/` | JWT | Appeal timeline |
| GET | `/enforcement-actions/` | JWT | List enforcement actions |
| POST | `/enforcement-actions/create/` | JWT | Create action |
| GET | `/enforcement-actions/<id>/` | JWT | Action detail |
| PUT | `/enforcement-actions/<id>/update/` | JWT | Update action |
| POST | `/enforcement-actions/<id>/verify-compliance/` | JWT | Verify compliance |
| GET | `/statistics/violations/` | JWT | Violation statistics |
| GET | `/statistics/enforcement/` | JWT | Enforcement summary |
| GET | `/reports/regulatory/` | JWT | Regulatory report |
| GET | `/reports/export-csv/` | JWT | Export violations CSV |
| GET | `/alerts/` | JWT | Zone alerts |
| GET | `/zones/compliance-summary/` | JWT | Zone compliance overview |
| GET | `/config/fines/` | JWT | Get fine configurations |
| PUT | `/config/fines/update/` | SuperAdmin | Update single fine config |
| PUT | `/config/fines/bulk-update/` | SuperAdmin | Bulk update fines |

---

## Frontend Pages

| Page | Route | Access | Key Data |
|------|-------|--------|----------|
| **Login** | `/login` | Public | JWT authentication |
| **Facility Dashboard** | `/dashboard` | Facility Owner/Manager | PM1.0/2.5/10, CO, NO₂, NH₃, Temp, Humidity, AQI trend |
| **Owner Dashboard** | `/owner-dashboard` | Facility Owner | AQI, Active Sensors, Violations, Fines, Temp, Humidity |
| **Historical Data** | `/historical` | Facility roles | Full sensor readings table with AQI & compliance |
| **Sensor Network** | `/sensors` | All authenticated | Device list, registration, assignment, status |
| **Violations** | `/violations` | All authenticated | Violation tickets with filtering |
| **Appeals** | `/appeals` | Facility roles + EPA | Appeal submission & review |
| **Fines** | `/fines` | Facility roles + EPA | Fine payment & tracking |
| **Organizations** | `/organizations` | SuperAdmin | Organization CRUD |
| **Users** | `/users` | Facility Owner + Admin | User management |
| **Role Permissions** | `/role-permissions` | SuperAdmin | Permission matrix editing |
| **Settings** | `/settings` | SuperAdmin | System configuration |
| **Profile** | `/profile` | All authenticated | User profile settings |

---

## Configuration Reference

### ESP32 Firmware (`esp32newcode.ino`)

| Config | Value | Description |
|--------|-------|-------------|
| `ssid` / `password` | WiFi credentials | Network connection |
| `apiBaseUrl` | `http://192.168.100.62:8000` | Backend server URL |
| `deviceId` | `esp32_001` | Unique device identifier |
| `deviceSecret` | `test_secret_123` | Auto-registration secret |
| `TELEMETRY_INTERVAL` | `30000` ms | Data send interval |
| `MQ135_PIN` | `34` | MQ-135 analog input |
| `MQ7_PIN` | `35` | MQ-7 analog input |
| `DHT_PIN` | `4` | DHT22 data pin (D4) |
| `DHT_TYPE` | `DHT22` | Sensor type (or DHT11) |
| `PMS_RX` / `PMS_TX` | `16` / `17` | PMS5003 UART pins |

### Django Settings (`core/settings.py`)

| Config | Value | Description |
|--------|-------|-------------|
| `TIME_ZONE` | `Asia/Karachi` | Pakistan Standard Time (UTC+5) |
| `USE_TZ` | `True` | Timezone-aware datetimes |
| Database | MongoDB via MongoEngine | Document database |

### Backend Server

```bash
cd airtoxx-backend
python manage.py runserver 0.0.0.0:8000
```

### Frontend Build

```bash
cd airtox-frontend
npm install
npm start        # Development
npm run build    # Production
```

---

## Database Collections

| Collection | Model | Purpose |
|-----------|-------|---------|
| `users` | User | Authentication and profiles |
| `organizations` | Organization | Multi-tenant isolation |
| `industrial_facilities` | IndustrialFacility | Monitored locations |
| `zones` | Zone | Geographic groupings |
| `sensor_devices` | SensorDevice | ESP32 device registry |
| `gas_readings` | GasReading | Telemetry time-series data |
| `sensor_calibrations` | SensorCalibration | Calibration records |
| `sensor_health` | SensorHealth | Device health metrics |
| `violation_tickets` | ViolationTicket | Compliance violations |
| `appeal_processes` | AppealProcess | Violation appeals |
| `enforcement_actions` | EnforcementAction | Regulatory actions |
| `fine_configurations` | FineConfiguration | Penalty configuration |
| `role_permissions` | RolePermission | RBAC permission sets |
| `permission_audit_logs` | PermissionAuditLog | Permission change history |

---

## Key Architectural Decisions

1. **MongoDB over SQL**: Schema flexibility for heterogeneous sensor data; no migrations needed for new fields
2. **Raw data transmission**: ESP32 never computes gas concentrations — backend is single source of truth
3. **Device auto-registration**: ESP32 self-registers on first boot via unique device ID + secret
4. **Two-miss offline rule**: 65-second threshold (2 × 30s cycles + 5s buffer) prevents flicker between online/offline states
5. **Naive UTC → Pakistan time**: Serializer converts all timestamps to Asia/Karachi (UTC+5) with ISO offset for frontend
6. **PMS5003 data priority**: Real PM readings always override gas-based estimation when available
7. **Configurable fine system**: Fine amounts stored in database, updatable by SuperAdmin without code changes

---

## ML / AI Service

The `ml_service` app provides two AI capabilities using trained XGBoost models:

### 1. AQI Forecasting (`predict_aqi`)

- Uses last 50 readings from a facility
- Predicts AQI for up to `hours_ahead` (default 24 hours)
- Features: PM2.5, PM10, CO, NO₂, TVOC, eCO₂, temperature, humidity, pressure, battery, hour of day, weekday
- Model: `aqi_prediction_model.json` (XGBoost) + `aqi_scaler.json`
- Adds Gaussian noise for realistic hourly variance
- Clamped to 0-500 AQI range

### 2. Anomaly Detection (`detect_anomalies`)

- Uses Isolation Forest model (`anomaly_detection_model.joblib`)
- Detects anomalous sensor readings in real-time
- Returns: reading_id, timestamp, anomaly_score, severity (0.0-1.0), pm25, co, no2, tvoc
- Features: PM2.5, PM10, MQ-7 CO, MQ-135 NO₂, TVOC, eCO₂, temperature, humidity, pressure

### Training

Models are trained via `ml_service/xgboost_trainer.py`. Saved models are stored in `ml_service/saved_models/` directory.

---

## Permission Enforcement System

The system has **two layers** of permission enforcement:

### Layer 1: Database (RolePermission collection)

Permissions are stored as documents in MongoDB. The `seed_default_permissions()` function in `accounts/permission_views.py` creates the 5 system roles with their default permission sets. The Super Admin can modify these dynamically through the Role Permissions page.

### Layer 2: Code-Level Enforcement (`accounts/permissions.py`)

```python
ROLE_CONFIG = {
    'super_admin':        { can_edit_data: True,  max_historical_days: None },
    'epa_authority':      { can_edit_data: True,  max_historical_days: None },
    'enforcement_officer':{ can_edit_data: True,  max_historical_days: None },
    'facility_owner':     { can_edit_data: False, max_historical_days: 365 },
    'facility_manager':   { can_edit_data: False, max_historical_days: 30  },
}
```

**Permission classes:**
- `ReadOnlyForFacilityRoles` — Facility roles get GET only; admin/EPA can write
- `CanManageFines` — Only super_admin & epa_authority can manage fines
- `CanCreateViolations` — Only super_admin & epa_authority
- `IsSuperAdmin` — Exclusive super_admin access

**Decorators:**
- `@read_only_for_facility_roles` — Blocks POST/PUT/DELETE for facility roles
- `@require_role(['role1', 'role2'])` — Checks user has one of the specified roles

### Historical Data Limits

The `enforce_historical_limit()` function clamps query date ranges:
- Super Admin / EPA / Enforcement Officer: **Unlimited**
- Facility Owner: **365 days**
- Facility Manager: **30 days**

### Audit Logging

Every permission change is tracked in `PermissionAuditLog`:
- Old vs new permissions (list diff)
- Who made the change (user ID, name, role)
- Timestamp, reason, IP address

---

## Timezone Handling

All timestamps in the database are stored as **naive UTC datetimes**. Conversion to Pakistan Standard Time (UTC+5) happens at the serializer layer:

```python
# telemetry/serializers.py
PAKISTAN_TZ = dt_timezone(timedelta(hours=5))

def to_representation(self, instance):
    data = super().to_representation(instance)
    if instance.timestamp:
        aware_utc = instance.timestamp.replace(tzinfo=dt_timezone.utc)
        aware_pkt = aware_utc.astimezone(PAKISTAN_TZ)
        data['timestamp'] = aware_pkt.isoformat()  # includes +05:00 offset
    return data
```

This ensures the frontend receives timestamps like `2025-05-23T20:24:38+05:00` which JavaScript's `new Date()` correctly parses as Pakistan time.

---

*Document generated from live codebase analysis. Last updated: May 2026.*
