import {
  createContext,
  useContext,
  useState,
  useEffect,
  ReactNode,
} from "react";
import { authApi } from "../services/api";
import toast from "react-hot-toast";

interface User {
  id: number;
  fullName: string;
  email: string;
}

interface AuthCtx {
  user: User | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: any) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const stored = localStorage.getItem("user");

    if (stored) {
      setUser(JSON.parse(stored));
    }

    setLoading(false);
  }, []);

  const login = async (email: string, password: string) => {
    const { data } = await authApi.login({ email, password });

    localStorage.setItem("access_token", data.accessToken);
    localStorage.setItem("refresh_token", data.refreshToken);

    const u = {
      id: data.userId,
      fullName: data.fullName,
      email: data.email,
    };

    localStorage.setItem("user", JSON.stringify(u));
    setUser(u);

    toast.success(`مرحباً ${u.fullName}! 👋`);
  };

  // لا يتم تسجيل الدخول تلقائياً بعد إنشاء الحساب
  const register = async (formData: any) => {
    await authApi.register(formData);

    toast.success("تم إنشاء الحساب بنجاح! 🎉");
  };

  const logout = () => {
    authApi.logout().catch(() => {});

    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("user");

    setUser(null);

    toast.success("تم تسجيل الخروج");
  };

  return (
    <Ctx.Provider
      value={{
        user,
        loading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </Ctx.Provider>
  );
}

export const useAuth = () => {
  const ctx = useContext(Ctx);

  if (!ctx) {
    throw new Error("useAuth must be inside AuthProvider");
  }

  return ctx;
};
