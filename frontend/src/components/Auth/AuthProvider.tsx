"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import { useRouter } from "next/navigation";
import { api, ApiClientError } from "@/lib/api";
import type {
  AuthUser,
  AuthResponse,
  LoginRequest,
  RegisterRequest,
} from "@/types/api";

// ── Context shape ──────────────────────────────────────────────

interface AuthContextValue {
  user: AuthUser | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (data: LoginRequest) => Promise<string | null>;
  register: (data: RegisterRequest) => Promise<string | null>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// ── Token helpers ──────────────────────────────────────────────

const TOKEN_KEY = "auth_token";
const USER_KEY = "auth_user";

function persistAuth(token: string, user: AuthUser) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  // Also set as cookie so the Next.js middleware (edge) can read it
  document.cookie = `${TOKEN_KEY}=${token}; path=/; max-age=${60 * 60 * 24 * 7}; SameSite=Lax`;
}

function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  document.cookie = `${TOKEN_KEY}=; path=/; max-age=0`;
}

function loadPersistedUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

// ── Provider Component ─────────────────────────────────────────

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  // Hydrate from localStorage on mount
  useEffect(() => {
    const persisted = loadPersistedUser();
    if (persisted) {
      setUser(persisted);
    }
    setIsLoading(false);
  }, []);

  // ── Login ──────────────────────────────────────────────────

  const login = useCallback(
    async (data: LoginRequest): Promise<string | null> => {
      try {
        const res = await api.post<AuthResponse>("/api/auth/login", data);
        const user: AuthUser = {
          id: res.business_id,
          email: data.email,
          business_id: res.business_id,
          business_name: res.business_name,
        };
        persistAuth(res.access_token, user);
        setUser(user);
        router.push("/dashboard");
        return null; // no error
      } catch (err) {
        return err instanceof ApiClientError
          ? err.message
          : "Error al iniciar sesión. Intenta de nuevo.";
      }
    },
    [router]
  );

  // ── Register ───────────────────────────────────────────────

  const register = useCallback(
    async (data: RegisterRequest): Promise<string | null> => {
      try {
        const res = await api.post<AuthResponse>("/api/auth/register", data);
        const user: AuthUser = {
          id: res.business_id,
          email: data.email,
          business_id: res.business_id,
          business_name: res.business_name,
        };
        persistAuth(res.access_token, user);
        setUser(user);
        router.push("/dashboard");
        return null;
      } catch (err) {
        return err instanceof ApiClientError
          ? err.message
          : "Error al crear la cuenta. Intenta de nuevo.";
      }
    },
    [router]
  );

  // ── Logout ─────────────────────────────────────────────────

  const logout = useCallback(() => {
    clearAuth();
    setUser(null);
    router.push("/login");
  }, [router]);

  // ── Context value (memoized) ───────────────────────────────

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isLoading,
      isAuthenticated: !!user,
      login,
      register,
      logout,
    }),
    [user, isLoading, login, register, logout]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// ── Hook ───────────────────────────────────────────────────────

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
