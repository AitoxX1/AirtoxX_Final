# AirToxX - User Credentials & System Guide

## 📋 Test Login Credentials

These credentials are created by the database seeder script (`seed_database_standalone.py`).

---

## 🔐 User Accounts

### Super Admin

| Field | Value |
|-------|-------|
| **Email** | `superadmin@airtoxx.com` |
| **Password** | `Admin@123` |
| **Role** | `super_admin` |
| **Name** | System Administrator |
| **Organization** | PEPA (Punjab Environmental Protection Agency) |
| **Access Level** | Full system access - all organizations, all features |

---

### EPA Authority

| Field | Value |
|-------|-------|
| **Email** | `epa.director@pepa.gov.pk` |
| **Password** | `EPA@2024` |
| **Role** | `epa_authority` |
| **Name** | Ahmad Khan |
| **Organization** | PEPA |
| **Access Level** | View/manage all organizations, create violations, approve/reject appeals, view enforcement dashboard |

---

### Enforcement Officer

| Field | Value |
|-------|-------|
| **Email** | `enforcement.officer@pepa.gov.pk` |
| **Password** | `Officer@2024` |
| **Role** | `enforcement_officer` |
| **Name** | Fatima Ali |
| **Organization** | PEPA |
| **Access Level** | View all violations, create enforcement actions, manage fines, monitor compliance |

---

### Facility Owners

#### 1. Lahore Industrial Zone Authority (LIZA)

| Field | Value |
|-------|-------|
| **Email** | `owner@liza.com.pk` |73679f01-f393-4c14-a48d-df0e5b388740
| **Password** | `Owner@123` |
| **Role** | `facility_owner` |
| **Name** | Muhammad Hassan |
| **Organization** | LIZA |
| **Access Level** | View own organization's facilities, violations, fines, submit appeals |

#### 2. Faisalabad Textile Mills Corporation (FTMC)

| Field | Value |
|-------|-------|
| **Email** | `owner@ftmc.com.pk` |
| **Password** | `c` |
| **Role** | `facility_owner` |
| **Name** | Usman Raza |
| **Organization** | FTMC |
| **Access Level** | View own organization's facilities, violations, fines, submit appeals |

#### 3. Rawalpindi Chemical Industries (RCI)

| Field | Value |
|-------|-------|
| **Email** | `owner@rci.com.pk` |
| **Password** | `Owner@123` |
| **Role** | `facility_owner` |
| **Name** | Bilal Sheikh |
| **Organization** | RCI |
| **Access Level** | View own organization's facilities, violations, fines, submit appeals |

---

### Facility Managers

#### 1. LIZA - Manager 1

| Field | Value |
|-------|-------|
| **Email** | `manager1@liza.com.pk` |
| **Password** | `Manager@123` |
| **Role** | `facility_manager` |
| **Name** | Ali Raza |
| **Organization** | LIZA |
| **Access Level** | Manage facilities, view violations, submit appeals |

#### 2. LIZA - Manager 2

| Field | Value |
|-------|-------|
| **Email** | `manager2@liza.com.pk` |
| **Password** | `Manager@123` |
| **Role** | `facility_manager` |
| **Name** | Zain Malik |
| **Organization** | LIZA |
| **Access Level** | Manage facilities, view violations, submit appeals |

#### 3. FTMC - Manager

| Field | Value |
|-------|-------|
| **Email** | `manager@ftmc.com.pk` |
| **Password** | `Manager@123` |
| **Role** | `facility_manager` |
| **Name** | Hamza Ahmed |
| **Organization** | FTMC |
| **Access Level** | Manage facilities, view violations, submit appeals |

#### 4. RCI - Manager

| Field | Value |
|-------|-------|
| **Email** | `manager@rci.com.pk` |
| **Password** | `Manager@123` |
| **Role** | `facility_manager` |
| **Name** | (See seeder file) |
| **Organization** | RCI |
| **Access Level** | Manage facilities, view violations, submit appeals |

---

## 📊 Quick Reference Table

