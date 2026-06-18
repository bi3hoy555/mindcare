// src/pages/Assessments.tsx
import { useState } from 'react'
import { assessApi } from '@/services/api'
import toast from 'react-hot-toast'

const ASSESSMENTS = {
  PHQ9: {
    name: 'مقياس الاكتئاب',
    code: 'PHQ-9',
    icon: '🧠',
    color: 'purple',
    gradient: 'from-violet-600 to-purple-700',
    lightBg: '#F5F0FF',
    lightBorder: '#DDD6FF',
    accentText: '#6D28D9',
    desc: 'يقيس أعراض الاكتئاب خلال الأسبوعين الماضيين',
    options: ['أبدًا', 'أحيانًا', 'أغلب الأحيان', 'دائمًا'],
    questions: [
      'فقدان الاهتمام أو المتعة في فعل الأشياء',
      'الشعور بالإحباط أو الاكتئاب أو اليأس',
      'صعوبة النوم أو الاستمرار في النوم أو النوم كثيرًا',
      'الشعور بالتعب أو قلة الطاقة',
      'ضعف الشهية أو الإفراط في الأكل',
      'الشعور بالسوء تجاه نفسك',
      'صعوبة في التركيز',
      'التحرك أو الكلام ببطء شديد أو العكس',
      'أفكار عن إيذاء النفس',
    ],
  },
  GAD7: {
    name: 'مقياس القلق',
    code: 'GAD-7',
    icon: '😰',
    color: 'pink',
    gradient: 'from-pink-600 to-rose-600',
    lightBg: '#FFF0F6',
    lightBorder: '#FFC2DE',
    accentText: '#9D174D',
    desc: 'يقيس أعراض القلق العام',
    options: ['أبدًا', 'أحيانًا', 'أغلب الأحيان', 'دائمًا'],
    questions: [
      'الشعور بالتوتر أو القلق أو الانزعاج',
      'عدم القدرة على إيقاف القلق أو التحكم فيه',
      'القلق الزائد حول أشياء مختلفة',
      'صعوبة الاسترخاء',
      'القلق الشديد لدرجة صعوبة الجلوس بهدوء',
      'سهولة الانزعاج أو الانفعال',
      'الشعور بالخوف كأن شيئًا سيئًا سيحدث',
    ],
  },
  PSS10: {
    name: 'مقياس الضغط',
    code: 'PSS-10',
    icon: '😩',
    color: 'orange',
    gradient: 'from-orange-500 to-amber-600',
    lightBg: '#FFF8F0',
    lightBorder: '#FFD9AA',
    accentText: '#92400E',
    desc: 'يقيس مستوى الضغط النفسي المدرك',
    options: ['أبدًا', 'نادرًا', 'أحيانًا', 'كثيرًا', 'دائمًا'],
    questions: [
      'شعرت بالانزعاج بسبب حدوث شيء غير متوقع',
      'شعرت بعدم قدرتك على السيطرة على الأمور الهامة',
      'شعرت بالتوتر والضغط',
      'تعاملت بنجاح مع المشكلات اليومية المزعجة',
      'شعرت أنك تتعامل بفاعلية مع التغييرات الهامة',
      'شعرت بالثقة في قدرتك على التعامل مع مشاكلك الشخصية',
      'شعرت أن الأمور تسير كما تريد',
      'وجدت أنك لا تستطيع التعامل مع كل ما يجب القيام به',
      'تمكنت من السيطرة على التهيج في حياتك',
      'شعرت أن الأمور خارجة عن سيطرتك',
    ],
  },
  DASS21: {
    name: 'اكتئاب وقلق وضغط',
    code: 'DASS-21',
    icon: '🌊',
    color: 'blue',
    gradient: 'from-blue-600 to-indigo-700',
    lightBg: '#F0F4FF',
    lightBorder: '#C2D0FF',
    accentText: '#1E3A8A',
    desc: '21 سؤالاً · يقيس ثلاثة محاور معاً',
    options: ['لم ينطبق عليّ', 'انطبق نوعًا ما', 'انطبق كثيرًا', 'انطبق تمامًا'],
    questions: [
      'صعوبة الهدوء', 'جفاف الفم', 'لم أشعر بأي مشاعر إيجابية',
      'صعوبة التنفس', 'صعوبة الإقدام على أي نشاط', 'ردود فعل مبالغ فيها',
      'الارتجاف في اليدين', 'الشعور بالعصبية الشديدة',
      'قلق حول مواقف قد أشعر فيها بالذعر', 'لم يكن لديّ ما أتطلع إليه',
      'وجدت نفسي أنزعج بسهولة', 'أحسست بأنني أستنزف طاقتي كثيرًا',
      'حزنت واكتأبت', 'لم أتحمل أي شيء يمنعني من إنهاء مهامي',
      'شعرت بالذعر', 'لم أشعر بأي حماس', 'شعرت بأنني لا قيمة لي',
      'شعرت بالحساسية الشديدة', 'تعرقت بشكل واضح دون جهد بدني',
      'خفت دون سبب', 'شعرت بأن الحياة لا معنى لها',
    ],
  },
  UCLA3: {
    name: 'مقياس الوحدة',
    code: 'UCLA-3',
    icon: '🫂',
    color: 'green',
    gradient: 'from-emerald-500 to-teal-600',
    lightBg: '#F0FBF7',
    lightBorder: '#A7F3D0',
    accentText: '#065F46',
    desc: 'يقيس الشعور بالوحدة والعزلة',
    options: ['نادرًا', 'أحيانًا', 'كثيرًا'],
    questions: [
      'كم مرة تشعر بأنك تفتقر إلى الرفقة؟',
      'كم مرة تشعر بأنك متروك وحيدًا؟',
      'كم مرة تشعر بالعزلة عن الآخرين؟',
    ],
  },
}

