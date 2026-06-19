"""
Security Audit Logging URLs (BACKEND E018)
URL routing for audit log management and compliance reporting
"""

from django.urls import path
from . import audit_views

app_name = 'audit'

urlpatterns = [
    # Audit log management
    path('logs/', audit_views.get_audit_logs, name='get_audit_logs'),
    path('statistics/', audit_views.get_audit_statistics, name='get_audit_statistics'),
    path('actions/', audit_views.get_audit_actions, name='get_audit_actions'),
    
    # Compliance reporting
    path('compliance-report/', audit_views.get_compliance_report, name='get_compliance_report'),
    
    # System maintenance
    path('cleanup/', audit_views.cleanup_old_logs, name='cleanup_old_logs'),
]