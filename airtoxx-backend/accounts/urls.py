from django.urls import path, include
from .views import (
    login_user,
    register_user,
    get_user_profile,
    update_user_profile,
    change_password,
    logout_user,
    get_organization_users,
    get_user_sessions,
    get_my_organization,
    # Super Admin endpoints
    get_all_users,
    create_user,
    manage_user,
    get_system_stats,
    get_all_organizations,
    create_organization,
    manage_organization,
    # Facility Manager endpoints
    get_facility_managers,
    invite_facility_manager,
    manage_facility_manager
)
from .permission_views import (
    get_all_permissions,
    get_role_permissions,
    get_role_permission_detail,
    update_role_permissions,
    get_permission_audit_logs,
    seed_permissions
)

urlpatterns = [
    # Authentication endpoints
    path('login/', login_user, name='login_user'),
    path('register/', register_user, name='register_user'),
    path('logout/', logout_user, name='logout_user'),
    
    # User profile endpoints
    path('profile/', get_user_profile, name='get_user_profile'),
    path('profile/update/', update_user_profile, name='update_user_profile'),
    path('profile/change-password/', change_password, name='change_password'),
    
    # Organization endpoints
    path('organization/users/', get_organization_users, name='get_organization_users'),
    path('organization/my-organization/', get_my_organization, name='get_my_organization'),
    
    # Session management
    path('sessions/', get_user_sessions, name='get_user_sessions'),
    
    # Audit logging endpoints
    path('audit/', include('accounts.audit_urls')),
    
    # Super Admin endpoints
    path('admin/users/', get_all_users, name='get_all_users'),
    path('admin/users/create/', create_user, name='create_user'),
    path('admin/users/<str:user_id>/', manage_user, name='manage_user'),
    path('admin/stats/', get_system_stats, name='get_system_stats'),
    path('admin/organizations/', get_all_organizations, name='get_all_organizations'),
    path('admin/organizations/create/', create_organization, name='create_organization'),
    path('admin/organizations/<str:org_id>/', manage_organization, name='manage_organization'),
    
    # Facility Manager endpoints (Facility Owner)
    path('managers/', get_facility_managers, name='get_facility_managers'),
    path('managers/invite/', invite_facility_manager, name='invite_facility_manager'),
    path('managers/<str:manager_id>/', manage_facility_manager, name='manage_facility_manager'),
    
    # Permission Management endpoints (Super Admin only)
    path('admin/permissions/', get_all_permissions, name='get_all_permissions'),
    path('admin/permissions/roles/', get_role_permissions, name='get_role_permissions'),
    path('admin/permissions/roles/<str:role>/', get_role_permission_detail, name='get_role_permission_detail'),
    path('admin/permissions/roles/<str:role>/update/', update_role_permissions, name='update_role_permissions'),
    path('admin/permissions/audit/', get_permission_audit_logs, name='get_permission_audit_logs'),
    path('admin/permissions/seed/', seed_permissions, name='seed_permissions'),
]