| Role | Email | Password | Access Level |
|------|-------|----------|--------------|
| **Super Admin** | `superadmin@airtoxx.com` | `Admin@123` | Full System |
| **EPA Authority** | `epa.director@pepa.gov.pk` | `EPA@2024` | All Organizations |
| **Enforcement Officer** | `enforcement.officer@pepa.gov.pk` | `Officer@2024` | Enforcement Actions |
| **Facility Owner (LIZA)** | `owner@liza.com.pk` | `Owner@123` | Own Organization |
| **Facility Owner (FTMC)** | `owner@ftmc.com.pk` | `Owner@123` | Own Organization |
| **Facility Owner (RCI)** | `owner@rci.com.pk` | `Owner@123` | Own Organization |
| **Facility Manager (LIZA 1)** | `manager1@liza.com.pk` | `Manager@123` | Own Organization |
| **Facility Manager (LIZA 2)** | `manager2@liza.com.pk` | `Manager@123` | Own Organization |
| **Facility Manager (FTMC)** | `manager@ftmc.com.pk` | `Manager@123` | Own Organization |
| **Facility Manager (RCI)** | `manager@rci.com.pk` | `Manager@123` | Own Organization |

---

## 🎯 Role Permissions Matrix

| Permission | Super Admin | EPA Authority | Enforcement Officer | Facility Owner | Facility Manager |
|------------|-------------|---------------|---------------------|----------------|------------------|
| View All Organizations | ✅ | ✅ | ❌ | ❌ | ❌ |
| Create Organizations | ✅ | ❌ | ❌ | ❌ | ❌ |
| Manage All Users | ✅ | ❌ | ❌ | ❌ | ❌ |
| Create Violations | ✅ | ✅ | ✅ | ❌ | ❌ |
| Approve/Reject Violations | ✅ | ✅ | ❌ | ❌ | ❌ |
| View All Violations | ✅ | ✅ | ✅ | ❌ | ❌ |
| View Own Violations | ✅ | ✅ | ✅ | ✅ | ✅ |
| Submit Appeals | ❌ | ❌ | ❌ | ✅ | ✅ |
| Approve/Reject Appeals | ✅ | ✅ | ❌ | ❌ | ❌ |
| View All Appeals | ✅ | ✅ | ❌ | ❌ | ❌ |
| View Own Appeals | ✅ | ✅ | ✅ | ✅ | ✅ |
| Create Enforcement Actions | ✅ | ✅ | ✅ | ❌ |  |
| Verify Compliance | ✅ | ✅ | ✅ | ❌ | ❌ |
| Manage Fines | ✅ | ✅ | ✅ | ✅ | ✅ |
| View Fines | ✅ | ✅ | ✅ | ✅ | ✅ |
| Pay Fines | ❌ | ❌ | ❌ | ✅ | ✅ |
| Manage Facilities | ✅ | ✅ | ✅ | ✅ | ✅ |
| View Real-time Sensors | ✅ | ✅ | ❌ | ✅ | ✅ |
| Configure Fine Rates | ✅ | ❌ | ❌ | ❌ | ❌ |
| Export Reports | ✅ | ✅ | ✅ | ✅ | ✅ |
| View Alerts | ✅ | ✅ | ✅ | ✅ | ✅ |

---

## 🏗️ System Features by Module

### 1. **Authentication & Authorization**
- JWT-based authentication
- Role-based access control (RBAC)
- Permission checking on all endpoints
- Password hashing with bcrypt

### 2. **Organization Management**
- Create and manage organizations
- Assign facilities to organizations
- View organization hierarchy
- Multi-tenant data isolation

### 3. **Facility Management**
- CRUD operations for facilities
- Facility zones and areas
- Sensor node assignments
- Geographic location tracking

### 4. **User Management**
- Create users with specific roles
- Assign users to organizations
- Permission-based access control
- User profile management

### 5. **Sensor Telemetry**
- **Hardware Integration:**
  - ESP32 with MQ-7 (CO sensor) and MQ-135 (multi-gas sensor)
  - Raw ADC readings converted to gas concentrations
  - Real-time data ingestion via REST API
  
