import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  deleteCurrentAccount,
  fetchCurrentUser,
  loginUser,
  registerUser,
  setAuthToken,
  setUnauthorizedHandler,
} from '../services/api.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);

  const applySession = useCallback((authPayload) => {
    setAuthToken(authPayload.access_token);
    setToken(authPayload.access_token);
    setUser(authPayload.user);
  }, []);

  const logout = useCallback(() => {
    setAuthToken(null);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(logout);
    return () => setUnauthorizedHandler(null);
  }, [logout]);

  const login = useCallback(
    async ({ email, password }) => {
      setLoading(true);
      try {
        const data = await loginUser({ email, password });
        applySession(data);
        return data.user;
      } finally {
        setLoading(false);
      }
    },
    [applySession]
  );

  const register = useCallback(
    async ({ name, email, password }) => {
      setLoading(true);
      try {
        const data = await registerUser({ name, email, password });
        applySession(data);
        return data.user;
      } finally {
        setLoading(false);
      }
    },
    [applySession]
  );

  const refreshUser = useCallback(async () => {
    if (!token) {
      return null;
    }
    setLoading(true);
    try {
      const current = await fetchCurrentUser();
      setUser(current);
      return current;
    } catch (err) {
      if (err?.response?.status === 401) {
        logout();
      }
      throw err;
    } finally {
      setLoading(false);
    }
  }, [token, logout]);

  const deleteAccount = useCallback(async () => {
    await deleteCurrentAccount();
    logout();
  }, [logout]);

  const value = {
    token,
    user,
    loading,
    isAuthenticated: Boolean(token && user),
    login,
    register,
    refreshUser,
    logout,
    deleteAccount,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return ctx;
}
