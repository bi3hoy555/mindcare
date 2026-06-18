// src/components/layout/Sidebar.tsx
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

interface NavItem {
  to: string
  label: string
  icon: string
  ariaLabel?: string
}

const NAV_ITEMS: NavItem[] = [
  { to: '/dashboard',   label: 'الرئيسية',  icon: '🏠', ariaLabel: 'لوحة التحكم' },
  { to: '/chat',        label: 'محادثة',    icon: '💬', ariaLabel: 'محادثة مع المساعد' },
  { to: '/mood',        label: 'المزاج',    icon: '📝', ariaLabel: 'سجل المزاج' },
  { to: '/assessments', label: 'تقييمات',   icon: '📋', ariaLabel: 'مقاييس الصحة النفسية' },
  { to: '/sentiment',   label: 'مشاعر',     icon: '🧠', ariaLabel: 'تحليل المشاعر' },
  { to: '/stats',       label: 'إحصاء',     icon: '📊', ariaLabel: 'الإحصائيات' },
  { to: '/recs',        label: 'توصيات',    icon: '💡', ariaLabel: 'التوصيات' },
  { to: '/detox',       label: 'Detox',     icon: '📵', ariaLabel: 'Digital Detox' },
  { to: '/crisis',      label: 'طوارئ',     icon: '🆘', ariaLabel: 'دعم الأزمات' },
  { to: '/settings',   label: 'إعدادات',   icon: '⚙️', ariaLabel: 'إعدادات الحساب' },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <nav
      className="w-[72px] bg-white border-l border-gray-100 flex flex-col h-full shadow-sm flex-shrink-0"
      aria-label="القائمة الجانبية"
      role="navigation"
    >
      {/* Brand */}
      <div className="h-14 flex items-center justify-center border-b border-gray-100" aria-label="MindCare">
        <span className="text-2xl">🔮</span>
      </div>

      {/* Avatar */}
      <div className="flex justify-center py-3 border-b border-gray-100">
        <div
          className="w-9 h-9 rounded-full bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-white text-sm font-black"
          title={user?.fullName}
          aria-label={`مرحباً ${user?.fullName}`}
        >
          {user?.fullName?.[0] || '؟'}
        </div>
      </div>

      {/* Nav links */}
      <ul className="flex-1 overflow-y-auto py-2 px-1.5 space-y-0.5" role="list">
        {NAV_ITEMS.map(item => (
          <li key={item.to} role="listitem">
            <NavLink
              to={item.to}
              title={item.ariaLabel ?? item.label}
              aria-label={item.ariaLabel ?? item.label}
              className={({ isActive }) =>
                `flex flex-col items-center gap-0.5 w-full py-2 px-1 rounded-xl transition-all
                 focus:outline-none focus:ring-2 focus:ring-purple-400
                 ${isActive
                   ? 'bg-gradient-to-b from-[#7209B7] to-[#9B2BFF] text-white shadow-md shadow-purple-200'
                   : 'text-gray-400 hover:bg-purple-50 hover:text-purple-700'
                 }`
              }
            >
              <span className="text-lg leading-none" aria-hidden="true">{item.icon}</span>
              <span className="text-[9.5px] leading-tight text-center w-full truncate font-semibold mt-0.5">
                {item.label}
              </span>
            </NavLink>
          </li>
        ))}
      </ul>

      {/* Logout */}
      <div className="px-1.5 pb-3 border-t border-gray-100 pt-2">
        <button
          onClick={handleLogout}
          aria-label="تسجيل الخروج"
          title="تسجيل الخروج"
          className="w-full flex flex-col items-center gap-0.5 py-2 px-1 rounded-xl text-gray-400 hover:bg-red-50 hover:text-red-500 transition-colors focus:outline-none focus:ring-2 focus:ring-red-400"
        >
          <span className="text-lg leading-none" aria-hidden="true">🚪</span>
          <span className="text-[9.5px] leading-tight font-semibold">خروج</span>
        </button>
      </div>
    </nav>
  )
}
