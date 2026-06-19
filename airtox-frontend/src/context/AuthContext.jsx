import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { login as apiLogin, register as apiRegister, logout as apiLogout } from '../api/auth';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [authToken, setAuthToken] = useState(() => localStorage.getItem('authToken'));
  const [refreshToken, setRefreshToken] = useState(() => localStorage.getItem('refreshToken'));
  const [user, setUser] = useState(() => {
    try {
      const stored = localStorage.getItem('user');
      return stored ? JSON.parse(stored) : null;
    } catch {
      return null;
    }
  });
  const [isLoading, setIsLoading] = useState(false);

  const storeAuth = useCallback((token, refresh, userData) => {
    localStorage.setItem('authToken', token);
    localStorage.setItem('refreshToken', refresh);
    localStorage.setItem('user', JSON.stringify(userData));
    setAuthToken(token);
    setRefreshToken(refresh);
    setUser(userData);
  }, []);

  const clearAuth = useCallback(() => {
    localStorage.removeItem('authToken');
    localStorage.removeItem('refreshToken');
    localStorage.removeItem('user');
    setAuthToken(null);
    setRefreshToken(null);
    setUser(null);
  }, []);

  const login = useCallback(async (email, password, role) => {
    setIsLoading(true);
    try {
      const data = await apiLogin(email, password, role);
      const token = data.token || data.data?.access;
      const refresh = data.refresh || data.data?.refresh;
      const userData = data.user || data.data?.user;
      storeAuth(token, refresh, userData);
      return userData;
    } finally {
      setIsLoading(false);
    }
  }, [storeAuth]);

  const register = useCallback(async (email, password, role, orgData) => {
    setIsLoading(true);
    try {
      const data = await apiRegister(email, password, role, orgData);
      return data;
    } finally {
      setIsLoading(false);
    }
  }, []);

  const logout = useCallback(async () => {
    if (authToken) {
      try { await apiLogout(authToken); } catch {}
    }
    clearAuth();
  }, [authToken, clearAuth]);

  const value = {
    authToken,
    refreshToken,
    user,
    isLoading,
    isAuthenticated: !!authToken && !!user,
    login,
    register,
    logout,
    clearAuth,
    storeAuth,
    setUser,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}

export default AuthContext;
