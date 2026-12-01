import React, { createContext, useContext, useEffect, useState } from 'react';
import apiService from '../services/api';
import { AuthUser } from '../types';

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  loginModalOpen: boolean;
  setLoginModalOpen: (open: boolean) => void;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [loginModalOpen, setLoginModalOpen] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('churniq_token');
    if (!token) {
      setLoading(false);
      return;
    }
    apiService
      .getMe()
      .then((u) => setUser(u))
      .catch(() => localStorage.removeItem('churniq_token'))
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiService.login(email, password);
    localStorage.setItem('churniq_token', res.access_token);
    setUser(res.user);
    setLoginModalOpen(false);
  };

  const logout = () => {
    localStorage.removeItem('churniq_token');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, loginModalOpen, setLoginModalOpen, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = (): AuthContextValue => {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
};
