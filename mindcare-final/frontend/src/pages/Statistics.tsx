// src/pages/Statistics.tsx
import { useEffect, useState } from 'react'
import { moodApi, assessApi } from '@/services/api'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts'

export default function Statistics() {
  const [insight,     setInsight]     = useState<any>(null)
  const [assessments, setAssessments] = useState<any[]>([])

  useEffect(() => {
    moodApi.insights(30)
      .then(r => setInsight(r.data))
      .catch(() => {})

    assessApi.history()
      .then(r => setAssessments(r.data || []))
      .catch(() => {})
  }, [])

  const distData  = insight
    ? Object.entries(insight.moodDistribution || {}).map(([k, v]) => ({ name: k, count: v }))
    : []
  const chartData = (insight?.recentLogs || [])
    .map((l: any, i: number) => ({ day: `${i+1}`, score: l.moodScore }))
    .reverse()

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-5">
      <h1 className="text-2xl font-black text-gray-800">📊 الإحصاءات والتقارير</h1>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold mb-4">توزيع المزاج (30 يوم)</h3>
          {distData.length > 0 ? (
            <ResponsiveContainer width="100%" height={180}>
              <BarChart data={distData}>
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#7209B7" radius={[6,6,0,0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-purple-200 text-sm">لا توجد بيانات بعد</div>
          )}
        </div>
        <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
          <h3 className="font-bold mb-4">اتجاه المزاج</h3>
          {chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height={180}>
              <LineChart data={chartData}>
                <XAxis dataKey="day" tick={{ fontSize: 10 }} />
                <YAxis domain={[1,10]} tick={{ fontSize: 10 }} />
                <Tooltip />
                <Line type="monotone" dataKey="score" stroke="#F72585" strokeWidth={2.5} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-40 flex items-center justify-center text-purple-200 text-sm">لا توجد بيانات بعد</div>
          )}
        </div>
      </div>
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold mb-4">نتائج التقييمات السابقة</h3>
        <div className="space-y-3">
          {assessments.slice(0,6).map((a: any) => (
            <div key={a.id} className="flex items-center justify-between p-3 bg-purple-50/50 rounded-xl">
              <div>
                <div className="font-bold text-sm text-gray-800">{a.assessmentName}</div>
                <div className="text-xs text-gray-500">{new Date(a.takenAt).toLocaleDateString('ar')}</div>
              </div>
              <div className="text-left">
                <div className="font-black text-purple-700">{a.totalScore}/{a.maxScore}</div>
                <div className={`text-xs font-bold ${
                  a.severityLevel === 'minimal' ? 'text-green-600' :
                  a.severityLevel === 'mild'    ? 'text-yellow-600' :
                  a.severityLevel === 'moderate'? 'text-orange-600' : 'text-red-600'}`}>
                  {a.severityLevel}
                </div>
              </div>
            </div>
          ))}
          {assessments.length === 0 && (
            <p className="text-gray-400 text-sm text-center py-4">لا توجد تقييمات بعد</p>
          )}
        </div>
      </div>
    </div>
  )
}