- **Gas Measurements:**
  - **MQ-7:** Carbon Monoxide (CO) in ppm
  - **MQ-135:** NO₂, CO, NH₃, Alcohol, Benzene (ppm)
  
- **Derived Metrics:**
  - PM2.5 estimation (μg/m³) from gas concentrations
  - AQI calculation using EPA breakpoint tables
  - PEQS compliance checking (Pakistan Environmental Quality Standards)

- **API Endpoint:**
  - `POST /api/telemetry/hardware/sensor-data/`
  - Accepts raw ADC values, calculates concentrations server-side

### 6. **Violation Detection & Management**
- **Automatic Detection:**
  - Scheduled job runs every 5 minutes
  - Checks last 5 minutes of sensor readings
  - Compares against PEQS thresholds
  
- **Violation Types:**
  - `pm25_exceeded` - PM2.5 above PEQS limit
  - `pm10_exceeded` - PM10 above PEQS limit
  - `co_exceeded` - Carbon Monoxide above limit
  - `no2_exceeded` - Nitrogen Dioxide above limit
  - `voc_exceeded` - Volatile Organic Compounds above limit
  - `data_tampering` - Suspected sensor manipulation
  - `sensor_offline` - Device not transmitting data

- **Severity Levels:**
  - `critical` - Extremely high violation
  - `major` - Significantly above threshold
  - `moderate` - Moderately above threshold
  - `minor` - Slightly above threshold

- **Violation Ticket Workflow:**
  1. Auto-detected by system
  2. Created with unique ticket number (e.g., `VIO-2024-0021`)
  3. EPA Authority reviews
  4. Approve → Status: `verified`
  5. Reject → Status: `dismissed`
  6. Penalty calculated based on violation type and severity

### 7. **Appeal Management**
- **Appeal Submission (Facility Owner/Manager):**
  - Submit appeal against violation ticket
  - Provide appeal reason and description
  - Requested actions:
    - Dismiss ticket completely
    - Reduce penalty amount
    - Extend payment deadline
    - Modify corrective actions
    - Other (custom reason)
  
- **Appeal Review (EPA Authority):**
  - View all submitted appeals
  - Review appeal details and supporting evidence
  - Approve or reject appeals
  
- **Appeal Statuses:**
  - `submitted` - Appeal submitted by facility
  - `under_review` - EPA is reviewing
  - `additional_info_requested` - More information needed
  - `hearing_scheduled` - Formal hearing scheduled
  - `in_deliberation` - Decision being made
  - `decision_made` - Final decision made
  
- **Decision Outcomes:**
  - `appeal_granted` - Full approval
  - `appeal_partially_granted` - Partial approval
  - `appeal_denied` - Rejected
  - `appeal_dismissed` - Dismissed
  - `remanded_for_reconsideration` - Send back for review

- **Effects of Decision:**
  - **Approve:** Violation ticket status → `resolved`, penalty waived
  - **Reject:** Violation ticket status → `open`, penalty enforced

### 8. **Fine Management**
- **Dynamic Fine Calculation:**
  - Base penalty per violation type
  - Severity multipliers
  - Repeat offender multipliers
  - Compliance history adjustments
  
- **Fine Configuration:**
  - Configurable base penalties
  - Severity level multipliers
  - Bulk update capabilities
  
- **Fine Statuses:**
  - `pending` - Fine issued, awaiting payment
  - `paid` - Fine fully paid
  - `overdue` - Payment deadline passed
  - `disputed` - Under appeal
  - `waived` - Penalty waived after appeal
  
- **Payment Tracking:**
  - Payment reference numbers
  - Payment dates
  - Overdue monitoring

### 9. **Enforcement Actions**
- Create enforcement actions for violations
- Track corrective measures
- Verify compliance after actions
- Enforcement timeline tracking

### 10. **Alerts & Notifications**
- Real-time violation alerts
- Threshold breach notifications
- System status alerts
- Email notifications (configurable)

