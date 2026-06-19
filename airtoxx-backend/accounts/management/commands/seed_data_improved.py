"""
Improved Django Management Command to seed AirToxX database with test data
Features:
- Clears all existing data first
- Checkpoint system to resume from failed steps
- Better error handling
Usage: 
  python manage.py seed_data_improved --clear          # Clear and seed from start
  python manage.py seed_data_improved --step 6         # Resume from step 6
  python manage.py seed_data_improved                  # Skip clear, start from step 1
"""

from django.core.management.base import BaseCommand
from datetime import datetime, timedelta
import random
import uuid


class Command(BaseCommand):
    help = 'Seed the AirToxX database with realistic test data (improved version with checkpoints)'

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
            choices=range(1, 12),
            help='Start from specific step (1-11)',
        )

    def handle(self, *args, **options):
        clear_data = options['clear']
        start_step = options['step']
        
        self.stdout.write(self.style.SUCCESS('🌱 Starting AirToxX Database Seeding (Improved)...'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        
        # Import models
        from accounts.models import User, Organization
        from facilities.models import IndustrialFacility, Zone, SensorNode, FacilityAlert
        from telemetry.models import SensorDevice, GasReading, SensorCalibration
        from enforcement.models import ViolationTicket, AppealProcess, EnforcementAction
        from accounts.password_utils import make_password
        
        # Step tracking
        current_step = 1
        
        # Clear existing data if requested or starting from step 1
        if clear_data or start_step == 1:
            if current_step >= start_step:
                self.clear_all_data(
                    GasReading, ViolationTicket, AppealProcess, EnforcementAction,
                    FacilityAlert, SensorCalibration, SensorNode, SensorDevice,
                    IndustrialFacility, Zone, User, Organization
                )
            current_step += 1
        
        # Store created objects for later use
        org_objects = []
        user_objects = []
        zone_objects = []
        facility_objects = []
        
        # Step 1: Create Organizations
        if current_step >= start_step:
            try:
                org_objects = self.create_organizations(Organization)
                self.stdout.write(self.style.SUCCESS('✓ Step 1 completed: Organizations\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 1 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 1 to retry this step\n'))
                return
        current_step += 1
        
        # Step 2: Create Users
        if current_step >= start_step:
            try:
                user_objects = self.create_users(User, Organization, make_password, org_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 2 completed: Users\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 2 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 2 to retry this step\n'))
                return
        current_step += 1
        
        # Step 3: Create Zones
        if current_step >= start_step:
            try:
                zone_objects = self.create_zones(Zone, org_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 3 completed: Zones\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 3 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 3 to retry this step\n'))
                return
        current_step += 1
        
        # Step 4: Create Facilities
        if current_step >= start_step:
            try:
                facility_objects = self.create_facilities(IndustrialFacility, org_objects, zone_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 4 completed: Facilities\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 4 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 4 to retry this step\n'))
                return
        current_step += 1
        
        # Step 5: Create Sensor Nodes and Devices
        if current_step >= start_step:
            try:
                self.create_sensors(SensorNode, SensorDevice, facility_objects, uuid)
                self.stdout.write(self.style.SUCCESS('✓ Step 5 completed: Sensors\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 5 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 5 to retry this step\n'))
                return
        current_step += 1
        
        # Step 6: Generate Telemetry Data
        if current_step >= start_step:
            try:
                self.generate_telemetry(GasReading, SensorNode, IndustrialFacility)
                self.stdout.write(self.style.SUCCESS('✓ Step 6 completed: Telemetry Data\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 6 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 6 to retry this step\n'))
                return
        current_step += 1
        
        # Step 7: Create Violation Tickets
        if current_step >= start_step:
            try:
                self.create_violations(ViolationTicket, IndustrialFacility, user_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 7 completed: Violations\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 7 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 7 to retry this step\n'))
                return
        current_step += 1
        
        # Step 8: Create Appeals
        if current_step >= start_step:
            try:
                self.create_appeals(AppealProcess, ViolationTicket, IndustrialFacility, user_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 8 completed: Appeals\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 8 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 8 to retry this step\n'))
                return
        current_step += 1
        
        # Step 9: Create Enforcement Actions
        if current_step >= start_step:
            try:
                self.create_enforcement_actions(EnforcementAction, ViolationTicket, user_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 9 completed: Enforcement Actions\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 9 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 9 to retry this step\n'))
                return
        current_step += 1
        
        # Step 10: Create Facility Alerts
        if current_step >= start_step:
            try:
                self.create_alerts(FacilityAlert, IndustrialFacility)
                self.stdout.write(self.style.SUCCESS('✓ Step 10 completed: Alerts\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 10 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 10 to retry this step\n'))
                return
        current_step += 1
        
        # Step 11: Create Sensor Calibrations
        if current_step >= start_step:
            try:
                self.create_calibrations(SensorCalibration, SensorNode, user_objects)
                self.stdout.write(self.style.SUCCESS('✓ Step 11 completed: Calibrations\n'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'✗ Step 11 failed: {str(e)}\n'))
                self.stdout.write(self.style.WARNING('Run with --step 11 to retry this step\n'))
                return
        current_step += 1
        
        # Print Summary
        self.print_summary(
            Organization, User, Zone, IndustrialFacility,
            SensorNode, SensorDevice, GasReading, ViolationTicket,
            AppealProcess, EnforcementAction, FacilityAlert, SensorCalibration
        )

    def clear_all_data(self, *models):
        """Clear all data from specified models"""
        self.stdout.write(self.style.WARNING('\n⚠️  Clearing existing data...'))
        model_names = [
            'Gas Readings', 'Violation Tickets', 'Appeals', 'Enforcement Actions',
            'Facility Alerts', 'Sensor Calibrations', 'Sensor Nodes', 'Sensor Devices',
            'Facilities', 'Zones', 'Users', 'Organizations'
        ]
        
        for model, name in zip(models, model_names):
            try:
                count = model.objects.count()
                model.objects.delete()
                self.stdout.write(f'  ✓ Cleared {count} {name.lower()}')
            except Exception as e:
                self.stdout.write(f'  ⚠ Could not clear {name}: {str(e)}')
        
        self.stdout.write(self.style.SUCCESS('✓ All data cleared successfully\n'))

    def create_organizations(self, Organization):
        """Step 1: Create organizations"""
        self.stdout.write('\n📋 Step 1: Creating Organizations...')
        
        organizations_data = [
            {'name': 'Punjab Environmental Protection Agency', 'code': 'PEPA-001', 'org_type': 'epa', 'email': 'admin@pepa.gov.pk', 'phone': '+92-42-99203838', 'address': '54-K, Model Town, Lahore', 'is_active': True, 'verified': True},
            {'name': 'Lahore Industrial Zone Authority', 'code': 'LIZA-002', 'org_type': 'industrial', 'email': 'info@liza.com.pk', 'phone': '+92-42-35761234', 'address': 'Kot Lakhpat, Lahore', 'is_active': True, 'verified': True},
            {'name': 'Faisalabad Textile Mills', 'code': 'FTMC-003', 'org_type': 'industrial', 'email': 'contact@ftmc.com.pk', 'phone': '+92-41-2651234', 'address': 'Textile City, Faisalabad', 'is_active': True, 'verified': True},
            {'name': 'Rawalpindi Chemical Industries', 'code': 'RCI-004', 'org_type': 'industrial', 'email': 'info@rci.com.pk', 'phone': '+92-51-5551234', 'address': 'Hattar, Rawalpindi', 'is_active': True, 'verified': True},
            {'name': 'Multan Steel Corporation', 'code': 'MSC-005', 'org_type': 'industrial', 'email': 'admin@msc.com.pk', 'phone': '+92-61-6541234', 'address': 'Steel Town, Multan', 'is_active': True, 'verified': False}
        ]
        
        org_objects = []
        for org_data in organizations_data:
            org = Organization(**org_data)
            org.save()
            org_objects.append(org)
            self.stdout.write(f'  ✓ {org.name}')
        
        return org_objects

    def create_users(self, User, Organization, make_password, org_objects):
        """Step 2: Create users"""
        self.stdout.write('\n👥 Step 2: Creating Users...')
        
        users_data = [
            ('superadmin@airtoxx.com', 'Admin@123', 'System', 'Administrator', 'super_admin', org_objects[0]),
            ('epa.director@pepa.gov.pk', 'EPA@2024', 'Ahmad', 'Khan', 'epa_authority', org_objects[0]),
            ('enforcement.officer@pepa.gov.pk', 'Officer@2024', 'Fatima', 'Ali', 'enforcement_officer', org_objects[0]),
            ('owner@liza.com.pk', 'Owner@123', 'Muhammad', 'Hassan', 'facility_owner', org_objects[1]),
            ('owner@ftmc.com.pk', 'Owner@123', 'Usman', 'Raza', 'facility_owner', org_objects[2]),
            ('owner@rci.com.pk', 'Owner@123', 'Bilal', 'Sheikh', 'facility_owner', org_objects[3]),
            ('manager1@liza.com.pk', 'Manager@123', 'Ali', 'Raza', 'facility_manager', org_objects[1]),
            ('manager2@liza.com.pk', 'Manager@123', 'Zain', 'Malik', 'facility_manager', org_objects[1]),
            ('manager@ftmc.com.pk', 'Manager@123', 'Hamza', 'Ahmed', 'facility_manager', org_objects[2]),
            ('manager@rci.com.pk', 'Manager@123', 'Omar', 'Farooq', 'facility_manager', org_objects[3])
        ]
        
        user_objects = []
        for email, password, first, last, role, org in users_data:
            user = User(
                email=email,
                password=make_password(password),
                first_name=first,
                last_name=last,
                role=role,
                organization_id=str(org.id),
                organization_name=org.name,
                is_active=True
            )
            user.save()
            user_objects.append(user)
            self.stdout.write(f'  ✓ {email} ({role})')
        
        return user_objects

    def create_zones(self, Zone, org_objects):
        """Step 3: Create zones"""
        self.stdout.write('\n🗺️  Step 3: Creating Zones...')
        
        zones_data = [
            {'name': 'Lahore Industrial Zone A', 'code': 'LZA-001', 'org_idx': 1, 'city': 'Lahore', 'lat': 31.4504, 'lng': 74.3587, 'risk': 'high'},
            {'name': 'Lahore Industrial Zone B', 'code': 'LZB-002', 'org_idx': 1, 'city': 'Lahore', 'lat': 31.4697, 'lng': 74.2728, 'risk': 'medium'},
            {'name': 'Faisalabad Textile Zone', 'code': 'FTZ-003', 'org_idx': 2, 'city': 'Faisalabad', 'lat': 31.4504, 'lng': 73.1350, 'risk': 'high'},
            {'name': 'Rawalpindi Chemical Zone', 'code': 'RCZ-004', 'org_idx': 3, 'city': 'Rawalpindi', 'lat': 33.6844, 'lng': 73.0479, 'risk': 'critical'}
        ]
        
        zone_objects = []
        for z in zones_data:
            zone = Zone(
                name=z['name'],
                code=z['code'],
                organization_id=str(org_objects[z['org_idx']].id),
                organization_name=org_objects[z['org_idx']].name,
                zone_type='industrial',
                city=z['city'],
                state='Punjab',
                latitude=z['lat'],
                longitude=z['lng'],
                radius_km=5.0,
                risk_level=z['risk'],
                is_active=True
            )
            zone.save()
            zone_objects.append(zone)
            self.stdout.write(f'  ✓ {zone.name}')
        
        return zone_objects

    def create_facilities(self, IndustrialFacility, org_objects, zone_objects):
        """Step 4: Create facilities"""
        self.stdout.write('\n🏭 Step 4: Creating Facilities...')
        
        facilities_data = [
            ('Apex Textile Mills', 'ATM-001', 1, 0, 'textile', 'Lahore', 31.4520, 74.3600, 'compliant', 'high'),
            ('Prime Chemical Works', 'PCW-002', 1, 0, 'chemical', 'Lahore', 31.4535, 74.3615, 'non_compliant', 'critical'),
            ('Metro Steel Industries', 'MSI-003', 1, 1, 'steel', 'Lahore', 31.4710, 74.2740, 'compliant', 'medium'),
            ('National Textile Factory', 'NTF-004', 2, 2, 'textile', 'Faisalabad', 31.4520, 73.1370, 'compliant', 'medium'),
            ('Allied Dyeing & Printing', 'ADP-005', 2, 2, 'textile', 'Faisalabad', 31.4485, 73.1335, 'under_review', 'high'),
            ('Pak Chemical Industries', 'PCI-006', 3, 3, 'chemical', 'Rawalpindi', 33.6860, 73.0495, 'non_compliant', 'critical')
        ]
        
        facility_objects = []
        for name, code, org_idx, zone_idx, ftype, city, lat, lng, compliance, risk in facilities_data:
            facility = IndustrialFacility(
                name=name,
                code=code,
                organization_id=str(org_objects[org_idx].id),
                organization_name=org_objects[org_idx].name,
                zone_id=str(zone_objects[zone_idx].id),
                zone_name=zone_objects[zone_idx].name,
                facility_type=ftype,
                address=f'Plot {code}, {city}',
                city=city,
                state='Punjab',
                latitude=lat,
                longitude=lng,
                contact_person='Contact Person',
                contact_email=f'info@{code.lower()}.com.pk',
                contact_phone='+92-000-0000000',
                environmental_license=f'ENV-{code}-2024',
                license_expiry=datetime.utcnow() + timedelta(days=random.randint(100, 400)),
                peqs_compliance_status=compliance,
                is_active=True,
                is_verified=True,
                operational_status='operational',
                risk_level=risk
            )
            facility.save()
            facility_objects.append(facility)
            self.stdout.write(f'  ✓ {name}')
        
        return facility_objects

    def create_sensors(self, SensorNode, SensorDevice, facility_objects, uuid_module):
        """Step 5: Create sensor nodes and devices"""
        self.stdout.write('\n📡 Step 5: Creating Sensor Nodes and Devices...')
        
        sensor_types = ['mq135', 'mq7', 'pm25', 'sgp30', 'multi']
        device_types = ['esp32', 'esp8266', 'raspberry_pi']
        
        sensor_counter = 1
        for facility in facility_objects:
            num_sensors = random.randint(2, 3)
            
            for i in range(num_sensors):
                sensor_node_id = f"SN-{sensor_counter:03d}"
                device_id = f"DEV-{sensor_counter:03d}"
                
                sensor_node = SensorNode(
                    node_id=sensor_node_id,
                    name=f"Sensor {sensor_node_id}",
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    zone_id=facility.zone_id,
                    sensor_type=random.choice(sensor_types),
                    location_description=f"Area {chr(65+i)}",
                    floor_level='Ground Floor',
                    department='Production',
                    latitude=facility.latitude + random.uniform(-0.001, 0.001),
                    longitude=facility.longitude + random.uniform(-0.001, 0.001),
                    sampling_interval=60,
                    reporting_interval=300,
                    calibration_date=datetime.utcnow() - timedelta(days=random.randint(10, 150)),
                    is_active=True,
                    battery_level=random.uniform(40, 100),
                    signal_strength=random.randint(60, 100),
                    last_communication=datetime.utcnow() - timedelta(minutes=random.randint(1, 30)),
                    status='online',
                    installed_at=datetime.utcnow() - timedelta(days=random.randint(30, 365))
                )
                sensor_node.save()
                
                sensor_device = SensorDevice(
                    device_id=device_id,
                    device_name=f"Device {device_id}",
                    device_type=random.choice(device_types),
                    facility_id=str(facility.id),
                    organization_id=facility.organization_id,
                    device_secret=f"secret_{uuid_module.uuid4().hex[:16]}",
                    is_registered=True,
                    registration_date=datetime.utcnow() - timedelta(days=random.randint(30, 365)),
                    is_active=True,
                    last_seen=datetime.utcnow() - timedelta(minutes=random.randint(1, 30)),
                    firmware_version="1.0.0",
                    location_coordinates={'lat': sensor_node.latitude, 'lng': sensor_node.longitude},
                    security_level=3,
                    created_at=sensor_node.installed_at
                )
                sensor_device.save()
                
                sensor_counter += 1
            
            self.stdout.write(f'  ✓ {facility.name}: {num_sensors} sensors')

    def generate_telemetry(self, GasReading, SensorNode, IndustrialFacility):
        """Step 6: Generate telemetry data"""
        self.stdout.write('\n📊 Step 6: Generating Telemetry Data...')
        
        sensor_nodes = list(SensorNode.objects(is_active=True)[:10])
        num_readings_per_sensor = 20
        
        total_readings = 0
        for sensor in sensor_nodes:
            facility = IndustrialFacility.objects(id=sensor.facility_id).first()
            
            for j in range(num_readings_per_sensor):
                timestamp = datetime.utcnow() - timedelta(hours=j)
                
                pm25 = random.uniform(20, 120)
                pm10 = random.uniform(50, 180)
                co = random.uniform(2, 15)
                no2 = random.uniform(20, 100)
                
                violations = []
                if pm25 > 75: violations.append('pm25')
                if pm10 > 150: violations.append('pm10')
                if co > 10: violations.append('co')
                if no2 > 80: violations.append('no2')
                
                violation_severity = 'none' if len(violations) == 0 else ('minor' if len(violations) <= 2 else 'major')
                
                if pm25 <= 35.4:
                    aqi = int(pm25 * 50 / 35.4)
                    aqi_category = 'good'
                elif pm25 <= 75:
                    aqi = int((pm25 - 35.4) * 50 / (75 - 35.4) + 51)
                    aqi_category = 'moderate'
                else:
                    aqi = min(300, int((pm25 - 75) * 100 / (150 - 75) + 101))
                    aqi_category = 'unhealthy'
                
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
                    mq135_no2=no2,
                    mq7_co=co,
                    tvoc=random.uniform(100, 800),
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
                    data_quality='good'
                )
                reading.save()
                total_readings += 1
            
            self.stdout.write(f'  ✓ {sensor.node_id}: {num_readings_per_sensor} readings')
        
        self.stdout.write(f'  Total: {total_readings} readings generated')

    def create_violations(self, ViolationTicket, IndustrialFacility, user_objects):
        """Step 7: Create violation tickets"""
        self.stdout.write('\n⚠️  Step 7: Creating Violation Tickets...')
        
        violation_types = ['pm25_exceeded', 'pm10_exceeded', 'co_exceeded', 'no2_exceeded', 'voc_exceeded', 'license_expired', 'sensor_offline']
        severities = ['minor', 'moderate', 'major', 'critical']
        statuses = ['open', 'under_review', 'resolved', 'closed']
        
        ticket_counter = 1
        for facility in IndustrialFacility.objects.all()[:6]:
            num_violations = random.randint(2, 3)
            
            for i in range(num_violations):
                vtype = random.choice(violation_types)
                severity = random.choice(severities)
                threshold_pct = random.uniform(105, 250)
                
                base_penalties = {'pm25_exceeded': 50000, 'pm10_exceeded': 30000, 'co_exceeded': 25000, 'no2_exceeded': 35000, 'voc_exceeded': 40000, 'license_expired': 100000, 'sensor_offline': 20000}
                base_penalty = base_penalties.get(vtype, 25000)
                severity_mult = {'minor': 1.0, 'moderate': 1.5, 'major': 2.0, 'critical': 3.0}[severity]
                duration_mult = 2.0 if threshold_pct > 200 else (1.5 if threshold_pct > 150 else 1.0)
                
                penalty_amount = round(base_penalty * severity_mult * duration_mult / 1000) * 1000
                
                detected_at = datetime.utcnow() - timedelta(days=random.randint(1, 60))
                issued_at = detected_at + timedelta(hours=random.randint(1, 24))
                status = random.choice(statuses)
                
                ticket = ViolationTicket(
                    ticket_number=f"VIO-2024-{ticket_counter:04d}",
                    violation_type=vtype,
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    violation_date=detected_at,
                    violation_reading=random.uniform(80, 200),
                    threshold_value=75.0,
                    threshold_percentage=threshold_pct,
                    peqs_standard="PEQS 2024",
                    peqs_limit_value=75.0,
                    evidence_data={'source': 'sensor'},
                    severity_level=severity,
                    environmental_impact='moderate',
                    health_risk_level='low',
                    status=status,
                    base_penalty=base_penalty,
                    severity_multiplier=severity_mult,
                    duration_multiplier=duration_mult,
                    repeat_offense_multiplier=1.0,
                    calculated_penalty=penalty_amount,
                    penalty_amount=penalty_amount,
                    penalty_currency='PKR',
                    payment_status='pending',
                    payment_due_date=issued_at + timedelta(days=30),
                    detected_at=detected_at,
                    issued_at=issued_at,
                    issued_by=str(user_objects[1].id)
                )
                ticket.save()
                ticket_counter += 1
            
            self.stdout.write(f'  ✓ {facility.name}: {num_violations} violations')

    def create_appeals(self, AppealProcess, ViolationTicket, IndustrialFacility, user_objects):
        """Step 8: Create appeals"""
        self.stdout.write('\n📝 Step 8: Creating Appeals...')
        
        appeals_created = 0
        for ticket in ViolationTicket.objects(status__in=['open', 'under_review'])[:3]:
            try:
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
                appeal_reason='equipment_malfunction',
                appeal_description="Sensor malfunction suspected",
                requested_action='reduce_penalty',
                status='submitted',
                submitted_at=datetime.utcnow() - timedelta(days=random.randint(5, 20)),
                original_penalty=ticket.penalty_amount,
                assigned_reviewer_id=str(user_objects[1].id),
                assigned_reviewer_name=user_objects[1].full_name
            )
            appeal.save()
            appeals_created += 1
            self.stdout.write(f'  ✓ {appeal.appeal_number}')

    def create_enforcement_actions(self, EnforcementAction, ViolationTicket, user_objects):
        """Step 9: Create enforcement actions"""
        self.stdout.write('\n⚖️  Step 9: Creating Enforcement Actions...')
        
        actions_created = 0
        for ticket in ViolationTicket.objects(status__in=['resolved', 'closed'])[:5]:
            action_type = random.choice(['fine', 'warning', 'corrective_order'])
            
            action = EnforcementAction(
                action_number=f"EA-2024-{actions_created+1:03d}",
                violation_ticket_id=str(ticket.id),
                ticket_number=ticket.ticket_number,
                facility_id=ticket.facility_id,
                organization_id=ticket.organization_id,
                action_type=action_type,
                action_date=datetime.utcnow() - timedelta(days=random.randint(10, 40)),
                action_reason=f"Action for {ticket.violation_type}",
                status='active',
                fine_amount=ticket.penalty_amount if action_type == 'fine' else 0,
                corrective_actions_required=['Install filtration', 'Staff training'],
                effective_date=datetime.utcnow() - timedelta(days=random.randint(5, 30)),
                deadline_date=datetime.utcnow() + timedelta(days=30),
                issued_by=str(user_objects[1].id),
                supervised_by=str(user_objects[2].id),
                compliance_verified=False
            )
            action.save()
            actions_created += 1
            self.stdout.write(f'  ✓ {action.action_number}')

    def create_alerts(self, FacilityAlert, IndustrialFacility):
        """Step 10: Create facility alerts"""
        self.stdout.write('\n🔔 Step 10: Creating Facility Alerts...')
        
        alert_types = ['threshold_exceeded', 'sensor_offline', 'license_expiry']
        alerts_created = 0
        
        for facility in IndustrialFacility.objects.all()[:6]:
            for i in range(2):
                alert = FacilityAlert(
                    alert_type=random.choice(alert_types),
                    facility_id=str(facility.id),
                    facility_name=facility.name,
                    organization_id=facility.organization_id,
                    title=f"Alert: {facility.name}",
                    message="Attention required",
                    severity=random.choice(['warning', 'critical']),
                    is_resolved=random.choice([True, False]),
                    is_acknowledged=False,
                    alert_data={'value': random.uniform(80, 200)},
                    created_at=datetime.utcnow() - timedelta(hours=random.randint(1, 168))
                )
                alert.save()
                alerts_created += 1
        
        self.stdout.write(f'  ✓ Created {alerts_created} alerts')

    def create_calibrations(self, SensorCalibration, SensorNode, user_objects):
        """Step 11: Create sensor calibrations"""
        self.stdout.write('\n🔧 Step 11: Creating Sensor Calibrations...')
        
        calibrations_created = 0
        for sensor in SensorNode.objects(is_active=True)[:10]:
            calibration = SensorCalibration(
                sensor_node_id=sensor.node_id,
                facility_id=sensor.facility_id,
                organization_id=sensor.organization_id,
                calibration_date=datetime.utcnow() - timedelta(days=random.randint(30, 180)),
                calibrated_by=str(user_objects[0].id),
                calibration_method='manual',
                calibration_data={'coeff_a': 1.0},
                reference_values={'co_ref': 5.0},
                pre_calibration_accuracy=90.0,
                post_calibration_accuracy=98.0,
                calibration_status='success',
                notes=f"Calibration for {sensor.node_id}",
                next_calibration_due=datetime.utcnow() + timedelta(days=180)
            )
            calibration.save()
            calibrations_created += 1
        
        self.stdout.write(f'  ✓ Created {calibrations_created} calibrations')

    def print_summary(self, *models):
        """Print final summary"""
        model_names = [
            'Organizations', 'Users', 'Zones', 'Facilities',
            'Sensor Nodes', 'Sensor Devices', 'Gas Readings', 'Violations',
            'Appeals', 'Enforcement Actions', 'Alerts', 'Calibrations'
        ]
        
        self.stdout.write('\n' + '=' * 60)
        self.stdout.write(self.style.SUCCESS('✅ DATABASE SEEDING COMPLETED!'))
        self.stdout.write('=' * 60)
        self.stdout.write('\n📊 Summary:')
        
        for model, name in zip(models, model_names):
            count = model.objects.count()
            self.stdout.write(f'  • {name}: {count}')
        
        self.stdout.write('\n🎯 Test Login Credentials:')
        self.stdout.write('  Super Admin: superadmin@airtoxx.com / Admin@123')
        self.stdout.write('  EPA Director: epa.director@pepa.gov.pk / EPA@2024')
        self.stdout.write('  Facility Owner: owner@liza.com.pk / Owner@123')
        self.stdout.write('  Facility Manager: manager1@liza.com.pk / Manager@123')
        self.stdout.write('\n🚀 Dashboards are now populated!')
        self.stdout.write('=' * 60)
