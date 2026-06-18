// src/pages/MoodJournal.tsx
import { useEffect, useState } from 'react'
import { moodApi } from '@/services/api'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { useAsync, useAsyncMap } from '@/hooks/useAsync'
import type { MoodLog, MoodInsight } from '@/types'

const MOODS = [
  { key:'happy',   emoji:'😊', label:'سعيد',   color:'#FFBE0B' },
  { key:'neutral', emoji:'😐', label:'عادي',   color:'#9B8ED4' },
  { key:'sad',     emoji:'😔', label:'حزين',   color:'#7B5BC8' },
  { key:'anxious', emoji:'😰', label:'قلقان',  color:'#F72585' },
  { key:'stressed',emoji:'😩', label:'متوتر',  color:'#FF9500' },
]

export default function MoodJournal() {
  const [logs,    setLogs]    = useState<MoodLog[]>([])
  const [insight, setInsight] = useState<MoodInsight | null>(null)
  const [form,    setForm]    = useState({ moodType:'happy', moodScore:7, notes:'' })

  const loader  = useAsync()
  const actions = useAsyncMap()

  useEffect(() => {
    moodApi.insights(30)
      .then(r => setInsight(r.data))
      .catch(() => {})

    loader.run(
      () => moodApi.history(1).then(r => r.data),
      { errorMsg: 'تعذّر تحميل السجلات', onSuccess: setLogs }
    )
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const save = async () => {
    await actions.run(
      'save',
      async () => {
        await moodApi.log(form)
        const [ins, his] = await Promise.all([moodApi.insights(30), moodApi.history(1)])
        setInsight(ins.data)
        setLogs(his.data)
      },
      { success: 'تم تسجيل مزاجك ✅', errorMsg: 'فشل حفظ المزاج' }
    )
  }

  const chartData = (logs || []).slice(0, 14).reverse().map((l: any, i: number) => ({
    day: `${i+1}`, score: l.moodScore, mood: l.moodType
  }))

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-5">
      <h1 className="text-2xl font-black text-gray-800">📔 يوميات المشاعر</h1>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Log form */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">سجّل مزاجك الآن</h3>
          <div className="flex gap-2 flex-wrap mb-4">
            {MOODS.map(m => (
              <button key={m.key} onClick={() => setForm(p => ({ ...p, moodType: m.key }))}
                className={`flex items-center gap-1.5 px-3 py-2 rounded-xl text-sm font-bold transition-all ${
                  form.moodType === m.key ? 'text-white shadow-md scale-105' : 'bg-purple-50 text-gray-600'
                }`}
                style={form.moodType === m.key ? { background:`linear-gradient(135deg,${m.color},${m.color}aa)` } : {}}>
                {m.emoji} {m.label}
              </button>
            ))}
          </div>
          <div className="mb-3">
            <div className="flex justify-between text-sm mb-1">
              <span className="text-gray-500">شدة المشاعر</span>
              <span className="font-bold text-purple-700">{form.moodScore}/10</span>
            </div>
            <input type="range" min={1} max={10} value={form.moodScore}
              onChange={e => setForm(p => ({ ...p, moodScore: +e.target.value }))}
              className="w-full accent-purple-600" />
          </div>
          <textarea value={form.notes} onChange={e => setForm(p => ({ ...p, notes: e.target.value }))}
            placeholder="ملاحظات اختيارية..." rows={3}
            className="w-full border border-purple-100 rounded-xl p-3 text-sm resize-none focus:outline-none focus:border-purple-400 mb-3" />
          <button onClick={save} disabled={actions.loading('save')}
            className="w-full py-3 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold disabled:opacity-50">
            {actions.loading('save') ? '⏳ جارٍ الحفظ...' : '💾 حفظ'}
          </button>
        </div>

        {/* Chart */}
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold text-gray-800 mb-4">مزاجك خلال 14 يوم</h3>
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={180}>
              <LineChart data={chartData}>
                <XAxis dataKey="day" tick={{ fontSize: 10 }} />
                <YAxis domain={[1,10]} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" stroke="#7209B7" strokeWidth={2.5} dot={{ r:4, fill:'#F72585' }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-purple-300 text-sm">
              {loader.loading ? '⏳ جارٍ التحميل...' : 'لا توجد بيانات بعد'}
            </div>
          )}
        </div>
      </div>

      {/* Stats row */}
      {insight && (
        <div className="grid grid-cols-3 gap-4">
          {[
            { label:'متوسط المزاج',      val: insight.averageScore?.toFixed(1) || '—' },
            { label:'إجمالي التسجيلات', val: insight.totalLogs || 0 },
            { label:'المزاج السائد',     val: MOODS.find(m => m.key === insight.dominantMood)?.emoji || '—' },
          ].map(s => (
            <div key={s.label} className="bg-white rounded-2xl p-4 text-center shadow-sm border border-purple-50">
              <div className="text-3xl font-black text-purple-700">{s.val}</div>
              <div className="text-xs text-gray-500 mt-1">{s.label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Recent logs */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold text-gray-800 mb-4">آخر التسجيلات</h3>
        {loader.error && !logs.length ? (
          <div className="text-center py-6">
            <p className="text-red-500 text-sm mb-3">{loader.error}</p>
            <button
              onClick={() => loader.run(() => moodApi.history(1).then(r => r.data), { onSuccess: setLogs })}
              className="text-purple-600 text-sm font-bold underline">
              إعادة المحاولة
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            {(logs || []).slice(0,8).map((l: any) => {
              const m = MOODS.find(x => x.key === l.moodType) || MOODS[0]
              return (
                <div key={l.id} className="flex items-center gap-3 p-3 rounded-xl bg-purple-50/50">
                  <span className="text-xl">{m.emoji}</span>
                  <div className="flex-1">
                    <div className="text-sm font-bold text-gray-700">{m.label} · {l.moodScore}/10</div>
                    {l.notes && <div className="text-xs text-gray-500 mt-0.5">{l.notes}</div>}
                  </div>
                  <div className="text-xs text-gray-400">{new Date(l.loggedAt).toLocaleDateString('ar')}</div>
                </div>
              )
            })}
            {(!logs || logs.length === 0) && !loader.loading && (
              <p className="text-gray-400 text-sm text-center py-4">لا توجد تسجيلات بعد</p>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
