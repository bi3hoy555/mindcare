// src/pages/Recommendations.tsx
import { useState } from 'react'
import { mediaRecsApi } from '@/services/api'
import { recsApi } from '@/services/api'
import toast from 'react-hot-toast'
import { useEffect } from 'react'

// ── Types ─────────────────────────────────────────────────────────────
interface MediaItem {
  id: number
  type: 'movie' | 'book'
  title: string
  overview: string
  genres: string
  mood: string
  rating: number
  year: number
}

interface GeneralRec {
  id: number
  category: string
  title: string
  description?: string
  isRead: boolean
}

// ── Config ────────────────────────────────────────────────────────────
const MOODS = [
  { key: 'happy',     ar: 'سعيد',      emoji: '😊', color: '#FFBE0B' },
  { key: 'sad',       ar: 'حزين',      emoji: '😔', color: '#9B8ED4' },
  { key: 'anxious',   ar: 'قلق',       emoji: '😰', color: '#60A5FA' },
  { key: 'stressed',  ar: 'متوتر',     emoji: '😤', color: '#FB923C' },
  { key: 'depressed', ar: 'منهك',      emoji: '😞', color: '#A78BFA' },
  { key: 'angry',     ar: 'غاضب',      emoji: '😠', color: '#F87171' },
  { key: 'neutral',   ar: 'محايد',     emoji: '😐', color: '#94A3B8' },
  { key: 'crisis',    ar: 'بحاجة دعم', emoji: '💜', color: '#EC4899' },
]

const GENRE_ICONS: Record<string, string> = {
  Drama: '🎭', Comedy: '😄', Action: '💥', Horror: '👻',
  Romance: '❤️', Thriller: '🔪', Adventure: '🗺️', Fantasy: '🧙',
  'Science Fiction': '🚀', Mystery: '🔍', Animation: '🎨', Documentary: '📽️',
  Fiction: '📖', 'Non-Fiction': '📚', Biography: '👤', 'Self-Help': '🌱',
  Psychology: '🧠', Poetry: '✍️', 'Historical Fiction': '🏛️',
}

const ICONS_GENERAL: Record<string, string> = {
  exercise: '🧘', tip: '💡', activity: '🎯', book: '📚', movie: '🎬',
}

function pickGenreIcon(genres: string): string {
  if (!genres) return '🎬'
  const g = genres.split(/[,|/]/).map(s => s.trim())[0]
  return GENRE_ICONS[g] || '🎬'
}

function StarRating({ rating, max = 10 }: { rating: number; max?: number }) {
  const pct = Math.round((rating / max) * 5)
  return (
    <span className="text-xs text-yellow-500">
      {'★'.repeat(pct)}{'☆'.repeat(5 - pct)}
      <span className="text-gray-400 mr-1">{rating.toFixed(1)}</span>
    </span>
  )
}

