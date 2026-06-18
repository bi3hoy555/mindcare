// src/pages/Login.tsx
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import toast from "react-hot-toast";

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [form, setForm] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await login(form.email, form.password);
      nav("/dashboard");
    } catch (err: any) {
      toast.error(err.response?.data?.error || "فشل تسجيل الدخول");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#10002B] via-[#1E0050] to-[#3A0078] flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-gradient-to-br from-[#7209B7] to-[#F72585] rounded-2xl flex items-center justify-center text-3xl mx-auto mb-4 shadow-lg shadow-purple-500/30">
            🔮
          </div>
          <h1 className="text-2xl font-black text-white">منصة الدعم النفسي</h1>
          <p className="text-purple-300 text-sm mt-1">مرحباً بك مجدداً</p>
        </div>

        <form
          onSubmit={submit}
          className="bg-white/10 backdrop-blur-xl rounded-3xl p-8 border border-white/20 shadow-2xl"
        >
          <h2 className="text-xl font-bold text-white mb-6">تسجيل الدخول</h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm text-purple-200 mb-1.5 font-medium">
                البريد الإلكتروني
              </label>
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) =>
                  setForm((p) => ({ ...p, email: e.target.value }))
                }
                placeholder="example@email.com"
                className="w-full bg-white/10 border border-white/20 rounded-xl px-4 py-3 text-white placeholder-purple-300/50 focus:outline-none focus:border-purple-400 focus:ring-2 focus:ring-purple-500/20 transition-all text-sm"
              />
            </div>

            <div>
              <label className="block text-sm text-purple-200 mb-1.5 font-medium">
                كلمة المرور
              </label>

              <div className="relative">
                <input
                  type={showPassword ? "text" : "password"}
                  value={form.password}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, password: e.target.value }))
                  }
                  placeholder="••••••••"
                  className="w-full bg-white/10 border border-white/20 rounded-xl px-4 py-3 text-white placeholder-purple-300/50 focus:outline-none focus:border-purple-400 transition-all text-sm"
                />

                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-xl"
                >
                  {showPassword ? "🙈" : "👁️"}
                </button>
              </div>
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-6 py-3.5 rounded-xl font-bold text-white bg-gradient-to-r from-[#7209B7] to-[#F72585] hover:opacity-90 disabled:opacity-50 transition-all shadow-lg shadow-purple-500/30"
          >
            {loading ? "⏳ جارٍ الدخول..." : "🔐 دخول"}
          </button>

          <p className="text-center text-purple-300 text-sm mt-4">
            ليس لديك حساب؟{" "}
            <Link
              to="/register"
              className="text-[#F72585] font-bold hover:underline"
            >
              سجّل الآن
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────
// src/pages/Register.tsx
export function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [form, setForm] = useState({
    fullName: "",
    email: "",
    password: "",
    gender: "",
  });

  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const upd =
    (k: string) =>
    (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
      setForm((p) => ({ ...p, [k]: e.target.value }));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (form.password.length < 8) {
      toast.error("كلمة المرور يجب أن تكون 8 أحرف على الأقل");
      return;
    }

    setLoading(true);

    try {
      await register(form);

      toast.success("تم إنشاء الحساب بنجاح");

      nav("/login");
    } catch (err: any) {
      toast.error(err.response?.data?.error || "فشل إنشاء الحساب");
    } finally {
      setLoading(false);
    }
  };

  const field = (
    label: string,
    key: string,
    type = "text",
    placeholder = "",
  ) => (
    <div>
      <label className="block text-sm text-purple-200 mb-1.5 font-medium">
        {label}
      </label>
      <input
        type={type}
        required
        value={(form as any)[key]}
        onChange={upd(key)}
        placeholder={placeholder}
        className="w-full bg-white/10 border border-white/20 rounded-xl px-4 py-3 text-white placeholder-purple-300/50 focus:outline-none focus:border-purple-400 transition-all text-sm"
      />
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#10002B] via-[#1E0050] to-[#3A0078] flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="w-16 h-16 bg-gradient-to-br from-[#7209B7] to-[#F72585] rounded-2xl flex items-center justify-center text-3xl mx-auto mb-4 shadow-lg shadow-purple-500/30">
            🔮
          </div>
          <h1 className="text-2xl font-black text-white">إنشاء حساب جديد</h1>
        </div>

        <form
          onSubmit={submit}
          className="bg-white/10 backdrop-blur-xl rounded-3xl p-8 border border-white/20 shadow-2xl space-y-4"
        >
          {field("الاسم الكامل", "fullName")}
          {field("البريد الإلكتروني", "email", "email", "example@email.com")}
          <div>
            <label className="block text-sm text-purple-200 mb-1.5 font-medium">
              كلمة المرور (8 أحرف)
            </label>

            <div className="relative">
              <input
                type={showPassword ? "text" : "password"}
                value={form.password}
                onChange={upd("password")}
                placeholder="••••••••"
                className="w-full bg-white/10 border border-white/20 rounded-xl px-4 py-3 text-white placeholder-purple-300/50 focus:outline-none focus:border-purple-400 transition-all text-sm"
              />

              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-purple-300 hover:text-white"
              >
                {showPassword ? "🙈" : "👁️"}
              </button>
            </div>
          </div>

          <div>
            <label className="block text-sm text-purple-200 mb-1.5 font-medium">
              الجنس
            </label>
            <select
              value={form.gender}
              onChange={upd("gender")}
              className="w-full bg-white/15 border border-white/10 rounded-xl px-4 py-3 text-black focus:outline-none transition-all text-sm"
            >
              <option value="">اختر...</option>
              <option value="Male">ذكر</option>
              <option value="Female">أنثى</option>
              <option value="Other">أفضل عدم الإفصاح</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3.5 rounded-xl font-bold text-white bg-gradient-to-r from-[#7209B7] to-[#F72585] hover:opacity-90 disabled:opacity-50 transition-all shadow-lg shadow-purple-500/30"
          >
            {loading ? "⏳ جارٍ الإنشاء..." : "✨ إنشاء الحساب"}
          </button>

          <p className="text-center text-purple-300 text-sm">
            لديك حساب؟{" "}
            <Link
              to="/login"
              className="text-[#F72585] font-bold hover:underline"
            >
              سجّل دخولك
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
