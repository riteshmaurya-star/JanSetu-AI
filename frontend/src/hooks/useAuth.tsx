import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  type ReactNode,
} from "react";
import { Navigate, useLocation } from "react-router-dom";
import { authAPI } from "@/services/api";
import type { User, UserRole } from "@/types";
import { LoadingSpinner } from "@/components/LoadingSpinner";

// ─── Context ─────────────────────────────────────────────────────────────────

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, displayName: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

// ─── Provider ────────────────────────────────────────────────────────────────

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const data = await authAPI.getMe();
      setUser(data);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        // Fetch CSRF token first to seed the cookie
        await authAPI.getCSRFToken();
      } catch {
        // non-critical
      }
      await refreshUser();
      setLoading(false);
    })();
  }, [refreshUser]);

  const login = useCallback(
    async (email: string, password: string) => {
      await authAPI.login({ email, password });
      // After login, refresh CSRF token (server may rotate it)
      try {
        await authAPI.getCSRFToken();
      } catch {
        // non-critical
      }
      await refreshUser();
    },
    [refreshUser]
  );

  const register = useCallback(
    async (email: string, displayName: string, password: string) => {
      await authAPI.register({
        email,
        display_name: displayName,
        password,
      });
      // Auto-login after register
      await login(email, password);
    },
    [login]
  );

  const logout = useCallback(async () => {
    try {
      await authAPI.logout();
    } catch {
      // even if the server call fails, clear client state
    }
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

// ─── Hook ────────────────────────────────────────────────────────────────────

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}

// ─── Route Guards ────────────────────────────────────────────────────────────

function roleDashboard(role: UserRole): string {
  switch (role) {
    case "admin":
      return "/admin";
    case "officer":
      return "/officer";
    case "citizen":
    default:
      return "/dashboard";
  }
}

interface ProtectedRouteProps {
  children: ReactNode;
  role?: UserRole;
}

export function ProtectedRoute({ children, role }: ProtectedRouteProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // If a specific role is required and user doesn't match, redirect to their dashboard
  if (role && user.role !== role) {
    return <Navigate to={roleDashboard(user.role)} replace />;
  }

  return <>{children}</>;
}

export function RoleRoute() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return <Navigate to={roleDashboard(user.role)} replace />;
}
