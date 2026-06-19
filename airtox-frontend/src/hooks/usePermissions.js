import { hasPermission, ROLE_PERMISSIONS } from '../utils/permissions';

export function usePermissions(userRole) {
  return {
    hasPermission: (permission) => hasPermission(userRole, permission),
    permissions: ROLE_PERMISSIONS[userRole] || ROLE_PERMISSIONS.facility_manager,
  };
}
