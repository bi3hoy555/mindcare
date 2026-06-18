// src/pages/Detox.tsx
import { useEffect, useState } from 'react'
import { detoxApi, addictionApi } from '@/services/api'
import type { AddictionInput } from '@/services/api'
import { useAsyncMap } from '@/hooks/useAsync'
import toast from 'react-hot-toast'

// ── Detox levels presets ───────────────────────────────────────────────
const DETOX_LEVELS = [
  { label: 'مبتدئ',  duration: '٧ أيام',  goal: 'تقليل وقت الشاشة ٣٠٪',           screenGoal: 180, breakInterval: 60,  color: '#dcfce7', text: '#166534' },
  { label: 'متوسط', duration: '١٤ يوم',  goal: 'إيقاف السوشيال ميديا بعد ١٠م',  screenGoal: 120, breakInterval: 45,  color: '#fef9c3', text: '#854d0e' },
  { label: 'متقدم',  duration: '٣٠ يوم',  goal: 'يوم كامل بدون شاشة أسبوعياً',  screenGoal: 60,  breakInterval: 30,  color: '#fce7f3', text: '#9d174d' },
]

// ── Daily challenges (rotate by day of week) ──────────────────────────
const ALL_CHALLENGES = [
  { text: 'ساعة كاملة بدون موبايل',         icon: '📵' },
  { text: 'لا سوشيال ميديا قبل الفطار',     icon: '🌅' },
  { text: 'أغلق الإشعارات من ٩م لـ ٦ص',    icon: '🔕' },
  { text: 'قرّاء كتاب بدل التمرير',          icon: '📚' },
  { text: 'العشا بدون شاشة خالص',           icon: '🍽️' },
  { text: 'نزهة ٣٠ دقيقة بدون موبايل',      icon: '🚶' },
  { text: 'اتكلم مع صاحبك بدل ما تبعتله',   icon: '🤝' },
]

// ── Alternative activities ────────────────────────────────────────────
const ALTERNATIVES = [
  { icon: '📚', text: 'قراءة' },
  { icon: '🏃', text: 'رياضة' },
  { icon: '🧘', text: 'تأمل' },
  { icon: '🎨', text: 'رسم' },
  { icon: '🚶', text: 'نزهة' },
  { icon: '🍵', text: 'استرخاء' },
  { icon: '✍️', text: 'كتابة' },
  { icon: '🎵', text: 'موسيقى' },
]

