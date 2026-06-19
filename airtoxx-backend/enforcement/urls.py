from django.urls import path
from .views import (
    # Violation Tickets
    create_violation_ticket,
    get_violation_tickets,
    get_violation_ticket_detail,
    update_violation_ticket,
    delete_violation_ticket,
    approve_violation,
    reject_violation,
    get_violation_timeline,
    get_appeal_timeline,
    calculate_fine_preview,
    # Appeals
    create_appeal,
    get_appeals,
    get_appeal_detail,
    update_appeal,
    approve_appeal,
    reject_appeal,
    # Enforcement Actions
    create_enforcement_action,
    get_enforcement_actions,
    get_enforcement_action_detail,
    update_enforcement_action,
    verify_compliance,
    # Statistics and Reports
    get_violation_statistics,
    get_enforcement_summary,
    get_regulatory_report,
    export_violations_csv,
    # Alerts & Zone Summary
    get_alerts,
    get_zone_compliance_summary,
    # Fine Configuration Management
    get_fine_configuration,
    update_fine_configuration,
    bulk_update_fines,
    # Email Configuration
    get_email_config,
    update_email_config,
    test_email_config,
)
from .fine_views import mark_violation_paid, get_overdue_violations
from .aqi_views import get_aqi_breakpoints, update_aqi_breakpoints
from .peqs_views import get_peqs_thresholds, update_peqs_thresholds

urlpatterns = [
    # Violation Tickets
    path('violations/', get_violation_tickets, name='get_violation_tickets'),
    path('violations/create/', create_violation_ticket, name='create_violation_ticket'),
    path('violations/<str:violation_id>/', get_violation_ticket_detail, name='get_violation_ticket_detail'),
    path('violations/<str:violation_id>/update/', update_violation_ticket, name='update_violation_ticket'),
    path('violations/<str:violation_id>/delete/', delete_violation_ticket, name='delete_violation_ticket'),
    path('violations/<str:violation_id>/approve/', approve_violation, name='approve_violation'),
    path('violations/<str:violation_id>/reject/', reject_violation, name='reject_violation'),
    path('violations/<str:violation_id>/mark-paid/', mark_violation_paid, name='mark_violation_paid'),
    path('violations/<str:violation_id>/timeline/', get_violation_timeline, name='get_violation_timeline'),
    
    # Overdue
    path('violations/overdue/', get_overdue_violations, name='get_overdue_violations'),
    
    # Appeals
    path('appeals/', get_appeals, name='get_appeals'),
    path('appeals/create/', create_appeal, name='create_appeal'),
    path('appeals/<str:appeal_id>/', get_appeal_detail, name='get_appeal_detail'),
    path('appeals/<str:appeal_id>/update/', update_appeal, name='update_appeal'),
    path('appeals/<str:appeal_id>/approve/', approve_appeal, name='approve_appeal'),
    path('appeals/<str:appeal_id>/reject/', reject_appeal, name='reject_appeal'),
    path('appeals/<str:appeal_id>/timeline/', get_appeal_timeline, name='get_appeal_timeline'),
    
    # Enforcement Actions
    path('enforcement-actions/', get_enforcement_actions, name='get_enforcement_actions'),
    path('enforcement-actions/create/', create_enforcement_action, name='create_enforcement_action'),
    path('enforcement-actions/<str:action_id>/', get_enforcement_action_detail, name='get_enforcement_action_detail'),
    path('enforcement-actions/<str:action_id>/update/', update_enforcement_action, name='update_enforcement_action'),
    path('enforcement-actions/<str:action_id>/verify-compliance/', verify_compliance, name='verify_compliance'),
    
    # Statistics and Reports
    path('statistics/violations/', get_violation_statistics, name='get_violation_statistics'),
    path('statistics/enforcement/', get_enforcement_summary, name='get_enforcement_summary'),
    path('reports/regulatory/', get_regulatory_report, name='get_regulatory_report'),
    path('reports/export-csv/', export_violations_csv, name='export_violations_csv'),
    
    # Alerts & Zone Summary
    path('alerts/', get_alerts, name='get_alerts'),
    path('zones/compliance-summary/', get_zone_compliance_summary, name='get_zone_compliance_summary'),
    
    # Fine Configuration Management
    path('config/fines/', get_fine_configuration, name='get_fine_configuration'),
    path('config/fines/update/', update_fine_configuration, name='update_fine_configuration'),
    path('config/fines/bulk-update/', bulk_update_fines, name='bulk_update_fines'),
    
    # Fine Calculator (separate from violations)
    path('config/fine-calculator/', calculate_fine_preview, name='fine_calculator_preview'),

    # Email Configuration
    path('config/email/', get_email_config, name='get_email_config'),
    path('config/email/update/', update_email_config, name='update_email_config'),
    path('config/email/test/', test_email_config, name='test_email_config'),

    # AQI Breakpoint Configuration
    path('config/aqi-breakpoints/', get_aqi_breakpoints, name='get_aqi_breakpoints'),
    path('config/aqi-breakpoints/update/', update_aqi_breakpoints, name='update_aqi_breakpoints'),

    # PEQS Threshold Configuration
    path('config/peqs-thresholds/', get_peqs_thresholds, name='get_peqs_thresholds'),
    path('config/peqs-thresholds/update/', update_peqs_thresholds, name='update_peqs_thresholds'),
]
