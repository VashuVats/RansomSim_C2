import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [authToken, setAuthToken] = useState(null);
  const [username, setUsername] = useState(null);

  // Initialize from localStorage once
  useEffect(() => {
    const token = localStorage.getItem('authToken');
    const user = localStorage.getItem('username');
    if (token) setAuthToken(token);
    if (user) setUsername(user);
  }, []);

  const login = useCallback((token, user) => {
    localStorage.setItem('authToken', token);
    if (user !== undefined && user !== null) {
      localStorage.setItem('username', user);
      setUsername(user);
    }
    setAuthToken(token);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('authToken');
    localStorage.removeItem('username');
    setAuthToken(null);
    setUsername(null);
  }, []);

  const value = useMemo(() => ({ authToken, username, login, logout }), [authToken, username, login, logout]);

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within an AuthProvider');
  return ctx;
}
