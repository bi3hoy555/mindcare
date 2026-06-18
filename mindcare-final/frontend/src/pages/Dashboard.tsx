// src/pages/Dashboard.tsx
import { useEffect, useState } from 'react'
import { dashboardApi, moodApi } from '../services/api'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { useAuth } from '../context/AuthContext'
import { useAsync, useAsyncMap } from '../hooks/useAsync'
import type { DashboardData } from '@/types'

const MOOD_EMOJI: Record<string, string> = {
  happy: '😊', sad: '😔', anxious: '😰', stressed: '😩', neutral: '😐',
}

// ── اقتباسات يومية ────────────────────────────────────────────────────
const QUOTES = [
  { text: 'الاعتناء بنفسك ليس رفاهية — هو ضرورة.',                    author: 'Audre Lorde' },
  { text: 'لا تقاوم ما تشعر به، اعترف به وستجد السلام.',              author: 'Thich Nhat Hanh' },
  { text: 'كل يوم هو فرصة جديدة لتكون نسخة أفضل من نفسك.',           author: '' },
  { text: 'الصحة النفسية ليست وجهة، هي رحلة يومية.',                  author: '' },
  { text: 'قوتك لا تُقاس بعدم الشعور بالألم، بل بالقدرة على المضي.', author: '' },
  { text: 'احتاج للراحة لا يعني الاستسلام — يعني الاستمرار بذكاء.',   author: '' },
  { text: 'أنت لست أفكارك السلبية، أنت الشخص الذي يلاحظها.',          author: 'Eckhart Tolle' },
]

// ── نصائح اليوم ───────────────────────────────────────────────────────
const TIPS = [
  { icon: '🧘', text: 'خذ ٣ أنفاس عميقة الآن — شهيق ٤ ثواني، زفير ٦ ثواني.' },
  { icon: '💧', text: 'اشرب كوب ماء الآن. الجفاف بيأثر على مزاجك بشكل مباشر.' },
  { icon: '🚶', text: 'قم وامشِ ٥ دقائق بعيداً عن الشاشة — جسمك وعقلك هيشكراك.' },
  { icon: '📝', text: 'اكتب ٣ حاجات إيجابية حصلت معاك النهارده، مهما كانت صغيرة.' },
  { icon: '🌿', text: 'اتواصل مع حد قريب منك النهارده — العلاقات الاجتماعية دواء.' },
  { icon: '😴', text: 'حاول تنام قبل ١١ الليل — النوم الكافي يحسّن المزاج ٤٠٪.' },
  { icon: '🎵', text: 'استمع لأغنية بتحبها دلوقتي — الموسيقى بترفع مستوى الدوبامين.' },
]

// ── إنجازات ───────────────────────────────────────────────────────────
function getAchievements(data: DashboardData | null) {
  const logs   = data?.moodInsight?.totalLogs    ?? 0
  const avg    = data?.moodInsight?.averageScore ?? 0
  const recLen = data?.recommendations?.length   ?? 0
  return [
    { icon: '🌱', label: 'أول خطوة',      desc: 'سجّلت أول مزاج',     done: logs >= 1   },
    { icon: '🔥', label: '٧ أيام',         desc: '٧ تسجيلات',          done: logs >= 7   },
    { icon: '💎', label: 'منتظم',          desc: '٣٠ تسجيل',           done: logs >= 30  },
    { icon: '😊', label: 'متفائل',         desc: 'متوسط مزاج ٧+',      done: avg >= 7    },
    { icon: '💡', label: 'مستفيد',         desc: 'حصلت على توصيات',    done: recLen > 0  },
    { icon: '🏆', label: 'بطل',            desc: '١٠٠ تسجيل',          done: logs >= 100 },
  ]
}

// ── مقارنة المزاج ─────────────────────────────────────────────────────
function getMoodComparison(recent: any[]) {
  if (recent.length < 2) return null
  const today     = recent[recent.length - 1]?.moodScore ?? 0
  const yesterday = recent[recent.length - 2]?.moodScore ?? 0
  return { today, yesterday, diff: today - yesterday }
}

