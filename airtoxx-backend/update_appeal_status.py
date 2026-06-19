"""
Script to update appeal status for testing
"""
import os
import sys
import django

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Setup Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from enforcement.models import AppealProcess

def update_appeal_status():
    """Update appeal APL-2024-001 status to 'submitted' for testing"""
    
    appeal_id = "3657eb59-d758-4b12-8234-3eb8b5e23e9f"
    
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
        print(f"Found appeal: {appeal.appeal_number}")
        print(f"Current status: {appeal.status}")
        print(f"Current decision: {appeal.decision}")
        
        # Update status to 'submitted' so buttons will appear
        appeal.status = 'submitted'
        appeal.decision = None
        appeal.save()
        
        print(f"\n✅ Updated successfully!")
        print(f"New status: {appeal.status}")
        print(f"New decision: {appeal.decision}")
        
    except AppealProcess.DoesNotExist:
        print(f"❌ Appeal with ID {appeal_id} not found")
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    update_appeal_status()
