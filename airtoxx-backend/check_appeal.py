"""
Check if appeal exists in database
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

def check_appeal():
    """Check if appeal exists"""
    
    appeal_id = "d18ce78c-c8d8-474a-b8c2-dd7824aa8ad1"
    
    try:
        appeal = AppealProcess.objects.get(id=appeal_id)
        print(f"✅ Appeal found!")
        print(f"Appeal Number: {appeal.appeal_number}")
        print(f"Status: {appeal.status}")
        print(f"Appellant: {appeal.appellant_name}")
        print(f"Ticket: {appeal.ticket_number}")
        
    except AppealProcess.DoesNotExist:
        print(f" Appeal with ID {appeal_id} NOT FOUND in database!")
        print("\nTrying to list all appeals:")
        appeals = AppealProcess.objects.all()
        print(f"Total appeals in database: {appeals.count()}")
        for a in appeals[:5]:
            print(f"  - {a.appeal_number} | ID: {a.id} | Status: {a.status}")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_appeal()