### 11. **Reporting & Analytics**
- Violation statistics
- Enforcement summary reports
- Regulatory compliance reports
- CSV export functionality
- Zone compliance summaries
- Historical data analysis

### 12. **Dashboard Views**
- **Super Admin Dashboard:**
  - System-wide statistics
  - All organizations overview
  - User management
  - Fine configuration
  
- **EPA Authority Dashboard:**
  - All violations across organizations
  - Appeal management
  - Enforcement actions
  - Compliance monitoring
  
- **Enforcement Officer Dashboard:**
  - Active violations
  - Enforcement actions
  - Fine collection tracking
  - Compliance verification
  
- **Facility Owner Dashboard:**
  - Own organization's facilities
  - Active violations
  - Fine status
  - Appeal tracking
  - Real-time sensor data
  
- **Facility Manager Dashboard:**
  - Assigned facilities
  - Violation notifications
  - Sensor monitoring
  - Appeal submission

---

## 📡 API Endpoints Overview

### Authentication
- `POST /api/auth/login/` - User login
- `POST /api/auth/logout/` - User logout
- `GET /api/auth/profile/` - Get user profile

### Organizations
- `GET /api/facilities/organizations/` - List organizations
- `POST /api/facilities/organizations/create/` - Create organization
- `GET /api/facilities/organizations/<id>/` - Get organization details

### Facilities
- `GET /api/facilities/facilities/` - List facilities
- `POST /api/facilities/facilities/create/` - Create facility
- `PUT /api/facilities/facilities/<id>/update/` - Update facility

### Telemetry
- `POST /api/telemetry/hardware/sensor-data/` - Submit sensor data

### Violations
- `GET /api/enforcement/violations/` - List violations
- `POST /api/enforcement/violations/create/` - Create violation
- `GET /api/enforcement/violations/<id>/` - Get violation details
- `POST /api/enforcement/violations/<id>/approve/` - Approve violation
- `POST /api/enforcement/violations/<id>/reject/` - Reject violation
- `POST /api/enforcement/violations/<id>/mark-paid/` - Mark fine paid
- `GET /api/enforcement/violations/<id>/timeline/` - Get timeline
- `GET /api/enforcement/violations/overdue/` - Get overdue violations

### Appeals
- `GET /api/enforcement/appeals/` - List appeals
- `POST /api/enforcement/appeals/create/` - Submit appeal
- `GET /api/enforcement/appeals/<id>/` - Get appeal details
- `POST /api/enforcement/appeals/<id>/approve/` - Approve appeal
- `POST /api/enforcement/appeals/<id>/reject/` - Reject appeal

### Fines
- `GET /api/enforcement/config/fines/` - Get fine configuration
- `PUT /api/enforcement/config/fines/update/` - Update fine rates
- `POST /api/enforcement/config/fines/bulk-update/` - Bulk update

### Reports
- `GET /api/enforcement/statistics/violations/` - Violation stats
- `GET /api/enforcement/statistics/enforcement/` - Enforcement summary
- `GET /api/enforcement/reports/regulatory/` - Regulatory reports
- `GET /api/enforcement/reports/export-csv/` - Export CSV

### Alerts
- `GET /api/enforcement/alerts/` - Get active alerts
- `GET /api/enforcement/zones/compliance-summary/` - Zone compliance

---

## 🚀 How to Use

### 1. Setup Database

```bash
cd airtoxx-backend
python seed_database_standalone.py
```

### 2. Start Backend Server

```bash
python manage.py runserver 0.0.0.0:8000
```

**Backend URLs:**
- API: `http://localhost:8000`
- API accessible from: `http://192.168.100.62:8000` (LAN)
- Allowed hosts: localhost, 127.0.0.1, 192.168.100.62, 0.0.0.0, mobile.xn--mgbaunf8hlu60j.com

### 3. Start Frontend Server

```bash
cd airtox-frontend
npm start
```

**Frontend URL:** `http://localhost:3000`

### 4. Login & Test

