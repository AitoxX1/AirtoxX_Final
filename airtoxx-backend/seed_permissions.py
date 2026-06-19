#!/usr/bin/env python
"""
Seed default permissions into the database
Run this once to initialize the permission system
"""
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from accounts.permission_models import RolePermission, PermissionAuditLog
from accounts.permission_views import seed_default_permissions

def main():
    print("=" * 60)
    print("🔐 Seeding Default Role Permissions")
    print("=" * 60)
    print()
    
    # Seed permissions
    seed_default_permissions()
    
    print()
    print("=" * 60)
    print("✅ Permission seeding complete!")
    print("=" * 60)
    print()
    print(" Summary:")
    print(f"   Total roles configured: {RolePermission.objects.count()}")
    print()
    print(" Roles:")
    for rp in RolePermission.objects.order_by('role'):
        print(f"   • {rp.role_display_name} ({rp.role})")
        print(f"     → {len(rp.permissions)} permissions")
    print()
    print(" Available API endpoints:")
    print("   GET  /api/accounts/admin/permissions/")
    print("   GET  /api/accounts/admin/permissions/roles/")
    print("   GET  /api/accounts/admin/permissions/roles/<role>/")
    print("   PUT  /api/accounts/admin/permissions/roles/<role>/update/")
    print("   GET  /api/accounts/admin/permissions/audit/")
    print()

if __name__ == '__main__':
    main()
