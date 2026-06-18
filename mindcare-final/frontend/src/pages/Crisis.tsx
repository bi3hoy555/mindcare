// src/pages/Crisis.tsx

const LINES = [
  {
    name: 'خط دعم الصحة النفسية',
    num: '08008880700',
    flag: '🧠',
    note: 'مجاناً — على مدار الساعة',
    color: 'from-purple-500 to-violet-600',
    bg: '#F5F0FF',
    border: '#D8C8FF',
    text: '#5B0EA6',
  },
  {
    name: 'الطوارئ والإسعاف',
    num: '123',
    flag: '🚑',
    note: 'حالات الطوارئ الفورية',
    color: 'from-red-500 to-rose-600',
    bg: '#FFF0F0',
    border: '#FFC2C2',
    text: '#B80000',
  },
  {
    name: 'الشرطة',
    num: '122',
    flag: '🚔',
    note: 'الأمن العام',
    color: 'from-blue-500 to-indigo-600',
    bg: '#F0F4FF',
    border: '#C2D0FF',
    text: '#0029B8',
  },
  {
    name: 'خط نجدة الطفل',
    num: '16000',
    flag: '👶',
    note: 'حماية الطفل — مجاناً',
    color: 'from-pink-500 to-rose-500',
    bg: '#FFF0F9',
    border: '#FFC2E8',
    text: '#A80060',
  },
  {
    name: 'الدفاع المدني',
    num: '180',
    flag: '🚒',
    note: 'الحوادث والكوارث',
    color: 'from-orange-500 to-amber-500',
    bg: '#FFF8F0',
    border: '#FFDBAA',
    text: '#8C4500',
  },
]

const STEPS = [
  { icon: '🌬️', title: 'تنفس ببطء', desc: 'خذ 5 أنفاس عميقة — شهيق 4 ثوانٍ، حبس 4، زفير 6' },
  { icon: '📞', title: 'اتصل بشخص تثق به', desc: 'أخبره بما تشعر به — لست وحدك في هذا' },
  { icon: '🏥', title: 'اطلب مساعدة متخصصة', desc: 'المتخصصون هنا لمساعدتك دون حكم أو إدانة' },
  { icon: '🚶', title: 'غيّر مكانك', desc: 'إذا كنت في خطر، ابتعد عن المكان والأشياء الخطرة الآن' },
]

export default function Crisis() {
  return (
    <div className="flex-1 overflow-y-auto bg-[#FBF9FF]">

      {/* ── Hero Banner ── */}
      <div className="bg-gradient-to-l from-red-600 via-rose-600 to-pink-700 px-6 py-8 relative overflow-hidden">
        <div className="absolute inset-0 opacity-10 pointer-events-none select-none"
          style={{ background: 'radial-gradient(circle at 80% 50%, #fff 0%, transparent 60%)' }} />
        <div className="relative flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <span className="text-3xl animate-pulse">🆘</span>
              <h1 className="text-3xl font-black text-white tracking-tight">موارد الأزمات</h1>
            </div>
            <p className="text-red-100 text-sm max-w-md leading-relaxed">
              إذا كنت في خطر الآن — اتصل فوراً بأحد الأرقام أدناه.<br />
              أنت لست وحدك، والمساعدة متاحة على مدار الساعة.
            </p>
          </div>
          <div className="hidden sm:flex flex-col items-center gap-1 bg-white/20 rounded-2xl px-4 py-3 backdrop-blur-sm border border-white/30 flex-shrink-0">
            <span className="text-4xl font-black text-white leading-none">123</span>
            <span className="text-[11px] text-red-100 font-medium">الطوارئ</span>
          </div>
        </div>
      </div>

      <div className="px-5 py-5 space-y-4">

        {/* ── Phone Numbers ── */}
        <div>
          <h2 className="text-xs font-bold text-gray-400 uppercase tracking-widest mb-3 px-1">
            أرقام الدعم — مصر
          </h2>
          <div className="space-y-3">
            {LINES.map(l => (
              <a
                key={l.num}
                href={`tel:${l.num}`}
                style={{ background: l.bg, borderColor: l.border }}
                className="flex items-center gap-4 p-4 rounded-2xl border transition-all hover:shadow-md hover:scale-[1.01] active:scale-[0.99]"
              >
                <div className={`w-12 h-12 rounded-2xl bg-gradient-to-br ${l.color} flex items-center justify-center text-2xl shadow-md flex-shrink-0`}>
                  {l.flag}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-bold text-gray-800 text-sm leading-tight">{l.name}</div>
                  <div className="text-xs text-gray-500 mt-0.5">{l.note}</div>
                </div>
                <div
                  style={{ color: l.text }}
                  className="text-xl font-black tabular-nums flex-shrink-0 flex items-center gap-2"
                >
                  {l.num}
                  <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" opacity="0.5">
                    <path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 12 19.79 19.79 0 0 1 1.6 3.42 2 2 0 0 1 3.56 1h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 8.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>
                  </svg>
                </div>
              </a>
            ))}
          </div>
        </div>

        {/* ── Crisis Steps ── */}
        <div className="bg-white rounded-2xl border border-purple-50 shadow-sm overflow-hidden">
          <div className="px-5 py-4 border-b border-purple-50">
            <h2 className="font-bold text-gray-800 flex items-center gap-2">
              <span>🛡️</span> خطوات التعامل مع الأزمة
            </h2>
          </div>
          <div className="divide-y divide-purple-50/70">
            {STEPS.map((s, i) => (
              <div key={i} className="flex gap-4 px-5 py-4 hover:bg-purple-50/30 transition-colors">
                <div className="w-10 h-10 rounded-2xl bg-gradient-to-br from-purple-100 to-violet-100 flex items-center justify-center text-xl flex-shrink-0">
                  {s.icon}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-bold text-sm text-gray-800 mb-0.5">{s.title}</div>
                  <div className="text-xs text-gray-500 leading-relaxed">{s.desc}</div>
                </div>
                <div className="w-7 h-7 rounded-full bg-purple-50 border border-purple-100 flex items-center justify-center text-xs font-black text-purple-400 flex-shrink-0 self-center">
                  {i + 1}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* ── Reminder ── */}
        <div className="bg-gradient-to-l from-[#3A0078] to-[#7209B7] rounded-2xl p-5 text-white">
          <p className="text-sm leading-relaxed text-purple-100 text-center">
            تذكّر — طلب المساعدة هو أشجع شيء يمكنك فعله.
            المتخصصون هنا لأجلك، ولا حكم على ما تمر به.
          </p>
        </div>

      </div>
    </div>
  )
}
