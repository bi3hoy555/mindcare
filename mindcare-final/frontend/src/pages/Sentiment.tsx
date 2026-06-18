// src/pages/Sentiment.tsx
import { useState, useRef, useEffect } from 'react'
import { emotionApi } from '@/services/api'
import toast from 'react-hot-toast'

const FACE_MAP: Record<string, { ar: string; emoji: string; color: string }> = {
  happy:    { ar:'سعادة',    emoji:'😊', color:'#FFBE0B' },
  sad:      { ar:'حزن',      emoji:'😔', color:'#9B8ED4' },
  angry:    { ar:'غضب',      emoji:'😠', color:'#F72585' },
  fearful:  { ar:'خوف',      emoji:'😨', color:'#7B5BC8' },
  disgusted:{ ar:'اشمئزاز', emoji:'🤢', color:'#FF6B6B' },
  surprised:{ ar:'مفاجأة',  emoji:'😲', color:'#FF9500' },
  neutral:  { ar:'محايد',    emoji:'😐', color:'#8B6BBF' },
}

const MODEL_URL = 'https://cdn.jsdelivr.net/npm/face-api.js@0.22.2/weights'

export default function SentimentPage() {
  const [text,      setText]      = useState('')
  const [result,    setResult]    = useState<any>(null)
  const [loading,   setLoading]   = useState(false)
  const [camOn,     setCamOn]     = useState(false)
  const [faceScores,setFaceScores]= useState<Record<string,number>>({})
  const [modelsOk,  setModelsOk]  = useState(false)
  const videoRef  = useRef<HTMLVideoElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const timerRef  = useRef<any>(null)
  const smoothRef = useRef<Record<string,number>>({})

  // Load face-api models
  const loadModels = async () => {
    try {
      const fa = (window as any).faceapi
      if (!fa) return
      await Promise.all([
        fa.nets.tinyFaceDetector.loadFromUri(MODEL_URL),
        fa.nets.faceExpressionNet.loadFromUri(MODEL_URL),
      ])
      setModelsOk(true)
    } catch { /* silent */ }
  }

  useEffect(() => { loadModels() }, [])

  const startCam = async () => {
    if (!modelsOk) { toast.error('نماذج الكشف لم تُحمَّل بعد'); return }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode:'user' } })
      if (videoRef.current) { videoRef.current.srcObject = stream; setCamOn(true) }
      runDetect()
    } catch { toast.error('تعذّر الوصول للكاميرا') }
  }

  const stopCam = () => {
    clearTimeout(timerRef.current)
    const stream = videoRef.current?.srcObject as MediaStream
    stream?.getTracks().forEach(t => t.stop())
    if (videoRef.current) videoRef.current.srcObject = null
    setCamOn(false)
  }

  const runDetect = () => {
    const fa = (window as any).faceapi
    if (!fa || !videoRef.current) return
    const detect = async () => {
      if (!videoRef.current || !canvasRef.current) return
      try {
        const result = await fa
          .detectSingleFace(videoRef.current, new fa.TinyFaceDetectorOptions({ inputSize:224, scoreThreshold:.4 }))
          .withFaceExpressions()
        if (result) {
          const ex = result.expressions
          Object.keys(ex).forEach(k => {
            smoothRef.current[k] = (smoothRef.current[k] ?? ex[k]) * .7 + ex[k] * .3
          })
          setFaceScores({ ...smoothRef.current })
        }
      } catch { /* silent */ }
      timerRef.current = setTimeout(detect, 350)
    }
    detect()
  }

  useEffect(() => () => { stopCam() }, [])

  const analyze = async () => {
    if (text.trim().length < 3) { toast.error('اكتب نصاً أولاً'); return }
    setLoading(true)
    try {
      const faceData = Object.keys(faceScores).length > 0 ? faceScores : null
      const { data } = await emotionApi.sentiment(text, faceData)
      setResult(data)
    } catch (e: any) {
      toast.error(e.response?.data?.error || 'حدث خطأ في التحليل')
    } finally { setLoading(false) }
  }

  const domFace  = faceScores && Object.keys(faceScores).length > 0
    ? Object.entries(faceScores).sort((a,b) => b[1]-a[1])[0]
    : null

  const VERDICT_CONFIG: Record<string,{icon:string;bg:string;border:string;title:string}> = {
    agree:  { icon:'✅', bg:'bg-green-50',  border:'border-green-200', title:'تطابق — النص والوجه متسقان' },
    mild:   { icon:'⚡', bg:'bg-yellow-50', border:'border-yellow-200',title:'تناقض طفيف' },
    contra: { icon:'🚨', bg:'bg-red-50',    border:'border-red-200',   title:'تناقض واضح — هناك شيء مخفي' },
  }

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="mb-5">
        <h1 className="text-2xl font-black text-gray-800">🔬 تحليل المشاعر — نص + وجه</h1>
        <p className="text-gray-500 text-sm mt-1">يحلل ما تكتبه ويقارنه بتعبيرات وجهك live</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* LEFT: Text input */}
        <div className="space-y-4">
          <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-50">
            <div className="flex justify-between items-center mb-3">
              <h3 className="font-bold text-gray-800">📝 ما تشعر به</h3>
              <button onClick={() => setText('أنا بخير الحمد لله كل حاجة تمام')}
                className="text-xs text-purple-600 bg-purple-50 px-3 py-1.5 rounded-lg font-bold hover:bg-purple-100">
                مثال
              </button>
            </div>
            <textarea value={text} onChange={e => setText(e.target.value)} rows={6}
              placeholder="اكتب هنا ما تشعر به..." dir="rtl"
              className="w-full border border-purple-100 rounded-xl p-3 text-sm resize-none focus:outline-none focus:border-purple-400"/>
            <div className="flex justify-between items-center mt-2 mb-4 text-xs text-gray-400">
              <span>{text.length} حرف</span>
              <span>{camOn ? '📷 الكاميرا شغّالة' : '📷 الكاميرا مطفية'}</span>
            </div>
            <button onClick={analyze} disabled={loading || text.trim().length < 3}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold text-sm disabled:opacity-40 transition-all hover:opacity-90">
              {loading ? '⏳ جارٍ التحليل...' : '🔬 تحليل النص + الوجه'}
            </button>
          </div>

          {/* Text result */}
          {result && (
            <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-100">
              <h3 className="font-bold text-gray-800 mb-3">📊 نتيجة تحليل النص</h3>
              <div className="flex items-center gap-3 mb-4">
                <span className="text-4xl">{result.allScores ? Object.entries(result.allScores as Record<string,number>).sort((a,b)=>b[1]-a[1])[0]?.[0]==='happy'?'😊':result.emotion==='sad'?'😔':result.emotion==='anxious'?'😰':result.emotion==='crisis'?'🆘':'😶' : '😶'}</span>
                <div>
                  <div className="font-black text-purple-700">{result.emotion}</div>
                  <div className="text-xs text-gray-500">{result.sentiment} · {result.confidence ? (result.confidence*100).toFixed(0)+'%' : ''}</div>
                </div>
              </div>
              <div className="space-y-2">
                {result.allScores && Object.entries(result.allScores as Record<string,number>)
                  .sort((a,b) => b[1]-a[1]).slice(0,5)
                  .map(([k,v]) => (
                    <div key={k} className="flex items-center gap-2">
                      <span className="text-xs w-16 text-gray-500 text-right">{k}</span>
                      <div className="flex-1 h-2 bg-purple-50 rounded-full overflow-hidden">
                        <div className="h-full bg-gradient-to-r from-[#7209B7] to-[#F72585] rounded-full"
                          style={{ width:`${((v as number)*100).toFixed(0)}%` }}/>
                      </div>
                      <span className="text-xs text-gray-400 w-8">{((v as number)*100).toFixed(0)}%</span>
                    </div>
                  ))}
              </div>
              {result.crisisFlag && (
                <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded-xl text-sm font-bold text-red-700">
                  🚨 تم رصد محتوى يشير لأزمة — يُنصح بالتحدث مع متخصص
                </div>
              )}
            </div>
          )}
        </div>

        {/* RIGHT: Camera + comparison */}
        <div className="space-y-4">
          {/* Camera */}
          <div className="bg-black rounded-2xl overflow-hidden relative" style={{aspectRatio:'4/3'}}>
            <video ref={videoRef} autoPlay muted playsInline
              className="w-full h-full object-cover scale-x-[-1]"/>
            <canvas ref={canvasRef} className="absolute inset-0 w-full h-full scale-x-[-1]"/>

            {/* Top bar */}
            <div className="absolute top-3 left-3 right-3 flex justify-between items-center z-10">
              {camOn && (
                <div className="flex items-center gap-1.5 bg-black/60 backdrop-blur rounded-full px-3 py-1.5">
                  <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse"/>
                  <span className="text-white text-xs font-bold">LIVE</span>
                </div>
              )}
              {camOn && domFace && (
                <div className="bg-black/60 backdrop-blur rounded-full px-3 py-1.5 flex items-center gap-1.5">
                  <span>{FACE_MAP[domFace[0]]?.emoji || '😐'}</span>
                  <span className="text-white text-xs font-bold">{FACE_MAP[domFace[0]]?.ar || domFace[0]}</span>
                </div>
              )}
            </div>

            {/* Bottom emotion strip */}
            {camOn && Object.keys(faceScores).length > 0 && (
              <div className="absolute bottom-0 left-0 right-0 p-3 bg-gradient-to-t from-black/80 to-transparent z-10">
                <div className="flex gap-1">
                  {Object.entries(faceScores).sort((a,b)=>b[1]-a[1]).slice(0,5).map(([k,v]) => (
                    <div key={k} className="flex-1 flex flex-col items-center gap-1">
                      <span className="text-xs">{FACE_MAP[k]?.emoji || '😐'}</span>
                      <div className="w-full h-1 bg-white/20 rounded-full overflow-hidden">
                        <div className="h-full rounded-full transition-all duration-300"
                          style={{ width:`${(v*100).toFixed(0)}%`, background: FACE_MAP[k]?.color || '#fff' }}/>
                      </div>
                      <span className="text-white/60" style={{fontSize:'8px'}}>{FACE_MAP[k]?.ar}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* State overlay */}
            {!camOn && (
              <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-gray-900">
                <span className="text-5xl">📷</span>
                <p className="text-white font-bold">الكاميرا مطفية</p>
                <p className="text-gray-400 text-xs px-4 text-center">شغّل الكاميرا لمقارنة تعبيرات وجهك بما تكتبه</p>
                <button onClick={startCam}
                  className="px-5 py-2 rounded-xl bg-gradient-to-r from-[#7209B7] to-[#F72585] text-white font-bold text-sm">
                  📷 تشغيل
                </button>
              </div>
            )}
          </div>

          {camOn && (
            <button onClick={stopCam}
              className="w-full py-2 rounded-xl border border-red-200 text-red-600 text-sm font-bold hover:bg-red-50">
              ⏹ إيقاف الكاميرا
            </button>
          )}

          {/* Comparison card */}
          {result && result.hasOwnProperty('verdict') && (
            <div className="bg-white rounded-2xl p-5 shadow-sm border border-purple-100">
              <h3 className="font-bold text-gray-800 mb-4">⚡ مقارنة النص مع الوجه</h3>
              <div className="grid grid-cols-3 gap-3 mb-4">
                <div className="bg-purple-50 rounded-xl p-3 text-center border border-purple-100">
                  <div className="text-2xl mb-1">📝</div>
                  <div className="text-xs text-gray-500 mb-1">النص</div>
                  <div className="text-sm font-black text-purple-700">{result.emotion}</div>
                </div>
                <div className="flex items-center justify-center">
                  <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center text-xs font-black text-gray-500">VS</div>
                </div>
                <div className="bg-pink-50 rounded-xl p-3 text-center border border-pink-100">
                  <div className="text-2xl mb-1">{domFace ? FACE_MAP[domFace[0]]?.emoji || '😐' : '📷'}</div>
                  <div className="text-xs text-gray-500 mb-1">الوجه</div>
                  <div className="text-sm font-black text-pink-600">{domFace ? FACE_MAP[domFace[0]]?.ar || domFace[0] : '—'}</div>
                </div>
              </div>

              {/* Match bar */}
              <div className="mb-4">
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-gray-500">نسبة التطابق</span>
                  <span className="font-black text-purple-700">{result.matchScore ?? 75}%</span>
                </div>
                <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
                  <div className="h-full rounded-full transition-all duration-1000"
                    style={{
                      width:`${result.matchScore ?? 75}%`,
                      background: (result.matchScore ?? 75) >= 70 ? '#06D6A0' : (result.matchScore ?? 75) >= 40 ? '#FFBE0B' : '#F72585'
                    }}/>
                </div>
              </div>

              {/* Verdict */}
              {result.verdict && VERDICT_CONFIG[result.verdict] && (
                <div className={`rounded-xl p-4 border mb-3 ${VERDICT_CONFIG[result.verdict].bg} ${VERDICT_CONFIG[result.verdict].border}`}>
                  <div className="flex items-center gap-2 font-bold text-sm mb-2">
                    <span>{VERDICT_CONFIG[result.verdict].icon}</span>
                    <span>{VERDICT_CONFIG[result.verdict].title}</span>
                  </div>
                  {result.insight && <p className="text-xs text-gray-600 leading-relaxed">{result.insight}</p>}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