export default function Detox() {
  const [summary, setSummary]         = useState<any>(null)
  const [plan, setPlan]               = useState({ dailyScreenGoal: 120, breakInterval: 60, startDate: new Date().toISOString().split('T')[0] })
  const [log, setLog]                 = useState({ logDate: new Date().toISOString().split('T')[0], screenMinutes: 0, breaksTaken: 0, offlineActivity: '' })
  const [activeLevel, setActiveLevel] = useState<number | null>(null)
  const [streakDays]                  = useState(7)

  // ── Addiction Analyzer state ──────────────────────────────────────
  const [addictInputs, setAddictInputs] = useState<AddictionInput>({
    daily_screen_time:  6,
    social_media_usage: 2,
    total_app_usage:    4,
    number_of_apps:     10,
    productivity_usage: 1,
    gaming_usage:       1,
    age:                22,
  })
  const [addictResult, setAddictResult] = useState<any>(null)
  const [addictLoading, setAddictLoading] = useState(false)

  const analyzeAddiction = async () => {
    setAddictLoading(true)
    try {
      const { data } = await addictionApi.analyze(addictInputs)
      setAddictResult(data)
    } catch {
      toast.error('تعذّر تحليل البيانات — تأكد من تشغيل الـ AI Service')
    } finally {
      setAddictLoading(false)
    }
  }

  const actions = useAsyncMap()

  // تحديد تحدي اليوم بناءً على اليوم في الأسبوع
  const todayChallenge = ALL_CHALLENGES[new Date().getDay()]

  // أيام الأسبوع للـ streak
  const weekDays = ['ح', 'ن', 'ث', 'ر', 'خ', 'ج', 'س']

  useEffect(() => {
    detoxApi.summary()
      .then(r => setSummary(r.data))
      .catch(() => {})
  }, [])

  const applyLevel = (i: number) => {
    setActiveLevel(i)
    const level = DETOX_LEVELS[i]
    setPlan(p => ({ ...p, dailyScreenGoal: level.screenGoal, breakInterval: level.breakInterval }))
  }

  const createPlan = async () => {
    await actions.run(
      'plan',
      async () => {
        await detoxApi.createPlan(plan)
        const r = await detoxApi.summary()
        setSummary(r.data)
      },
      { success: 'تم إنشاء خطة Detox ✅', errorMsg: 'فشل إنشاء الخطة' }
    )
  }

  const logDay = async () => {
    await actions.run(
      'log',
      async () => {
        await detoxApi.logDay(log)
        const r = await detoxApi.summary()
        setSummary(r.data)
      },
      { success: 'تم تسجيل اليوم ✅', errorMsg: 'فشل تسجيل اليوم' }
    )
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-5">

      {/* ── Header ── */}
      <h1 className="text-2xl font-black text-gray-800">📵 Digital Detox</h1>

      {/* ══════════════════════════════════════════════════════════
          ① تحليل الإدمان الرقمي بالذكاء الاصطناعي (Task 3)
      ══════════════════════════════════════════════════════════ */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold text-gray-800 mb-1">🤖 تحليل الإدمان الرقمي بالـ AI</h3>
        <p className="text-xs text-gray-400 mb-4">أدخل بياناتك الفعلية وهيحسبلك درجة الإدمان + نصايح مخصصة</p>

        {/* Inputs Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
          {[
            { key: 'daily_screen_time',  label: '📱 شاشة يومية',    unit: 'ساعة', min: 0, max: 24, step: 0.5 },
            { key: 'social_media_usage', label: '📲 سوشيال ميديا',  unit: 'ساعة', min: 0, max: 12, step: 0.5 },
            { key: 'total_app_usage',    label: '📊 إجمالي التطبيقات', unit: 'ساعة', min: 0, max: 20, step: 0.5 },
            { key: 'number_of_apps',     label: '🔢 عدد التطبيقات',  unit: 'تطبيق', min: 0, max: 50, step: 1 },
            { key: 'productivity_usage', label: '💼 إنتاجية',        unit: 'ساعة', min: 0, max: 10, step: 0.5 },
            { key: 'gaming_usage',       label: '🎮 ألعاب',          unit: 'ساعة', min: 0, max: 10, step: 0.5 },
            { key: 'age',                label: '🎂 العمر',           unit: 'سنة',  min: 10, max: 80, step: 1  },
          ].map(field => (
            <div key={field.key} className="space-y-1">
              <label className="text-xs text-gray-600 font-medium">{field.label}</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  value={(addictInputs as any)[field.key]}
                  min={field.min} max={field.max} step={field.step}
                  onChange={e => setAddictInputs(p => ({ ...p, [field.key]: +e.target.value }))}
                  className="flex-1 border border-purple-100 rounded-xl p-2 text-sm text-center focus:outline-none focus:border-purple-400"
                />
                <span className="text-xs text-gray-400 w-8 text-center">{field.unit}</span>
              </div>
            </div>
          ))}
        </div>

        <button
          onClick={analyzeAddiction}
          disabled={addictLoading}
          className="w-full py-3 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold text-sm disabled:opacity-50 transition-opacity"
        >
          {addictLoading ? '⏳ جارٍ التحليل...' : '🔍 حلّل مستوى الإدمان'}
        </button>

        {/* Results */}
        {addictResult && (
          <div className="mt-4 space-y-3 animate-fade-in">
            {/* Score bar */}
            <div className="bg-gray-50 rounded-2xl p-4 border border-gray-100">
              <div className="flex items-center justify-between mb-2">
                <span className="font-bold text-gray-800 text-sm">
                  {addictResult.emoji} مستوى الإدمان: {addictResult.level_ar}
                </span>
                <span className="text-xl font-black" style={{ color: addictResult.color }}>
                  {Math.round(addictResult.score * 100)}٪
                </span>
              </div>
              <div className="h-3 bg-gray-200 rounded-full overflow-hidden mb-3">
                <div
                  className="h-full rounded-full transition-all duration-1000"
                  style={{
                    width: `${addictResult.score * 100}%`,
                    background: addictResult.color,
                  }}
                />
              </div>
              <p className="text-sm text-gray-600 leading-relaxed">{addictResult.summary_ar}</p>
            </div>

            {/* Tips */}
            <div className="space-y-2">
              {addictResult.tips.map((tip: string, i: number) => (
                <div key={i} className="flex gap-2 items-start bg-purple-50 rounded-xl p-3 border border-purple-100">
                  <span className="text-purple-500 mt-0.5 flex-shrink-0">💡</span>
                  <p className="text-sm text-gray-700 leading-relaxed">{tip}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* ══════════════════════════════════════════════════════════
          ① مستويات الـ Detox
      ══════════════════════════════════════════════════════════ */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold text-gray-800 mb-1">🎯 اختار مستواك</h3>
        <p className="text-xs text-gray-400 mb-4">كل مستوى بيضبط الخطة تلقائياً</p>

        <div className="grid grid-cols-3 gap-3">
          {DETOX_LEVELS.map((l, i) => (
            <button
              key={l.label}
              onClick={() => applyLevel(i)}
              className={`rounded-xl p-3 text-right border-2 transition-all ${
                activeLevel === i
                  ? 'border-purple-500 bg-purple-50'
                  : 'border-transparent bg-gray-50 hover:border-purple-200'
              }`}
            >
              <div className="text-sm font-black text-gray-800 mb-1">{l.label}</div>
              <div className="text-xs text-gray-400 mb-2">{l.duration}</div>
              <div
                className="text-xs font-bold rounded-lg px-2 py-1"
                style={{ background: l.color, color: l.text }}
              >
                {l.goal}
              </div>
            </button>
          ))}
        </div>

        {activeLevel !== null && (
          <div className="mt-3 p-3 bg-purple-50 rounded-xl flex items-center gap-2">
            <span className="text-purple-500 text-sm">✓</span>
            <span className="text-xs text-purple-700 font-medium">
              تم ضبط الخطة: شاشة {DETOX_LEVELS[activeLevel].screenGoal} دقيقة · استراحة كل {DETOX_LEVELS[activeLevel].breakInterval} دقيقة
            </span>
          </div>
        )}
      </div>

      {/* ══════════════════════════════════════════════════════════
          Forms (إنشاء خطة + تسجيل يوم) — الكود الأصلي
      ══════════════════════════════════════════════════════════ */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">

        {/* إنشاء خطة */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold mb-4">إنشاء خطة جديدة</h3>
          <div className="space-y-4">
            <div>
              <label className="text-sm text-gray-600 mb-1 block">الهدف اليومي (دقيقة)</label>
              <input
                type="number" value={plan.dailyScreenGoal} min={30} max={600}
                onChange={e => setPlan(p => ({ ...p, dailyScreenGoal: +e.target.value }))}
                className="w-full border border-purple-100 rounded-xl p-3 text-sm focus:outline-none focus:border-purple-400"
              />
            </div>
            <div>
              <label className="text-sm text-gray-600 mb-1 block">الاستراحة كل (دقيقة)</label>
              <input
                type="number" value={plan.breakInterval} min={20} max={120}
                onChange={e => setPlan(p => ({ ...p, breakInterval: +e.target.value }))}
                className="w-full border border-purple-100 rounded-xl p-3 text-sm focus:outline-none focus:border-purple-400"
              />
            </div>
            <button
              onClick={createPlan} disabled={actions.loading('plan')}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold disabled:opacity-50"
            >
              {actions.loading('plan') ? '⏳ جارٍ الإنشاء...' : '🎯 إنشاء الخطة'}
            </button>
          </div>
        </div>

        {/* تسجيل يوم */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold mb-4">تسجيل يوم</h3>
          <div className="space-y-3">
            <div>
              <label className="text-sm text-gray-600 mb-1 block">وقت الشاشة (دقيقة)</label>
              <input
                type="number" value={log.screenMinutes} min={0}
                onChange={e => setLog(p => ({ ...p, screenMinutes: +e.target.value }))}
                className="w-full border border-purple-100 rounded-xl p-3 text-sm focus:outline-none focus:border-purple-400"
              />
            </div>
            <div>
              <label className="text-sm text-gray-600 mb-1 block">عدد الاستراحات</label>
              <input
                type="number" value={log.breaksTaken} min={0}
                onChange={e => setLog(p => ({ ...p, breaksTaken: +e.target.value }))}
                className="w-full border border-purple-100 rounded-xl p-3 text-sm focus:outline-none focus:border-purple-400"
              />
            </div>
            <div>
              <label className="text-sm text-gray-600 mb-1 block">نشاط بدون شاشة</label>
              <input
                value={log.offlineActivity} placeholder="مثلاً: قراءة، مشي..."
                onChange={e => setLog(p => ({ ...p, offlineActivity: e.target.value }))}
                className="w-full border border-purple-100 rounded-xl p-3 text-sm focus:outline-none focus:border-purple-400"
              />
            </div>
            <button
              onClick={logDay} disabled={actions.loading('log')}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold disabled:opacity-50"
            >
              {actions.loading('log') ? '⏳ جارٍ التسجيل...' : '📝 تسجيل اليوم'}
            </button>
          </div>
        </div>
      </div>

      {/* Summary stats — الكود الأصلي */}
      {summary && summary.dailyGoal > 0 && (
        <div className="grid grid-cols-3 gap-4">
          {[
            { label: 'الهدف اليومي',     val: `${summary.dailyGoal} دق` },
            { label: 'متوسط الاستخدام', val: `${summary.averageScreenTime} دق` },
            { label: 'أيام حقق الهدف',  val: summary.goalAchievedDays },
          ].map(s => (
            <div key={s.label} className="bg-white rounded-2xl p-4 text-center shadow-sm border border-purple-50">
              <div className="text-2xl font-black text-purple-700">{s.val}</div>
              <div className="text-xs text-gray-500 mt-1">{s.label}</div>
            </div>
          ))}
        </div>
      )}

      {/* ══════════════════════════════════════════════════════════
          ② تحدي اليوم + ③ Streak Counter
      ══════════════════════════════════════════════════════════ */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">

        {/* تحدي اليوم */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-1">⚡ تحدي اليوم</h3>
          <p className="text-xs text-gray-400 mb-4">تحدي جديد كل يوم — حاول تكمّله!</p>

          {/* Today's challenge */}
          <div className="bg-gradient-to-r from-[#3A0078] to-[#7209B7] rounded-xl p-4 mb-4 flex items-center gap-3">
            <span className="text-3xl">{todayChallenge.icon}</span>
            <div>
              <div className="text-xs text-purple-300 mb-0.5">تحدي اليوم</div>
              <div className="text-white font-bold text-sm">{todayChallenge.text}</div>
            </div>
          </div>

          {/* All challenges list */}
          <div className="space-y-2">
            {ALL_CHALLENGES.map((c, i) => (
              <div
                key={i}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-colors ${
                  i === new Date().getDay()
                    ? 'bg-purple-50 border border-purple-200'
                    : 'bg-gray-50'
                }`}
              >
                <span className="text-base">{c.icon}</span>
                <span className={i === new Date().getDay() ? 'text-purple-700 font-bold' : 'text-gray-600'}>
                  {c.text}
                </span>
                {i === new Date().getDay() && (
                  <span className="mr-auto text-xs bg-purple-600 text-white px-2 py-0.5 rounded-full">اليوم</span>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Streak Counter */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-1">🔥 Streak</h3>
          <p className="text-xs text-gray-400 mb-4">أيامك المتتالية في تحقيق الهدف</p>

          {/* Streak number */}
          <div className="text-center py-4">
            <div
              className="text-6xl mb-2 inline-block"
              style={{ animation: 'streakPulse 2s ease-in-out infinite' }}
            >
              🔥
            </div>
            <div className="text-5xl font-black text-gray-800 leading-none">
              {summary?.goalAchievedDays ?? streakDays}
            </div>
            <div className="text-purple-600 font-bold text-sm mt-1">يوم متتالي</div>
          </div>

          {/* Week dots */}
          <div className="flex justify-center gap-2 mt-2">
            {weekDays.map((d, i) => {
              const achieved = i < (summary?.goalAchievedDays ?? streakDays) % 7
              return (
                <div key={i} className="text-center">
                  <div className={`w-9 h-9 rounded-full flex items-center justify-center text-xs font-bold mb-1 ${
                    achieved ? 'bg-purple-600 text-white' : 'bg-gray-100 text-gray-400'
                  }`}>
                    {achieved ? '✓' : d}
                  </div>
                  <span className="text-xs text-gray-400">{d}</span>
                </div>
              )
            })}
          </div>

          {/* Motivation message */}
          <div className="mt-4 p-3 bg-purple-50 rounded-xl text-center">
            <p className="text-xs text-purple-700 font-medium">
              {(summary?.goalAchievedDays ?? streakDays) >= 7
                ? '🏆 أسبوع كامل! أنت رائع!'
                : `استمر! باقي ${7 - ((summary?.goalAchievedDays ?? streakDays) % 7)} أيام على أسبوع كامل`
              }
            </p>
          </div>
        </div>
      </div>

      {/* ══════════════════════════════════════════════════════════
          ④ بدائل مقترحة
      ══════════════════════════════════════════════════════════ */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold text-gray-800 mb-1">✨ بدائل مقترحة</h3>
        <p className="text-xs text-gray-400 mb-4">بدل وقت الشاشة، جرب حاجة تنفعك أكتر</p>
        <div className="flex flex-wrap gap-2">
          {ALTERNATIVES.map((a) => (
            <div
              key={a.text}
              className="flex items-center gap-2 bg-purple-50 hover:bg-purple-100 border border-purple-100 rounded-full px-4 py-2 cursor-default transition-colors"
            >
              <span className="text-lg">{a.icon}</span>
              <span className="text-sm font-bold text-purple-700">{a.text}</span>
            </div>
          ))}
        </div>
      </div>

      <style>{`
        @keyframes streakPulse {
          0%, 100% { transform: scale(1); }
          50%       { transform: scale(1.1); }
        }
      `}</style>

    </div>
  )
}
