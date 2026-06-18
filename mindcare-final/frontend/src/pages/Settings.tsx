// src/pages/Settings.tsx
import { useAuth } from '@/context/AuthContext'
import { useNavigate } from 'react-router-dom'

export default function Settings() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  const initial = user?.fullName?.[0] || '؟'

  return (
    <div className="flex-1 overflow-y-auto bg-[#FBF9FF]">

      {/* ── Header ── */}
      <div className="bg-gradient-to-l from-[#3A0078] to-[#7209B7] px-6 py-8 relative overflow-hidden">
        <div className="absolute inset-0 opacity-10 pointer-events-none"
          style={{ background: 'radial-gradient(circle at 20% 50%, #fff 0%, transparent 70%)' }} />
        <div className="relative flex items-center gap-5">
          <div className="w-16 h-16 rounded-2xl bg-white/20 backdrop-blur-sm border-2 border-white/30 flex items-center justify-center text-white text-2xl font-black shadow-xl">
            {initial}
          </div>
          <div>
            <h1 className="text-xl font-black text-white leading-tight">{user?.fullName}</h1>
            <p className="text-purple-200 text-sm mt-0.5">{user?.email}</p>
            <div className="mt-2 inline-flex items-center gap-1.5 bg-white/15 border border-white/20 rounded-full px-3 py-1">
              <div className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse" />
              <span className="text-[11px] text-purple-100 font-medium">حساب نشط</span>
            </div>
          </div>
        </div>
      </div>

      <div className="px-5 py-5 space-y-4">

        {/* ── Account Info ── */}
        <div className="bg-white rounded-2xl border border-purple-50 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-purple-50">
            <h2 className="font-bold text-gray-800 text-sm flex items-center gap-2">
              <span>👤</span> معلومات الحساب
            </h2>
          </div>
          <div className="divide-y divide-purple-50/70">
            <div className="flex items-center gap-4 px-5 py-4">
              <div className="w-8 h-8 rounded-xl bg-purple-50 flex items-center justify-center text-base flex-shrink-0">🙍</div>
              <div className="flex-1 min-w-0">
                <div className="text-[11px] text-gray-400 font-medium">الاسم الكامل</div>
                <div className="text-sm font-bold text-gray-800 truncate">{user?.fullName || '—'}</div>
              </div>
            </div>
            <div className="flex items-center gap-4 px-5 py-4">
              <div className="w-8 h-8 rounded-xl bg-purple-50 flex items-center justify-center text-base flex-shrink-0">📧</div>
              <div className="flex-1 min-w-0">
                <div className="text-[11px] text-gray-400 font-medium">البريد الإلكتروني</div>
                <div className="text-sm font-bold text-gray-800 truncate">{user?.email || '—'}</div>
              </div>
            </div>
          </div>
        </div>

        {/* ── About App ── */}
        <div className="bg-white rounded-2xl border border-purple-50 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-purple-50">
            <h2 className="font-bold text-gray-800 text-sm flex items-center gap-2">
              <span>🔮</span> عن التطبيق
            </h2>
          </div>
          <div className="divide-y divide-purple-50/70">
            {[
              { icon: '💜', label: 'الاسم', val: 'MindCare' },
              { icon: '🏥', label: 'الهدف', val: 'دعم صحتك النفسية' },
              { icon: '🛡️', label: 'الأمان', val: 'بياناتك محمية وسرية' },
            ].map(item => (
              <div key={item.label} className="flex items-center gap-4 px-5 py-3.5">
                <div className="w-8 h-8 rounded-xl bg-purple-50 flex items-center justify-center text-base flex-shrink-0">{item.icon}</div>
                <div className="flex-1">
                  <div className="text-[11px] text-gray-400 font-medium">{item.label}</div>
                  <div className="text-sm font-semibold text-gray-700">{item.val}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* ── Logout ── */}
        <button
          onClick={handleLogout}
          className="w-full py-4 rounded-2xl border-2 border-red-100 text-red-500 font-bold text-sm hover:bg-red-50 hover:border-red-200 transition-all flex items-center justify-center gap-2 group"
        >
          <span className="text-xl group-hover:scale-110 transition-transform">🚪</span>
          تسجيل الخروج
        </button>

        <p className="text-center text-[11px] text-gray-300 pb-2">MindCare v1.0 — مصنوع بـ 💜</p>
      </div>
    </div>
  )
}
