import { useAuth } from '../../context/AuthContext';
import { hasPermission as checkPermission } from '../../utils/permissions';

export function ProtectedRoute({ children, requiredPermission, fallback }) {
  const { user, isAuthenticated } = useAuth();

  if (!isAuthenticated) {
    return fallback || (
      <div className="p-8">
        <div className="max-w-2xl mx-auto text-center">
          <div className="bg-red-50 border border-red-200 p-8 rounded-2xl">
            <h2 className="text-xl font-black text-red-900 mb-2">Access Denied</h2>
            <p className="text-red-700">Please log in to access this page.</p>
          </div>
        </div>
      </div>
    );
  }

  if (requiredPermission) {
    if (!checkPermission(user?.role, requiredPermission)) {
      return (
        <div className="p-8">
          <div className="max-w-2xl mx-auto text-center">
            <div className="bg-red-50 border border-red-200 p-8 rounded-2xl">
              <h2 className="text-xl font-black text-red-900 mb-2">Access Denied</h2>
              <p className="text-red-700">You don't have permission to access this section.</p>
            </div>
          </div>
        </div>
      );
    }
  }

  return children;
}