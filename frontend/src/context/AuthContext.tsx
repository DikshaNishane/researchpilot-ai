import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { User } from "@/types/api";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: { email: string; full_name: string; password: string; institution?: string }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("rp_token"));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("rp_user");
    if (!raw) return null;
    try {
      return JSON.parse(raw) as User;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(Boolean(localStorage.getItem("rp_token")));

  const refreshUser = useCallback(async () => {
    const activeToken = localStorage.getItem("rp_token");
    if (!activeToken) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get<User>("/auth/me");
      setUser(data);
      localStorage.setItem("rp_user", JSON.stringify(data));
    } catch {
      localStorage.removeItem("rp_token");
      localStorage.removeItem("rp_user");
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (email: string, password: string) => {
    const { data } = await api.post<{ access_token: string; user: User }>("/auth/login", { email, password });
    localStorage.setItem("rp_token", data.access_token);
    localStorage.setItem("rp_user", JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  };

  const register = async (payload: { email: string; full_name: string; password: string; institution?: string }) => {
    const { data } = await api.post<{ access_token: string; user: User }>("/auth/register", payload);
    localStorage.setItem("rp_token", data.access_token);
    localStorage.setItem("rp_user", JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore network errors on stateless logout
    }
    localStorage.removeItem("rp_token");
    localStorage.removeItem("rp_user");
    localStorage.removeItem("rp_active_project");
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