// ── Main Component ────────────────────────────────────────────────────
export default function Recommendations() {
  const [activeMood,    setActiveMood]    = useState<string>('')
  const [activeTab,     setActiveTab]     = useState<'movies' | 'books' | 'general'>('movies')
  const [movies,        setMovies]        = useState<MediaItem[]>([])
  const [books,         setBooks]         = useState<MediaItem[]>([])
  const [generalRecs,   setGeneralRecs]   = useState<GeneralRec[]>([])
  const [loadingAI,     setLoadingAI]     = useState(false)
  const [loadingGen,    setLoadingGen]    = useState(false)

  // Load general recs on mount
  useEffect(() => {
    setLoadingGen(true)
    recsApi.get()
      .then(r => setGeneralRecs(r.data || []))
      .catch(() => {})
      .finally(() => setLoadingGen(false))
  }, [])

  const fetchMediaRecs = async (mood: string) => {
    if (loadingAI) return
    setActiveMood(mood)
    setLoadingAI(true)
    setMovies([])
    setBooks([])
    try {
      const { data } = await mediaRecsApi.get(mood, 8)
      setMovies(data.movies || [])
      setBooks(data.books  || [])
      setActiveTab('movies')
    } catch {
      toast.error('تعذّر تحميل التوصيات — تأكد من تشغيل الـ AI Service')
    } finally {
      setLoadingAI(false)
    }
  }

  const refreshGeneral = async () => {
    setLoadingGen(true)
    try {
      const r = await recsApi.generate()
      setGeneralRecs(r.data || [])
      toast.success('تم توليد توصيات جديدة ✨')
    } catch {
      toast.error('فشل توليد التوصيات')
    } finally {
      setLoadingGen(false)
    }
  }

  const markRead = async (id: number) => {
    setGeneralRecs(p => p.map(r => r.id === id ? { ...r, isRead: true } : r))
    try { await recsApi.markRead(id) } catch {
      setGeneralRecs(p => p.map(r => r.id === id ? { ...r, isRead: false } : r))
    }
  }

  const selectedMoodObj = MOODS.find(m => m.key === activeMood)

  return (
    <div className="flex-1 overflow-y-auto p-6 space-y-6" dir="rtl">

      {/* ── Header ── */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-black text-gray-800">💡 التوصيات الذكية</h1>
          <p className="text-sm text-gray-500 mt-0.5">اختار مزاجك — وهنجيبلك كتب وأفلام مناسبة بالذكاء الاصطناعي</p>
        </div>
      </div>

      {/* ══════════════════════════════════════════════════════════
          ① Mood Selector (Task 1)
      ══════════════════════════════════════════════════════════ */}
      <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
        <h3 className="font-bold text-gray-800 mb-1">🎭 ما مزاجك دلوقتي؟</h3>
        <p className="text-xs text-gray-400 mb-4">الـ AI هيختار ليك محتوى يناسب حالتك</p>
        <div className="grid grid-cols-4 gap-2">
          {MOODS.map(m => (
            <button
              key={m.key}
              onClick={() => fetchMediaRecs(m.key)}
              disabled={loadingAI}
              className={`flex flex-col items-center gap-1.5 p-3 rounded-2xl border-2 transition-all text-center disabled:opacity-60 ${
                activeMood === m.key
                  ? 'border-purple-500 bg-purple-50 shadow-sm'
                  : 'border-transparent bg-gray-50 hover:border-purple-200 hover:bg-white'
              }`}
            >
              <span className="text-2xl">{m.emoji}</span>
              <span className={`text-xs font-bold ${activeMood === m.key ? 'text-purple-700' : 'text-gray-600'}`}>
                {m.ar}
              </span>
            </button>
          ))}
        </div>

        {loadingAI && (
          <div className="mt-4 flex items-center gap-2 text-purple-600 text-sm">
            <div className="w-4 h-4 border-2 border-purple-300 border-t-purple-600 rounded-full animate-spin" />
            الـ AI بيحلل المحتوى...
          </div>
        )}
      </div>

      {/* ══════════════════════════════════════════════════════════
          ② Media Results (Movies + Books)
      ══════════════════════════════════════════════════════════ */}
      {(movies.length > 0 || books.length > 0) && (
        <div className="bg-white rounded-2xl shadow-sm border border-purple-50 overflow-hidden">
          {/* Tabs */}
          <div className="flex border-b border-purple-50">
            {[
              { key: 'movies' as const, label: '🎬 أفلام', count: movies.length },
              { key: 'books'  as const, label: '📚 كتب',   count: books.length  },
            ].map(tab => (
              <button
                key={tab.key}
                onClick={() => setActiveTab(tab.key)}
                className={`flex-1 py-3 text-sm font-bold transition-colors flex items-center justify-center gap-1.5 ${
                  activeTab === tab.key
                    ? 'bg-purple-50 text-purple-700 border-b-2 border-purple-500'
                    : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                }`}
              >
                {tab.label}
                <span className={`text-xs px-1.5 py-0.5 rounded-full ${
                  activeTab === tab.key ? 'bg-purple-600 text-white' : 'bg-gray-100 text-gray-500'
                }`}>{tab.count}</span>
              </button>
            ))}
          </div>

          {/* Mood badge */}
          {selectedMoodObj && (
            <div className="px-5 pt-4 pb-2 flex items-center gap-2">
              <span className="text-lg">{selectedMoodObj.emoji}</span>
              <span className="text-sm font-bold text-gray-700">
                نتائج لمزاج «{selectedMoodObj.ar}»
              </span>
              <span className="text-xs text-gray-400 mr-auto">
                {activeTab === 'movies' ? movies.length : books.length} نتيجة
              </span>
            </div>
          )}

          {/* Cards */}
          <div className="p-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {(activeTab === 'movies' ? movies : books).map(item => (
              <div key={item.id}
                className="bg-gray-50 rounded-2xl p-4 border border-gray-100 hover:border-purple-200 hover:bg-white transition-all group"
              >
                <div className="flex items-start gap-3">
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-2xl flex-shrink-0 shadow-sm">
                    {item.type === 'movie' ? pickGenreIcon(item.genres) : '📖'}
                  </div>
                  <div className="min-w-0 flex-1">
                    <h4 className="font-bold text-gray-800 text-sm leading-snug line-clamp-2 group-hover:text-purple-700 transition-colors">
                      {item.title}
                    </h4>
                    <div className="flex items-center gap-2 mt-1 flex-wrap">
                      {item.year > 0 && (
                        <span className="text-xs text-gray-400">{item.year}</span>
                      )}
                      <StarRating
                        rating={item.rating}
                        max={item.type === 'movie' ? 10 : 5}
                      />
                    </div>
                  </div>
                </div>

                {item.overview && (
                  <p className="text-xs text-gray-500 mt-2.5 leading-relaxed line-clamp-3">
                    {item.overview}
                  </p>
                )}

                {item.genres && (
                  <div className="flex flex-wrap gap-1 mt-2.5">
                    {item.genres.split(/[,|]/).slice(0, 3).map(g => (
                      <span key={g}
                        className="text-xs bg-purple-100 text-purple-700 font-bold px-2 py-0.5 rounded-full">
                        {g.trim()}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Empty state when no mood picked */}
      {!activeMood && !loadingAI && (
        <div className="bg-white rounded-2xl p-10 border border-purple-50 text-center shadow-sm">
          <div className="text-5xl mb-3">🎭</div>
          <p className="text-gray-400 text-sm">اختار مزاجك فوق وهنجيبلك أفضل الأفلام والكتب المناسبة</p>
        </div>
      )}

      {/* ══════════════════════════════════════════════════════════
          ③ General AI Recommendations (existing backend)
      ══════════════════════════════════════════════════════════ */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-gray-800">✨ توصيات شخصية</h3>
          <button
            onClick={refreshGeneral}
            disabled={loadingGen}
            className="text-xs px-3 py-1.5 rounded-xl bg-purple-100 text-purple-700 font-bold hover:bg-purple-200 disabled:opacity-50 transition-colors"
          >
            {loadingGen ? '⏳ جارٍ...' : '🔄 جدّد'}
          </button>
        </div>

        {loadingGen ? (
          <div className="text-center py-8 text-purple-400 text-sm">⏳ جارٍ التحميل...</div>
        ) : generalRecs.length === 0 ? (
          <div className="bg-white rounded-2xl p-8 border border-purple-50 text-center shadow-sm">
            <div className="text-4xl mb-2">💡</div>
            <p className="text-gray-400 text-sm">لا توجد توصيات بعد — اضغط «جدّد»</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {generalRecs.map((r: GeneralRec) => (
              <div
                key={r.id}
                onClick={() => !r.isRead && markRead(r.id)}
                className={`bg-white rounded-2xl p-4 shadow-sm border transition-all cursor-pointer ${
                  r.isRead
                    ? 'border-gray-100 opacity-70'
                    : 'border-purple-100 hover:border-purple-300 hover:shadow-md'
                }`}
              >
                <div className="flex gap-3">
                  <span className="text-2xl flex-shrink-0">
                    {ICONS_GENERAL[r.category] || '💬'}
                  </span>
                  <div>
                    <h4 className="font-bold text-gray-800 text-sm">{r.title}</h4>
                    {r.description && (
                      <p className="text-gray-500 text-xs mt-1 leading-relaxed">{r.description}</p>
                    )}
                    <div className="flex items-center gap-2 mt-2">
                      <span className="text-xs bg-purple-100 text-purple-700 font-bold px-2 py-0.5 rounded-full">
                        {r.category}
                      </span>
                      {r.isRead && <span className="text-xs text-gray-400">✅ مقروء</span>}
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