type AssessKey = keyof typeof ASSESSMENTS

export default function Assessments() {
  const [active, setActive]   = useState<AssessKey | null>(null)
  const [answers, setAnswers] = useState<number[]>([])
  const [result, setResult]   = useState<any>(null)
  const [saving, setSaving]   = useState(false)

  const startTest = (code: AssessKey) => {
    setActive(code)
    setAnswers([])
    setResult(null)
  }

  const selectAnswer = (qi: number, val: number) => {
    setAnswers(p => { const a = [...p]; a[qi] = val; return a })
  }

  const submitTest = async () => {
    const test = ASSESSMENTS[active!]
    if (answers.length < test.questions.length || answers.some(a => a === undefined)) {
      toast.error('أجب على جميع الأسئلة'); return
    }
    setSaving(true)
    try {
      const { data } = await assessApi.submit({ code: active, answers })
      setResult(data)
      toast.success('تم حفظ نتيجتك ✅')
    } catch { toast.error('حدث خطأ في الحفظ') }
    finally { setSaving(false) }
  }

  const test     = active ? ASSESSMENTS[active] : null
  const answered = answers.filter(a => a !== undefined).length
  const progress = test ? Math.round((answered / test.questions.length) * 100) : 0

  // ── Result view ─────────────────────────────────────────────────
  if (result) {
    const lvl = result.severityLevel
    const lvlStyle = lvl === 'minimal' ? { bg: '#ECFDF5', text: '#065F46', label: 'خفيف جداً' }
      : lvl === 'mild'     ? { bg: '#FEF9C3', text: '#854D0E', label: 'خفيف' }
      : lvl === 'moderate' ? { bg: '#FFF7ED', text: '#9A3412', label: 'متوسط' }
      :                      { bg: '#FEF2F2', text: '#991B1B', label: 'شديد' }

    return (
      <div className="flex-1 overflow-y-auto bg-[#FBF9FF]">
        <div className={`bg-gradient-to-l ${test?.gradient} px-6 py-10 text-white text-center`}>
          <div className="text-5xl mb-3">
            {lvl === 'minimal' ? '😊' : lvl === 'mild' ? '😔' : lvl === 'moderate' ? '😰' : '😢'}
          </div>
          <h2 className="text-xl font-black mb-1">{result.assessmentName}</h2>
          <div className="text-white/70 text-sm">{test?.desc}</div>
          <div className="mt-5 flex items-end justify-center gap-1">
            <span className="text-6xl font-black">{result.totalScore}</span>
            <span className="text-2xl text-white/60 mb-2">/{result.maxScore}</span>
          </div>
        </div>

        <div className="px-5 py-5 space-y-4">
          <div
            style={{ background: lvlStyle.bg, color: lvlStyle.text }}
            className="rounded-2xl p-4 flex items-center gap-4"
          >
            <div className="w-12 h-12 rounded-xl bg-white/60 flex items-center justify-center text-2xl flex-shrink-0">
              {lvl === 'minimal' ? '✅' : lvl === 'mild' ? '🟡' : lvl === 'moderate' ? '🟠' : '🔴'}
            </div>
            <div>
              <div className="font-black text-base">{lvlStyle.label}</div>
              <div className="text-sm opacity-80 mt-0.5 leading-relaxed">{result.interpretation}</div>
            </div>
          </div>

          {result.subScores && (
            <div className="grid grid-cols-3 gap-3">
              {Object.entries(result.subScores).map(([k, v]: any) => (
                <div key={k} className="bg-white rounded-2xl p-4 text-center border border-purple-50 shadow-sm">
                  <div className="text-3xl font-black text-purple-700">{v}</div>
                  <div className="text-xs text-gray-500 mt-1">
                    {k === 'depression' ? '🧠 اكتئاب' : k === 'anxiety' ? '😰 قلق' : '😩 ضغط'}
                  </div>
                </div>
              ))}
            </div>
          )}

          <button
            onClick={() => { setActive(null); setResult(null) }}
            className="w-full py-4 rounded-2xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-black text-base"
          >
            ← العودة للتقييمات
          </button>
        </div>
      </div>
    )
  }

  // ── Quiz view ────────────────────────────────────────────────────
  if (test && active) return (
    <div className="flex-1 overflow-y-auto bg-[#FBF9FF]">
      {/* Sticky progress header */}
      <div className={`bg-gradient-to-l ${test.gradient} px-5 py-5 sticky top-0 z-10`}>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <span className="text-2xl">{test.icon}</span>
            <div>
              <div className="text-white font-black text-base leading-tight">{test.name}</div>
              <div className="text-white/70 text-xs">{test.code}</div>
            </div>
          </div>
          <div className="text-white font-black text-lg">{answered}<span className="text-white/50 text-sm">/{test.questions.length}</span></div>
        </div>
        <div className="h-2 bg-white/20 rounded-full overflow-hidden">
          <div
            className="h-full bg-white rounded-full transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      <div className="px-4 py-4 space-y-3">
        {test.questions.map((q, i) => (
          <div
            key={i}
            style={answers[i] !== undefined ? { borderColor: test.lightBorder } : {}}
            className="bg-white rounded-2xl border border-gray-100 overflow-hidden shadow-sm"
          >
            {/* Question */}
            <div className="flex gap-3 px-4 pt-4 pb-3">
              <div
                style={answers[i] !== undefined ? { background: test.lightBg, color: test.accentText } : {}}
                className="w-7 h-7 rounded-full bg-gray-100 text-gray-400 flex items-center justify-center text-xs font-black flex-shrink-0 mt-0.5 transition-colors"
              >
                {answers[i] !== undefined ? '✓' : i + 1}
              </div>
              <p className="text-sm text-gray-800 font-semibold leading-relaxed">{q}</p>
            </div>
            {/* Options */}
            <div className="grid grid-cols-2 gap-2 px-4 pb-4">
              {test.options.map((opt, j) => (
                <button
                  key={j}
                  onClick={() => selectAnswer(i, j)}
                  className="py-2.5 px-3 rounded-xl text-xs font-bold transition-all text-right"
                  style={
                    answers[i] === j
                      ? { background: `linear-gradient(135deg, #7209B7, #F72585)`, color: 'white' }
                      : { background: '#F5F0FF', color: '#4B0082' }
                  }
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>
        ))}

        <div className="flex gap-3 pt-2 pb-4">
          <button
            onClick={() => setActive(null)}
            className="flex-1 py-3.5 rounded-2xl border-2 border-purple-200 text-purple-700 font-bold hover:bg-purple-50 transition-colors"
          >
            ← إلغاء
          </button>
          <button
            onClick={submitTest}
            disabled={answered < test.questions.length || saving}
            className="flex-2 px-8 py-3.5 rounded-2xl font-black text-white transition-all disabled:opacity-40"
            style={{ flex: 2, background: 'linear-gradient(135deg, #7209B7, #F72585)' }}
          >
            {saving ? '⏳ جارٍ الحفظ...' : '✅ إرسال النتيجة'}
          </button>
        </div>
      </div>
    </div>
  )

  // ── Cards view ────────────────────────────────────────────────────
  return (
    <div className="flex-1 overflow-y-auto bg-[#FBF9FF]">
      {/* Header */}
      <div className="bg-gradient-to-l from-[#3A0078] to-[#7209B7] px-6 py-7 relative overflow-hidden">
        <div className="absolute inset-0 opacity-10 pointer-events-none"
          style={{ background: 'radial-gradient(circle at 20% 50%, #fff 0%, transparent 70%)' }} />
        <div className="relative">
          <h1 className="text-2xl font-black text-white mb-1">📋 التقييمات النفسية</h1>
          <p className="text-purple-200 text-sm">أدوات مقننة لتقييم الصحة النفسية — اختر اختبارًا للبدء</p>
          <div className="flex gap-3 mt-4">
            <div className="bg-white/15 border border-white/20 rounded-xl px-4 py-2 text-center">
              <div className="text-white font-black text-lg">{Object.keys(ASSESSMENTS).length}</div>
              <div className="text-purple-200 text-[10px]">اختبارات</div>
            </div>
            <div className="bg-white/15 border border-white/20 rounded-xl px-4 py-2 text-center">
              <div className="text-white font-black text-lg">
                {Object.values(ASSESSMENTS).reduce((s, t) => s + t.questions.length, 0)}
              </div>
              <div className="text-purple-200 text-[10px]">سؤال إجمالي</div>
            </div>
            <div className="bg-white/15 border border-white/20 rounded-xl px-4 py-2 text-center">
              <div className="text-white font-black text-lg">100%</div>
              <div className="text-purple-200 text-[10px]">مجاني</div>
            </div>
          </div>
        </div>
      </div>

      {/* Cards Grid — full width, 3 cols on xl */}
      <div className="p-4 grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {Object.entries(ASSESSMENTS).map(([code, t]) => (
          <button
            key={code}
            onClick={() => startTest(code as AssessKey)}
            className="bg-white rounded-2xl overflow-hidden border border-gray-100 shadow-sm hover:shadow-lg hover:border-purple-200 transition-all text-right group"
          >
            {/* Card gradient header */}
            <div className={`bg-gradient-to-l ${t.gradient} p-4 relative overflow-hidden`}>
              <div className="absolute top-0 left-0 bottom-0 w-1/2 opacity-10"
                style={{ background: 'radial-gradient(circle at 30% 50%, #fff 0%, transparent 70%)' }} />
              <div className="relative flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-11 h-11 rounded-xl bg-white/20 border border-white/30 flex items-center justify-center text-2xl">
                    {t.icon}
                  </div>
                  <div>
                    <div className="text-white font-black text-base leading-tight">{t.code}</div>
                    <div className="text-white/70 text-[11px] mt-0.5">{t.questions.length} سؤال</div>
                  </div>
                </div>
                <div className="w-8 h-8 rounded-full bg-white/20 border border-white/30 flex items-center justify-center group-hover:bg-white/30 transition-colors">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M5 12h14M12 5l-7 7 7 7" />
                  </svg>
                </div>
              </div>
            </div>

            {/* Card body */}
            <div className="p-4">
              <h3 className="font-black text-gray-800 text-sm mb-1">{t.name}</h3>
              <p className="text-xs text-gray-500 leading-relaxed">{t.desc}</p>

              {/* Options preview */}
              <div className="mt-3 flex gap-1 flex-wrap">
                {t.options.slice(0, 3).map((opt, i) => (
                  <span
                    key={i}
                    style={{ background: t.lightBg, color: t.accentText, borderColor: t.lightBorder }}
                    className="text-[10px] font-semibold px-2 py-0.5 rounded-full border"
                  >
                    {opt}
                  </span>
                ))}
                {t.options.length > 3 && (
                  <span className="text-[10px] text-gray-400 px-1 py-0.5">+{t.options.length - 3}</span>
                )}
              </div>

              {/* CTA */}
              <div
                style={{ background: t.lightBg, color: t.accentText }}
                className="mt-3 py-2.5 rounded-xl text-center text-xs font-black tracking-wide group-hover:opacity-90 transition-opacity"
              >
                ابدأ التقييم ←
              </div>
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}
