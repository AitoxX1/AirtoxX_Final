"""
Seed Fine Configurations in Database
This script initializes the fine configurations in MongoDB.
Run this once to populate the database with default values.
"""

import os
import sys
import django

# Setup Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from enforcement.models import FineConfiguration
from enforcement.fine_config import DEFAULT_BASE_PENALTIES, DEFAULT_SEVERITY_MULTIPLIERS
from datetime import datetime

def seed_fine_configurations():
    """Create or update fine configurations in database"""
    
    print("=" * 60)
    print("Seeding Fine Configurations")
    print("=" * 60)
    
    configs_created = 0
    configs_updated = 0
    
    for violation_type, amount in DEFAULT_BASE_PENALTIES.items():
        try:
            # Try to get existing config
            config = FineConfiguration.objects.get(violation_type=violation_type)
            
            # Update if amount is different
            if config.base_penalty != amount:
                old_amount = config.base_penalty
                config.base_penalty = amount
                config.severity_multipliers = DEFAULT_SEVERITY_MULTIPLIERS.copy()
                config.updated_at = datetime.utcnow()
                config.save()
                print(f"✓ Updated {violation_type}: {old_amount} → {amount} PKR")
                configs_updated += 1
            else:
                print(f"  Already exists {violation_type}: {amount} PKR")
                
        except FineConfiguration.DoesNotExist:
            # Create new config
            config = FineConfiguration(
                violation_type=violation_type,
                base_penalty=amount,
                severity_multipliers=DEFAULT_SEVERITY_MULTIPLIERS.copy(),
                currency='PKR',
                description=f'Default penalty for {violation_type}',
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            config.save()
            print(f"✓ Created {violation_type}: {amount} PKR")
            configs_created += 1
    
    print("\n" + "=" * 60)
    print(f"Seeding Complete!")
    print(f"Created: {configs_created} configurations")
    print(f"Updated: {configs_updated} configurations")
    print(f"Total: {configs_created + configs_updated} configurations")
    print("=" * 60)
    
    # Display all configurations
    print("\nCurrent Fine Configurations:")
    print("-" * 60)
    configs = FineConfiguration.objects.filter(is_active=True).order_by('violation_type')
    for config in configs:
        print(f"  {config.violation_type:25} {config.base_penalty:>10,.0f} PKR")
    print("-" * 60)
    print(f"Total active configurations: {configs.count()}")

if __name__ == '__main__':
    seed_fine_configurations()
