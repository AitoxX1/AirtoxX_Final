"""
Django Management Command to seed AirToxX database with test data
Usage: python manage.py seed_data
"""

from django.core.management.base import BaseCommand
from datetime import datetime, timedelta
import random
import uuid


class Command(BaseCommand):
    help = 'Seed the AirToxX database with realistic test data for all dashboards'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear all existing data before seeding',
        )
        parser.add_argument(
            '--step',
            type=int,
            default=1,
            help='Start from specific step (1-11)',
        )

    def handle(self, *args, **options):
        clear_data = options['clear']
        start_step = options['step']
        
        self.stdout.write(self.style.SUCCESS('🌱 Starting AirToxX Database Seeding...'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        
        # Import models
        from accounts.models import User, Organization
        from facilities.models import IndustrialFacility, Zone, SensorNode, FacilityAlert, FacilityCompliance
        from telemetry.models import SensorDevice, GasReading, SensorCalibration, SensorHealth
        from enforcement.models import ViolationTicket, AppealProcess, EnforcementAction
        from accounts.password_utils import make_password
        
        # Clear existing data if requested
        if clear_data or start_step == 1:
            self.stdout.write(self.style.WARNING('\n⚠️  Clearing existing data...'))
            try:
                GasReading.objects.delete()
                self.stdout.write('  ✓ Cleared gas readings')
            except: pass
            
            try:
                ViolationTicket.objects.delete()
                self.stdout.write('  ✓ Cleared violation tickets')
            except: pass
            
            try:
                AppealProcess.objects.delete()
                self.stdout.write('  ✓ Cleared appeals')
            except: pass
            
            try:
                EnforcementAction.objects.delete()
                self.stdout.write('  ✓ Cleared enforcement actions')
            except: pass
            
            try:
                FacilityAlert.objects.delete()
                self.stdout.write('  ✓ Cleared facility alerts')
            except: pass
            
            try:
                SensorCalibration.objects.delete()
                self.stdout.write('  ✓ Cleared sensor calibrations')
            except: pass
            
            try:
                SensorNode.objects.delete()
                self.stdout.write('  ✓ Cleared sensor nodes')
            except: pass
            
            try:
                SensorDevice.objects.delete()
                self.stdout.write('  ✓ Cleared sensor devices')
            except: pass
            
            try:
                IndustrialFacility.objects.delete()
                self.stdout.write('  ✓ Cleared facilities')
            except: pass
            
            try:
                Zone.objects.delete()
                self.stdout.write('  ✓ Cleared zones')
            except: pass
            
            try:
                User.objects.delete()
                self.stdout.write('  ✓ Cleared users')
            except: pass
            
            try:
                Organization.objects.delete()
                self.stdout.write('  ✓ Cleared organizations')
            except: pass
            
            self.stdout.write(self.style.SUCCESS('✓ All data cleared successfully\n'))
        
        # ===========================
        # 1. CREATE ORGANIZATIONS
        # ===========================
        self.stdout.write('\n📋 Creating Organizations...')
        
        organizations_data = [
            {
                'name': 'Punjab Environmental Protection Agency',
                'code': 'PEPA-001',
                'org_type': 'epa',
                'email': 'admin@pepa.gov.pk',
                'phone': '+92-42-99203838',
                'address': '54-K, Model Town, Lahore, Punjab',
                'is_active': True,
                'verified': True
            },
            {
                'name': 'Lahore Industrial Zone Authority',
                'code': 'LIZA-002',
                'org_type': 'industrial',
                'email': 'info@liza.com.pk',
                'phone': '+92-42-35761234',
                'address': 'Industrial Estate, Kot Lakhpat, Lahore',
                'is_active': True,
                'verified': True
            },
            {
                'name': 'Faisalabad Textile Mills Consortium',
                'code': 'FTMC-003',
                'org_type': 'industrial',
                'email': 'contact@ftmc.com.pk',
                'phone': '+92-41-2651234',
                'address': 'Textile City, Faisalabad',
                'is_active': True,
                'verified': True
            },
            {
                'name': 'Rawalpindi Chemical Industries',
                'code': 'RCI-004',
                'org_type': 'industrial',
                'email': 'info@rci.com.pk',
                'phone': '+92-51-5551234',
                'address': 'Hattar Industrial Area, Rawalpindi',
                'is_active': True,
                'verified': True
            },
            {
                'name': 'Multan Steel Corporation',
                'code': 'MSC-005',
                'org_type': 'industrial',
                'email': 'admin@msc.com.pk',
                'phone': '+92-61-6541234',
                'address': 'Steel Town, Multan',
                'is_active': True,
                'verified': False
            }
        ]
        
        org_objects = []
        for org_data in organizations_data:
            existing = Organization.objects(code=org_data['code']).first()
            if not existing:
                org = Organization(**org_data)
                org.save()
                org_objects.append(org)
                self.stdout.write(f'  ✓ Created: {org.name}')
            else:
                org_objects.append(existing)
                self.stdout.write(f'  ⊙ Exists: {existing.name}')
        
        # ===========================
        # 2. CREATE USERS
        # ===========================
        self.stdout.write('\n👥 Creating Users...')
        
        users_data = [
            # Super Admin
            {
                'email': 'superadmin@airtoxx.com',
                'password': make_password('Admin@123'),
                'first_name': 'System',
                'last_name': 'Administrator',
                'role': 'super_admin',
                'organization_id': str(org_objects[0].id),
                'organization_name': org_objects[0].name,
                'is_active': True
            },
            # EPA Authority Users
            {
                'email': 'epa.director@pepa.gov.pk',
                'password': make_password('EPA@2024'),
                'first_name': 'Ahmad',
                'last_name': 'Khan',
                'role': 'epa_authority',
                'organization_id': str(org_objects[0].id),
                'organization_name': org_objects[0].name,
                'is_active': True
            },
            {
                'email': 'enforcement.officer@pepa.gov.pk',
                'password': make_password('Officer@2024'),
                'first_name': 'Fatima',
                'last_name': 'Ali',
                'role': 'enforcement_officer',
                'organization_id': str(org_objects[0].id),
                'organization_name': org_objects[0].name,
                'is_active': True
            },
            # Facility Owners
            {
                'email': 'owner@liza.com.pk',
                'password': make_password('Owner@123'),
                'first_name': 'Muhammad',
                'last_name': 'Hassan',
                'role': 'facility_owner',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'is_active': True
            },
            {
                'email': 'owner@ftmc.com.pk',
                'password': make_password('Owner@123'),
                'first_name': 'Usman',
                'last_name': 'Raza',
                'role': 'facility_owner',
                'organization_id': str(org_objects[2].id),
                'organization_name': org_objects[2].name,
                'is_active': True
            },
            {
                'email': 'owner@rci.com.pk',
                'password': make_password('Owner@123'),
                'first_name': 'Bilal',
                'last_name': 'Sheikh',
                'role': 'facility_owner',
                'organization_id': str(org_objects[3].id),
                'organization_name': org_objects[3].name,
                'is_active': True
            },
            # Facility Managers
            {
                'email': 'manager1@liza.com.pk',
                'password': make_password('Manager@123'),
                'first_name': 'Ali',
                'last_name': 'Raza',
                'role': 'facility_manager',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'is_active': True
            },
            {
                'email': 'manager2@liza.com.pk',
                'password': make_password('Manager@123'),
                'first_name': 'Zain',
                'last_name': 'Malik',
                'role': 'facility_manager',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'is_active': True
            },
            {
                'email': 'manager@ftmc.com.pk',
                'password': make_password('Manager@123'),
                'first_name': 'Hamza',
                'last_name': 'Ahmed',
                'role': 'facility_manager',
                'organization_id': str(org_objects[2].id),
                'organization_name': org_objects[2].name,
                'is_active': True
            },
            {
                'email': 'manager@rci.com.pk',
                'password': make_password('Manager@123'),
                'first_name': 'Omar',
                'last_name': 'Farooq',
                'role': 'facility_manager',
                'organization_id': str(org_objects[3].id),
                'organization_name': org_objects[3].name,
                'is_active': True
            }
        ]
        
        user_objects = []
        for user_data in users_data:
            existing = User.objects(email=user_data['email']).first()
            if not existing:
                user = User(**user_data)
                user.save()
                user_objects.append(user)
                self.stdout.write(f'  ✓ Created: {user.email} ({user.role})')
            else:
                user_objects.append(existing)
                self.stdout.write(f'  ⊙ Exists: {existing.email}')
        
        # ===========================
        # 3. CREATE ZONES
        # ===========================
        self.stdout.write('\n🗺️  Creating Zones...')
        
        zones_data = [
            {
                'name': 'Lahore Industrial Zone A',
                'code': 'LZA-001',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'zone_type': 'industrial',
                'city': 'Lahore',
                'state': 'Punjab',
                'latitude': 31.4504,
                'longitude': 74.3587,
                'radius_km': 5.0,
                'risk_level': 'high',
                'is_active': True
            },
            {
                'name': 'Lahore Industrial Zone B',
                'code': 'LZB-002',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'zone_type': 'industrial',
                'city': 'Lahore',
                'state': 'Punjab',
                'latitude': 31.4697,
                'longitude': 74.2728,
                'radius_km': 4.5,
                'risk_level': 'medium',
                'is_active': True
            },
            {
                'name': 'Faisalabad Textile Zone',
                'code': 'FTZ-003',
                'organization_id': str(org_objects[2].id),
                'organization_name': org_objects[2].name,
                'zone_type': 'industrial',
                'city': 'Faisalabad',
                'state': 'Punjab',
                'latitude': 31.4504,
                'longitude': 73.1350,
                'radius_km': 6.0,
                'risk_level': 'high',
                'is_active': True
            },
            {
                'name': 'Rawalpindi Chemical Zone',
                'code': 'RCZ-004',
                'organization_id': str(org_objects[3].id),
                'organization_name': org_objects[3].name,
                'zone_type': 'industrial',
                'city': 'Rawalpindi',
                'state': 'Punjab',
                'latitude': 33.6844,
                'longitude': 73.0479,
                'radius_km': 3.5,
                'risk_level': 'critical',
                'is_active': True
            }
        ]
        
        zone_objects = []
        for zone_data in zones_data:
            existing = Zone.objects(code=zone_data['code']).first()
            if not existing:
                zone = Zone(**zone_data)
                zone.save()
                zone_objects.append(zone)
                self.stdout.write(f'  ✓ Created: {zone.name}')
            else:
                zone_objects.append(existing)
                self.stdout.write(f'  ⊙ Exists: {existing.name}')
        
        # ===========================
        # 4. CREATE INDUSTRIAL FACILITIES
        # ===========================
        self.stdout.write('\n🏭 Creating Facilities...')
        
        facilities_data = [
            {
                'name': 'Apex Textile Mills',
                'code': 'ATM-001',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'zone_id': str(zone_objects[0].id),
                'zone_name': zone_objects[0].name,
                'facility_type': 'textile',
                'address': 'Plot 12-A, Industrial Zone A',
                'city': 'Lahore',
                'state': 'Punjab',
                'latitude': 31.4520,
                'longitude': 74.3600,
                'contact_person': 'Muhammad Hassan',
                'contact_email': 'contact@apextextile.com.pk',
                'contact_phone': '+92-42-35761001',
                'environmental_license': 'ENV-LHR-2024-001',
                'license_expiry': datetime.utcnow() + timedelta(days=365),
                'peqs_compliance_status': 'compliant',
                'is_active': True,
                'is_verified': True,
                'operational_status': 'operational',
                'risk_level': 'high'
            },
            {
                'name': 'Prime Chemical Works',
                'code': 'PCW-002',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'zone_id': str(zone_objects[0].id),
                'zone_name': zone_objects[0].name,
                'facility_type': 'chemical',
                'address': 'Plot 45-B, Industrial Zone A',
                'city': 'Lahore',
                'state': 'Punjab',
                'latitude': 31.4535,
                'longitude': 74.3615,
                'contact_person': 'Ahmed Raza',
                'contact_email': 'info@primechem.com.pk',
                'contact_phone': '+92-42-35761002',
                'environmental_license': 'ENV-LHR-2024-002',
                'license_expiry': datetime.utcnow() + timedelta(days=180),
                'peqs_compliance_status': 'non_compliant',
                'is_active': True,
                'is_verified': True,
                'operational_status': 'operational',
                'risk_level': 'critical'
            },
            {
                'name': 'Metro Steel Industries',
                'code': 'MSI-003',
                'organization_id': str(org_objects[1].id),
                'organization_name': org_objects[1].name,
                'zone_id': str(zone_objects[1].id),
                'zone_name': zone_objects[1].name,
                'facility_type': 'steel',
                'address': 'Plot 78-C, Industrial Zone B',
                'city': 'Lahore',
                'state': 'Punjab',
                'latitude': 31.4710,
                'longitude': 74.2740,
                'contact_person': 'Kashif Mehmood',
                'contact_email': 'admin@metrosteel.com.pk',
                'contact_phone': '+92-42-35762001',
                'environmental_license': 'ENV-LHR-2024-003',
                'license_expiry': datetime.utcnow() + timedelta(days=270),
                'peqs_compliance_status': 'compliant',
                'is_active': True,
                'is_verified': True,
                'operational_status': 'operational',
                'risk_level': 'medium'
            },
            {
                'name': 'National Textile Factory',
                'code': 'NTF-004',
                'organization_id': str(org_objects[2].id),
                'organization_name': org_objects[2].name,
                'zone_id': str(zone_objects[2].id),
                'zone_name': zone_objects[2].name,
                'facility_type': 'textile',
                'address': 'Mill Road, Textile City',
                'city': 'Faisalabad',
                'state': 'Punjab',
                'latitude': 31.4520,
                'longitude': 73.1370,
                'contact_person': 'Usman Raza',
                'contact_email': 'info@nationaltextile.com.pk',
                'contact_phone': '+92-41-2651001',
                'environmental_license': 'ENV-FSD-2024-001',
                'license_expiry': datetime.utcnow() + timedelta(days=400),
                'peqs_compliance_status': 'compliant',
                'is_active': True,
                'is_verified': True,
                'operational_status': 'operational',
                'risk_level': 'medium'
            },
            {
                'name': 'Allied Dyeing & Printing',
                'code': 'ADP-005',
                'organization_id': str(org_objects[2].id),
                'organization_name': org_objects[2].name,
                'zone_id': str(zone_objects[2].id),
                'zone_name': zone_objects[2].name,
                'facility_type': 'textile',
                'address': 'Industrial Area, Faisalabad',
                'city': 'Faisalabad',
                'state': 'Punjab',
                'latitude': 31.4485,
                'longitude': 73.1335,
                'contact_person': 'Tariq Mahmood',
                'contact_email': 'contact@allieddyeing.com.pk',
                'contact_phone': '+92-41-2651002',
                'environmental_license': 'ENV-FSD-2024-002',
                'license_expiry': datetime.utcnow() - timedelta(days=30),
                'peqs_compliance_status': 'under_review',
                'is_active': True,
                'is_verified': True,
                'operational_status': 'operational',
                'risk_level': 'high'
            },
            {
                'name': 'Pak Chemical Industries',
                'code': 'PCI-006',
                'organization_id': str(org_objects[3].id),
                'organization_name': org_objects[3].name,
                'zone_id': str(zone_objects[3].id),
                'zone_name': zone_objects[3].name,
                'facility_type': 'chemical',
                'address': 'Hattar Road, Rawalpindi',
                'city': 'Rawalpindi',
                'state': 'Punjab',
                'latitude': 33.6860,
                'longitude': 73.0495,
                'contact_person': 'Bilal Sheikh',
                'contact_email': 'info@pakchem.com.pk',
                'contact_phone': '+92-51-5551001',
                'environmental_license': 'ENV-RWP-2024-001',
                'license_expiry': datetime.utcnow() + timedelta(days=150),
                'peqs_compliance_status': 'non_compliant',
                'is_active': True,
                'is_verified': True,
                'operational_status': 'operational',
                'risk_level': 'critical'
            }
        ]
        
        facility_objects = []
        for fac_data in facilities_data:
            existing = IndustrialFacility.objects(code=fac_data['code']).first()
            if not existing:
                facility = IndustrialFacility(**fac_data)
                facility.save()
                facility_objects.append(facility)
                self.stdout.write(f'  ✓ Created: {facility.name}')
            else:
                facility_objects.append(existing)
                self.stdout.write(f'  ⊙ Exists: {existing.name}')
        
        # ===========================
        # 5. CREATE SENSOR NODES AND DEVICES
        # ===========================
        self.stdout.write('\n📡 Creating Sensor Nodes and Devices...')
        
        sensor_types = ['mq135', 'mq7', 'pm25', 'sgp30', 'multi']
        device_types = ['esp32', 'esp8266', 'raspberry_pi']
        
        sensor_counter = 1
        for facility in facility_objects:
            num_sensors = random.randint(2, 4)
            
            for i in range(num_sensors):
                sensor_node_id = f"SN-{sensor_counter:03d}"
                device_id = f"DEV-{sensor_counter:03d}"
                
                sensor_node = SensorNode(
                    node_id=sensor_node_id,
                    name=f"Sensor {sensor_node_id} - {facility.name}",
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    zone_id=facility.zone_id,
                    sensor_type=random.choice(sensor_types),
                    location_description=f"Area {chr(65+i)} - {facility.name}",
                    floor_level=random.choice(['Ground Floor', 'First Floor', 'Roof']),
                    department=random.choice(['Production', 'Quality Control', 'Utilities']),
                    latitude=facility.latitude + random.uniform(-0.001, 0.001),
                    longitude=facility.longitude + random.uniform(-0.001, 0.001),
                    sampling_interval=60,
                    reporting_interval=300,
                    calibration_date=datetime.utcnow() - timedelta(days=random.randint(10, 150)),
                    is_active=True,
                    battery_level=random.uniform(40, 100),
                    signal_strength=random.randint(60, 100),
                    last_communication=datetime.utcnow() - timedelta(minutes=random.randint(1, 30)),
                    status=random.choice(['online', 'online', 'online', 'offline']),
                    installed_at=datetime.utcnow() - timedelta(days=random.randint(30, 365))
                )
                sensor_node.save()
                
                sensor_device = SensorDevice(
                    device_id=device_id,
                    device_name=f"Device {device_id} - {facility.name}",
                    device_type=random.choice(device_types),
                    facility_id=str(facility.id),
                    organization_id=facility.organization_id,
                    device_secret=f"secret_{uuid.uuid4().hex[:16]}",
                    is_registered=True,
                    registration_date=datetime.utcnow() - timedelta(days=random.randint(30, 365)),
                    is_active=True,
                    last_seen=datetime.utcnow() - timedelta(minutes=random.randint(1, 30)),
                    firmware_version=f"{random.randint(1,3)}.{random.randint(0,9)}.{random.randint(0,9)}",
                    location_coordinates={'lat': sensor_node.latitude, 'lng': sensor_node.longitude},
                    security_level=random.randint(1, 5),
                    created_at=sensor_node.installed_at
                )
                sensor_device.save()
                
                self.stdout.write(f'  ✓ Created: {sensor_node_id} at {facility.name}')
                sensor_counter += 1
        
        # ===========================
        # 6. GENERATE TELEMETRY DATA
        # ===========================
        self.stdout.write('\n📊 Generating Telemetry Data (this may take a moment)...')
        
        sensor_nodes = list(SensorNode.objects(is_active=True))
        num_readings_per_sensor = 30
        
        readings_created = 0
        for sensor in sensor_nodes[:15]:
            facility = IndustrialFacility.objects(id=sensor.facility_id).first()
            
            for j in range(num_readings_per_sensor):
                timestamp = datetime.utcnow() - timedelta(hours=j)
                
                pm25 = random.uniform(20, 120)
                pm10 = random.uniform(50, 180)
                co = random.uniform(2, 15)
                no2 = random.uniform(20, 100)
                tvoc = random.uniform(100, 800)
                
                violations = []
                if pm25 > 75:
                    violations.append('pm25')
                if pm10 > 150:
                    violations.append('pm10')
                if co > 10:
                    violations.append('co')
                if no2 > 80:
                    violations.append('no2')
                
                if len(violations) == 0:
                    violation_severity = 'none'
                elif len(violations) <= 2:
                    violation_severity = 'minor'
                elif len(violations) <= 4:
                    violation_severity = 'major'
                else:
                    violation_severity = 'critical'
                
                if pm25 <= 12:
                    aqi = int(pm25 * 50 / 12)
                    aqi_category = 'good'
                elif pm25 <= 35.4:
                    aqi = int((pm25 - 12) * 50 / (35.4 - 12) + 51)
                    aqi_category = 'moderate'
                elif pm25 <= 55.4:
                    aqi = int((pm25 - 35.4) * 50 / (55.4 - 35.4) + 101)
                    aqi_category = 'unhealthy_sensitive'
                elif pm25 <= 150.4:
                    aqi = int((pm25 - 55.4) * 50 / (150.4 - 55.4) + 151)
                    aqi_category = 'unhealthy'
                else:
                    aqi = min(500, int((pm25 - 150.4) * 100 / (250.4 - 150.4) + 201))
                    aqi_category = 'very_unhealthy'
                
                reading = GasReading(
                    device_id=f"DEV-{int(sensor.node_id.split('-')[1]):03d}",
                    sensor_node_id=sensor.node_id,
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    timestamp=timestamp,
                    pm25=pm25,
                    pm10=pm10,
                    mq135_co2=random.uniform(300, 800),
                    mq135_co=co,
                    mq135_nh3=random.uniform(5, 30),
                    mq135_no2=no2,
                    mq7_co=co,
                    mq7_ch4=random.uniform(1, 10),
                    mq7_lpg=random.uniform(0.5, 5),
                    tvoc=tvoc,
                    eco2=random.uniform(400, 1000),
                    temperature=random.uniform(20, 40),
                    humidity=random.uniform(30, 80),
                    pressure=random.uniform(990, 1020),
                    battery_level=random.uniform(50, 100),
                    signal_strength=random.randint(60, 100),
                    aqi=aqi,
                    aqi_category=aqi_category,
                    peqs_compliance={
                        'pm25': 'non_compliant' if pm25 > 75 else 'compliant',
                        'pm10': 'non_compliant' if pm10 > 150 else 'compliant',
                        'co': 'non_compliant' if co > 10 else 'compliant',
                        'no2': 'non_compliant' if no2 > 80 else 'compliant'
                    },
                    violations=violations,
                    violation_severity=violation_severity,
                    is_valid=True,
                    data_quality=random.choice(['excellent', 'good', 'good', 'fair'])
                )
                reading.save()
                readings_created += 1
            
            self.stdout.write(f'  ✓ Generated {num_readings_per_sensor} readings for {sensor.node_id}')
        
        self.stdout.write(f'  Total readings created: {readings_created}')
        
        # ===========================
        # 7. CREATE VIOLATION TICKETS
        # ===========================
        self.stdout.write('\n⚠️  Creating Violation Tickets...')
        
        violation_types = [
            'pm25_exceeded', 'pm10_exceeded', 'co_exceeded', 
            'no2_exceeded', 'voc_exceeded', 'license_expired',
            'sensor_offline', 'data_tampering'
        ]
        
        severity_levels = ['minor', 'moderate', 'major', 'critical']
        statuses = ['open', 'under_review', 'resolved', 'closed', 'appealed']
        
        ticket_counter = 1
        for facility in facility_objects:
            num_violations = random.randint(2, 5)
            
            for i in range(num_violations):
                violation_type = random.choice(violation_types)
                severity = random.choice(severity_levels)
                threshold_pct = random.uniform(105, 250)
                
                base_penalties = {
                    'pm25_exceeded': 50000, 'pm10_exceeded': 30000,
                    'co_exceeded': 25000, 'no2_exceeded': 35000,
                    'voc_exceeded': 40000, 'license_expired': 100000,
                    'sensor_offline': 20000, 'data_tampering': 200000
                }
                
                base_penalty = base_penalties.get(violation_type, 25000)
                severity_mult = {'minor': 1.0, 'moderate': 1.5, 'major': 2.0, 'critical': 3.0}[severity]
                
                if threshold_pct > 200:
                    duration_mult = 2.0
                elif threshold_pct > 150:
                    duration_mult = 1.5
                elif threshold_pct > 125:
                    duration_mult = 1.25
                else:
                    duration_mult = 1.0
                
                calculated_penalty = base_penalty * severity_mult * duration_mult
                penalty_amount = round(calculated_penalty / 1000) * 1000
                
                detected_at = datetime.utcnow() - timedelta(days=random.randint(1, 60))
                issued_at = detected_at + timedelta(hours=random.randint(1, 24))
                
                status = random.choice(statuses)
                
                ticket = ViolationTicket(
                    ticket_number=f"VIO-2024-{ticket_counter:04d}",
                    violation_type=violation_type,
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    violation_date=detected_at,
                    violation_reading=random.uniform(80, 200),
                    threshold_value=75.0,
                    threshold_percentage=threshold_pct,
                    peqs_standard="PEQS 2024 - Industrial Emissions",
                    peqs_limit_value=75.0,
                    evidence_data={'reading_source': 'automated_sensor', 'confidence': 0.95},
                    severity_level=severity,
                    environmental_impact=random.choice(['low', 'moderate', 'high']),
                    health_risk_level=random.choice(['minimal', 'low', 'moderate', 'high']),
                    status=status,
                    base_penalty=base_penalty,
                    severity_multiplier=severity_mult,
                    duration_multiplier=duration_mult,
                    repeat_offense_multiplier=1.0,
                    calculated_penalty=calculated_penalty,
                    penalty_amount=penalty_amount,
                    penalty_currency='PKR',
                    penalty_reason=f"Automatic detection: {violation_type.replace('_', ' ')}",
                    payment_status=random.choice(['pending', 'paid', 'disputed']),
                    payment_due_date=issued_at + timedelta(days=30),
                    detected_at=detected_at,
                    issued_at=issued_at,
                    acknowledged_at=issued_at + timedelta(days=random.randint(1, 5)) if status != 'open' else None,
                    resolved_at=issued_at + timedelta(days=random.randint(5, 15)) if status in ['resolved', 'closed'] else None,
                    issued_by=str(user_objects[1].id),
                    acknowledged_by=str(user_objects[3].id) if status != 'open' else None,
                    resolved_by=str(user_objects[1].id) if status in ['resolved', 'closed'] else None
                )
                ticket.save()
                
                self.stdout.write(f'  ✓ Created: {ticket.ticket_number} - {violation_type}')
                ticket_counter += 1
        
        # ===========================
        # 8. CREATE APPEALS
        # ===========================
        self.stdout.write('\n📝 Creating Appeals...')
        
        appeals_created = 0
        for ticket in ViolationTicket.objects(status__in=['open', 'under_review', 'appealed'])[:5]:
            # Get facility to retrieve organization name
            try:
                from facilities.models import IndustrialFacility
                facility = IndustrialFacility.objects(id=ticket.facility_id).first()
                org_name = facility.organization_name if facility else ticket.organization_id
            except:
                org_name = ticket.organization_id
            
            appeal = AppealProcess(
                appeal_number=f"APL-2024-{appeals_created+1:03d}",
                violation_ticket_id=str(ticket.id),
                ticket_number=ticket.ticket_number,
                appellant_id=str(user_objects[3].id),
                appellant_name=user_objects[3].full_name,
                appellant_role='facility_owner',
                appellant_organization=org_name,
                appeal_reason=random.choice(['incorrect_reading', 'equipment_malfunction', 'calibration_error', 'external_factors']),
                appeal_description="Facility disputes the violation reading due to suspected sensor malfunction.",
                requested_action=random.choice(['reduce_penalty', 'dismiss_ticket', 'extend_payment_deadline']),
                status=random.choice(['submitted', 'under_review', 'decision_made']),
                submitted_at=datetime.utcnow() - timedelta(days=random.randint(5, 20)),
                original_penalty=ticket.penalty_amount,
                revised_penalty=ticket.penalty_amount * 0.7 if random.random() > 0.5 else None,
                assigned_reviewer_id=str(user_objects[1].id),
                assigned_reviewer_name=user_objects[1].full_name
            )
            appeal.save()
            appeals_created += 1
            self.stdout.write(f'  ✓ Created: {appeal.appeal_number}')
        
        # ===========================
        # 9. CREATE ENFORCEMENT ACTIONS
        # ===========================
        self.stdout.write('\n⚖️  Creating Enforcement Actions...')
        
        actions_created = 0
        for ticket in ViolationTicket.objects(status__in=['resolved', 'closed'])[:8]:
            action_type = random.choice(['fine', 'warning', 'corrective_order', 'suspension'])
            
            action = EnforcementAction(
                action_number=f"EA-2024-{actions_created+1:03d}",
                violation_ticket_id=str(ticket.id),
                ticket_number=ticket.ticket_number,
                facility_id=ticket.facility_id,
                organization_id=ticket.organization_id,
                action_type=action_type,
                action_date=datetime.utcnow() - timedelta(days=random.randint(10, 40)),
                action_reason=f"Enforcement action for {ticket.violation_type.replace('_', ' ')}",
                status=random.choice(['active', 'completed', 'pending']),
                fine_amount=ticket.penalty_amount if action_type == 'fine' else 0,
                suspension_duration=30 if action_type == 'suspension' else None,
                corrective_actions_required=[
                    'Install additional filtration system',
                    'Conduct staff training on emissions control',
                    'Submit monthly compliance reports'
                ],
                effective_date=datetime.utcnow() - timedelta(days=random.randint(5, 30)),
                completion_date=datetime.utcnow() - timedelta(days=random.randint(1, 10)) if random.random() > 0.5 else None,
                deadline_date=datetime.utcnow() + timedelta(days=30),
                issued_by=str(user_objects[1].id),
                supervised_by=str(user_objects[2].id),
                compliance_verified=random.choice([True, False])
            )
            action.save()
            actions_created += 1
            self.stdout.write(f'  ✓ Created: {action.action_number}')
        
        # ===========================
        # 10. CREATE FACILITY ALERTS
        # ===========================
        self.stdout.write('\n🔔 Creating Facility Alerts...')
        
        alert_types = ['threshold_exceeded', 'sensor_offline', 'license_expiry', 'maintenance_required']
        
        alerts_created = 0
        for facility in facility_objects:
            num_alerts = random.randint(1, 3)
            
            for i in range(num_alerts):
                alert = FacilityAlert(
                    alert_type=random.choice(alert_types),
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    title=f"{random.choice(['High', 'Critical', 'Warning'])} Alert: {facility.name}",
                    message=f"Automated alert triggered for {facility.name}. Immediate attention required.",
                    severity=random.choice(['info', 'warning', 'critical', 'emergency']),
                    is_resolved=random.choice([True, False]),
                    is_acknowledged=random.choice([True, False]),
                    alert_data={
                        'trigger_value': random.uniform(80, 200),
                        'threshold': 75.0,
                        'sensor_id': f"SN-{random.randint(1, 20):03d}"
                    },
                    created_at=datetime.utcnow() - timedelta(hours=random.randint(1, 168))
                )
                alert.save()
                alerts_created += 1
        
        self.stdout.write(f'  ✓ Created {alerts_created} facility alerts')
        
        # ===========================
        # 11. CREATE SENSOR CALIBRATIONS
        # ===========================
        self.stdout.write('\n🔧 Creating Sensor Calibrations...')
        
        calibrations_created = 0
        for sensor in SensorNode.objects(is_active=True)[:15]:
            calibration = SensorCalibration(
                sensor_node_id=sensor.node_id,
                facility_id=sensor.facility_id,
                organization_id=sensor.organization_id,
                calibration_date=datetime.utcnow() - timedelta(days=random.randint(30, 180)),
                calibrated_by=str(user_objects[0].id),
                calibration_method=random.choice(['manual', 'auto', 'field']),
                calibration_data={
                    'coefficient_a': random.uniform(0.95, 1.05),
                    'coefficient_b': random.uniform(-2, 2),
                    'baseline_reading': random.uniform(10, 50)
                },
                reference_values={
                    'co_reference': 5.0,
                    'no2_reference': 40.0,
                    'pm25_reference': 35.0
                },
                pre_calibration_accuracy=random.uniform(85, 95),
                post_calibration_accuracy=random.uniform(95, 99),
                calibration_status='success',
                notes=f"Routine calibration for {sensor.node_id}",
                next_calibration_due=datetime.utcnow() + timedelta(days=180)
            )
            calibration.save()
            calibrations_created += 1
        
        self.stdout.write(f'  ✓ Created {calibrations_created} calibration records')
        
        # ===========================
        # SUMMARY
        # ===========================
        self.stdout.write('\n' + '=' * 60)
        self.stdout.write(self.style.SUCCESS('✅ DATABASE SEEDING COMPLETED!'))
        self.stdout.write('=' * 60)
        self.stdout.write(f'\n📊 Summary:')
        self.stdout.write(f'  • Organizations: {Organization.objects.count()}')
        self.stdout.write(f'  • Users: {User.objects.count()}')
        self.stdout.write(f'  • Zones: {Zone.objects.count()}')
        self.stdout.write(f'  • Facilities: {IndustrialFacility.objects.count()}')
        self.stdout.write(f'  • Sensor Nodes: {SensorNode.objects.count()}')
        self.stdout.write(f'  • Sensor Devices: {SensorDevice.objects.count()}')
        self.stdout.write(f'  • Gas Readings: {GasReading.objects.count()}')
        self.stdout.write(f'  • Violation Tickets: {ViolationTicket.objects.count()}')
        self.stdout.write(f'  • Appeals: {AppealProcess.objects.count()}')
        self.stdout.write(f'  • Enforcement Actions: {EnforcementAction.objects.count()}')
        self.stdout.write(f'  • Facility Alerts: {FacilityAlert.objects.count()}')
        self.stdout.write(f'  • Sensor Calibrations: {SensorCalibration.objects.count()}')
        self.stdout.write('\n🎯 Test Login Credentials:')
        self.stdout.write('  Super Admin: superadmin@airtoxx.com / Admin@123')
        self.stdout.write('  EPA Director: epa.director@pepa.gov.pk / EPA@2024')
        self.stdout.write('  Enforcement Officer: enforcement.officer@pepa.gov.pk / Officer@2024')
        self.stdout.write('  Facility Owner (Lahore): owner@liza.com.pk / Owner@123')
        self.stdout.write('  Facility Owner (Faisalabad): owner@ftmc.com.pk / Owner@123')
        self.stdout.write('  Facility Manager: manager1@liza.com.pk / Manager@123')
        self.stdout.write('\n🚀 Your dashboards should now be populated with realistic data!')
        self.stdout.write('=' * 60)