export default function Dashboard() {
  const { user } = useAuth()
  const [data, setData] = useState<DashboardData | null>(null)
  const [mood, setMood] = useState({ type: 'happy', score: 7, notes: '' })

  const loader  = useAsync()
  const actions = useAsyncMap()

  const dayOfYear  = Math.floor((Date.now() - new Date(new Date().getFullYear(), 0, 0).getTime()) / 86400000)
  const todayQuote = QUOTES[dayOfYear % QUOTES.length]
  const todayTip   = TIPS[dayOfYear % TIPS.length]

  useEffect(() => {
    loader.run(
      () => dashboardApi.get().then(r => r.data),
      { errorMsg: 'تعذّر تحميل لوحة التحكم', onSuccess: (d) => setData(d) }
    )
  }, [loader.run])

  const logMood = async () => {
    await actions.run(
      'saveMood',
      () => moodApi.log({ moodType: mood.type, moodScore: mood.score, notes: mood.notes }),
      {
        success: 'تم تسجيل مزاجك ✅',
        errorMsg: 'فشل حفظ المزاج',
        onSuccess: async () => {
          const r = await dashboardApi.get()
          setData(r.data)
        },
      }
    )
  }

  if (loader.loading)
    return <div className="flex-1 flex items-center justify-center text-purple-400">⏳ جارٍ التحميل...</div>

  if (loader.error && !data)
    return (
      <div className="flex-1 flex flex-col items-center justify-center gap-4 text-center p-8">
        <span className="text-5xl">⚠️</span>
        <p className="text-gray-600 font-bold">{loader.error}</p>
        <button
          onClick={() => loader.run(() => dashboardApi.get().then(r => r.data), { onSuccess: setData })}
          className="px-5 py-2 rounded-xl bg-purple-600 text-white font-bold text-sm"
        >
          إعادة المحاولة
        </button>
      </div>
    )

  const recent       = data?.moodInsight?.recentLogs ?? []
  const chartData    = recent.map((l: any, i: number) => ({ day: `يوم ${i + 1}`, score: l.moodScore }))
  const achievements = getAchievements(data)
  const comparison   = getMoodComparison(recent)

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-6">

      {/* ── Header ── */}
      <div className="bg-gradient-to-r from-[#3A0078] to-[#7209B7] rounded-3xl p-6 text-white shadow-xl shadow-purple-900/30">
        <h1 className="text-2xl font-black">مرحباً {user?.fullName?.split(' ')[0]} 👋</h1>
        <p className="text-purple-200 text-sm mt-1">كيف حالك اليوم؟</p>
        <div className="grid grid-cols-3 gap-4 mt-5">
          {[
            { label: 'متوسط المزاج',    val: data?.moodInsight?.averageScore || 0 },
            { label: 'إجمالي السجلات', val: data?.moodInsight?.totalLogs || 0 },
            { label: 'التوصيات',        val: data?.recommendations?.length || 0 },
          ].map(s => (
            <div key={s.label} className="bg-white/15 rounded-2xl p-4 text-center backdrop-blur-sm">
              <div className="text-2xl font-black">{s.val}</div>
              <div className="text-xs text-purple-200 mt-1">{s.label}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ══ ① اقتباس اليوم ══════════════════════════════════════ */}
      <div className="bg-gradient-to-l from-purple-50 to-white rounded-2xl p-5 border border-purple-100 flex gap-4 items-start">
        <span className="text-3xl mt-0.5">✨</span>
        <div>
          <div className="text-xs font-bold text-purple-500 mb-1 uppercase tracking-wide">اقتباس اليوم</div>
          <p className="text-gray-700 font-bold text-sm leading-relaxed">"{todayQuote.text}"</p>
          {todayQuote.author && <p className="text-xs text-gray-400 mt-1">— {todayQuote.author}</p>}
        </div>
      </div>

      {/* ── Log Mood + Chart ── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">📔 سجّل مزاجك الآن</h3>
          <div className="flex gap-2 mb-4 flex-wrap">
            {Object.entries(MOOD_EMOJI).map(([type, emoji]) => (
              <button key={type} onClick={() => setMood(p => ({ ...p, type }))}
                className={`px-4 py-2 rounded-xl text-sm font-bold transition-all ${
                  mood.type === type
                    ? 'bg-purple-600 text-white shadow-md'
                    : 'bg-purple-50 text-purple-600 hover:bg-purple-100'
                }`}>
                {emoji} {type}
              </button>
            ))}
          </div>
          <input type="range" min={1} max={10} value={mood.score}
            onChange={e => setMood(p => ({ ...p, score: +e.target.value }))}
            className="w-full accent-purple-600 mb-2" />
          <div className="text-center text-sm text-purple-600 font-bold mb-3">الدرجة: {mood.score}/10</div>
          <textarea value={mood.notes} onChange={e => setMood(p => ({ ...p, notes: e.target.value }))}
            placeholder="ملاحظات اختيارية..." rows={2}
            className="w-full border border-purple-100 rounded-xl p-3 text-sm resize-none focus:outline-none focus:border-purple-400 mb-3" />
          <button onClick={logMood} disabled={actions.loading('saveMood')}
            className="w-full py-3 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold disabled:opacity-50">
            {actions.loading('saveMood') ? '⏳ جارٍ الحفظ...' : '💾 تسجيل المزاج'}
          </button>
        </div>

        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">📊 مزاجك الأسبوع الماضي</h3>
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={chartData}>
                <XAxis dataKey="day" tick={{ fontSize: 10 }} />
                <YAxis domain={[1, 10]} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" stroke="#7209B7" strokeWidth={2.5}
                  dot={{ r: 4, fill: '#F72585' }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-purple-300 text-sm">
              لا توجد بيانات بعد — سجّل مزاجك للبدء
            </div>
          )}
        </div>
      </div>

      {/* ══ ④ مقارنة المزاج  +  ⑤ نصيحة اليوم ════════════════ */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

        {/* مقارنة المزاج */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">📈 مزاج اليوم مقارنةً بالأمس</h3>
          {comparison ? (
            <div className="space-y-4">
              <div className="flex gap-3 items-stretch">
                <div className="flex-1 bg-purple-50 rounded-xl p-3 text-center">
                  <div className="text-xs text-purple-400 mb-1">الأمس</div>
                  <div className="text-2xl font-black text-purple-600">{comparison.yesterday}</div>
                  <div className="text-xs text-gray-400">/ 10</div>
                </div>
                <div className="flex items-center justify-center text-xl text-gray-300 font-bold">→</div>
                <div className="flex-1 bg-gradient-to-br from-purple-600 to-pink-500 rounded-xl p-3 text-center text-white">
                  <div className="text-xs text-purple-200 mb-1">اليوم</div>
                  <div className="text-2xl font-black">{comparison.today}</div>
                  <div className="text-xs text-purple-200">/ 10</div>
                </div>
              </div>
              <div className={`rounded-xl p-3 text-center text-sm font-bold ${
                comparison.diff > 0 ? 'bg-green-50 text-green-700'
                : comparison.diff < 0 ? 'bg-red-50 text-red-600'
                : 'bg-gray-50 text-gray-500'
              }`}>
                {comparison.diff > 0
                  ? `📈 مزاجك أحسن بـ ${comparison.diff} درجة عن امبارح 🎉`
                  : comparison.diff < 0
                  ? `📉 مزاجك أقل بـ ${Math.abs(comparison.diff)} درجة — كلنا معاك 💜`
                  : '😐 مزاجك زي امبارح بالظبط'}
              </div>
            </div>
          ) : (
            <div className="h-28 flex flex-col items-center justify-center text-purple-200 gap-2">
              <span className="text-3xl">📊</span>
              <span className="text-sm">سجّل مزاجك يومين على الأقل للمقارنة</span>
            </div>
          )}
        </div>

        {/* نصيحة اليوم */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">💚 نصيحة اليوم</h3>
          <div className="bg-gradient-to-br from-[#10002B] to-[#3A0078] rounded-xl p-5 text-white">
            <div className="text-4xl mb-3">{todayTip.icon}</div>
            <p className="text-sm leading-relaxed font-medium">{todayTip.text}</p>
          </div>
          <div className="mt-3 flex gap-1 justify-center">
            {TIPS.map((_, i) => (
              <div key={i} className={`h-1.5 rounded-full transition-all ${
                i === dayOfYear % TIPS.length ? 'w-5 bg-purple-600' : 'w-1.5 bg-purple-100'
              }`} />
            ))}
          </div>
        </div>
      </div>

      {/* ── Recommendations ── */}
      {(data?.recommendations?.length ?? 0) > 0 && (
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">💡 توصيات لك</h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {data!.recommendations.slice(0, 4).map((r: any) => (
              <div key={r.id} className="flex gap-3 p-3 rounded-xl bg-purple-50/50 border border-purple-100">
                <span className="text-xl">
                  {r.category === 'exercise' ? '🧘' : r.category === 'book' ? '📚'
                    : r.category === 'movie' ? '🎬' : r.category === 'activity' ? '🎯' : '💡'}
                </span>
                <div>
                  <div className="text-sm font-bold text-gray-700">{r.title}</div>
                  <div className="text-xs text-gray-500 mt-0.5 line-clamp-2">{r.description}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ══ ③ إنجازات ══════════════════════════════════════════ */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold text-gray-800 mb-1">🏆 إنجازاتك</h3>
        <p className="text-xs text-gray-400 mb-4">
          {achievements.filter(a => a.done).length} / {achievements.length} إنجاز مكتمل
        </p>
        <div className="grid grid-cols-3 sm:grid-cols-6 gap-3">
          {achievements.map((a) => (
            <div key={a.label} className={`flex flex-col items-center text-center p-3 rounded-xl border transition-all ${
              a.done ? 'bg-purple-50 border-purple-200' : 'bg-gray-50 border-gray-100 opacity-40 grayscale'
            }`}>
              <span className="text-2xl mb-1">{a.icon}</span>
              <span className={`text-xs font-bold ${a.done ? 'text-purple-700' : 'text-gray-400'}`}>{a.label}</span>
              <span className="text-xs text-gray-400 mt-0.5 leading-tight">{a.desc}</span>
              {a.done && <span className="text-xs text-green-500 font-bold mt-1">✓ مكتمل</span>}
            </div>
          ))}
        </div>
      </div>

    </div>
  )
}
