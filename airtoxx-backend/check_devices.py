#!/usr/bin/env python
"""
Quick check for sensor devices in database
"""
import os
import sys
import django

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from mongoengine import connect
from telemetry.models import SensorDevice
from facilities.models import IndustrialFacility

connect(db='airtoxx_db', host='mongodb://localhost:27017/airtoxx_db')

print("🔍 Checking Database for Sensor Devices...")
print("=" * 60)

# Check sensor devices
device_count = SensorDevice.objects.count()
print(f"\n📊 Total Sensor Devices: {device_count}")

if device_count > 0:
    print("\n📱 Sample Devices:")
    for device in SensorDevice.objects[:5]:
        print(f"  • {device.device_id} - {device.device_name}")
        print(f"    Facility: {device.facility_id}")
        print(f"    Organization: {device.organization_id}")
        print(f"    Active: {device.is_active}")
        print()
else:
    print("\n❌ NO SENSOR DEVICES FOUND!")
    print("\n💡 You need to run the database seeder:")
    print("   python seed_database_standalone.py")

# Check facilities
facility_count = IndustrialFacility.objects.count()
print(f"\n🏭 Total Facilities: {facility_count}")

if facility_count > 0:
    print("\n🏢 Sample Facilities:")
    for facility in IndustrialFacility.objects[:5]:
        print(f"  • {facility.name}")
        print(f"    ID: {facility.id}")
        print(f"    Organization: {facility.organization_id}")
        print()

print("=" * 60)