1. Navigate to: `http://localhost:3000`
2. Use credentials from the tables above
3. Different roles will see different dashboards and features
4. Test the complete workflow:
   - **Facility Owner:** View violations → Submit appeal
   - **EPA Authority:** Review appeal → Approve/Reject
   - **Enforcement Officer:** Monitor compliance → Verify actions

---

## 🔄 Complete Workflow Example

### Scenario: Air Quality Violation & Appeal Process

1. **Data Collection:**
   - ESP32 sensor at facility reads: PM2.5 = 85 μg/m³, CO = 12 ppm
   - Data sent to: `POST /api/telemetry/hardware/sensor-data/`

2. **Automatic Violation Detection:**
   - System checks PEQS thresholds every 5 minutes
   - PM2.5 exceeds limit (70 μg/m³ for industrial)
   - Violation ticket auto-created: `VIO-2024-0021`
   - Status: `open`, Severity: `major`
   - Penalty calculated: PKR 800,000

3. **EPA Review:**
   - EPA Authority sees violation in dashboard
   - Reviews sensor data and facility history
   - Approves violation → Status: `verified`

4. **Facility Appeal:**
   - Facility owner disputes violation
   - Submits appeal with reason: "Sensor malfunction"
   - Requests: "Dismiss ticket completely"
   - Appeal status: `submitted`

5. **Appeal Decision:**
   - EPA Authority reviews appeal
   - **Option A - Approve:**
     - Appeal status → `decision_made`
     - Decision → `appeal_granted`
     - Violation status → `resolved`
     - Penalty waived
   
   - **Option B - Reject:**
     - Appeal status → `decision_made`
     - Decision → `appeal_denied`
     - Violation status → `open`
     - Penalty enforced, payment deadline set

6. **Fine Payment (if rejected):**
   - Facility pays fine
   - Enforcement officer marks as paid
   - Violation status → `closed`
   - Payment reference recorded

---

## 📊 PEQS Compliance Thresholds

| Pollutant | Unit | Industrial Limit | Sensitive Area Limit |
|-----------|------|------------------|---------------------|
| PM2.5 | μg/m³ | 70 | 35 |
| PM10 | μg/m³ | 150 | 50 |
| CO | ppm | 9 | 4 |
| NO₂ | ppm | 1.5 | 0.5 |
| SO₂ | ppm | 2.5 | 0.5 |
| O₃ | ppm | 0.2 | 0.1 |

---

## 🔧 Technical Stack

### Backend
- **Framework:** Django 4.x with Django REST Framework
- **Database:** MongoDB with MongoEngine ODM
- **Authentication:** JWT (JSON Web Tokens)
- **Scheduler:** APScheduler for periodic tasks
- **API:** RESTful architecture

### Frontend
- **Framework:** React 18
- **Styling:** Tailwind CSS
- **State Management:** React Hooks + Context API
- **HTTP Client:** Axios
- **Icons:** Lucide React

### Hardware
- **Microcontroller:** ESP32
- **Sensors:** 
  - MQ-7 (Carbon Monoxide)
  - MQ-135 (Multi-gas: NO₂, CO, NH, Alcohol, Benzene)
- **Communication:** WiFi HTTP POST

---

## ️ Security Notice

⚠️ **These are test credentials for development only!**

- Do not use these passwords in production
- Change all passwords before deploying to production
- Implement password rotation policy
- Use strong, unique passwords for each user
- Enable two-factor authentication in production
- Use HTTPS in production
- Implement rate limiting
- Enable CORS properly for production domains
- Use environment variables for sensitive configuration

---

## 📞 Support & Documentation

- **API Documentation:** See endpoint details above
- **System Architecture:** Refer to design specifications
- **Hardware Integration:** See telemetry module documentation
- **Database Schema:** Check enforcement/models.py and telemetry/models.py

---

**Last Updated:** May 19, 2026  
**Source:** `seed_database_standalone.py`, system implementation  
**Environment:** Development/Testing Only  
**Version:** 2.0 - Complete System Guide
