// src/pages/Chat.tsx
import { useState, useEffect, useRef } from 'react'
import { chatApi } from '../services/api'
import toast from 'react-hot-toast'

interface Message {
  id: number
  role: 'user' | 'assistant'
  content: string
  createdAt: string
}

interface Session {
  id: number
  title: string
  createdAt: string
  messages: Message[]
}

export default function Chat() {
  const [sessions, setSessions]       = useState<Session[]>([])
  const [activeId, setActiveId]       = useState<number | null>(null)
  const [messages, setMessages]       = useState<Message[]>([])
  const [input, setInput]             = useState('')
  const [sending, setSending]         = useState(false)
  const [loadingSessions, setLoadingSessions] = useState(true)
  const [loadingMsgs, setLoadingMsgs] = useState(false)
  const [showSidebar, setShowSidebar] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  // Load sessions on mount
  useEffect(() => {
    chatApi.getSessions()
      .then(r => setSessions(r.data ?? []))
      .catch(() => toast.error('تعذّر تحميل المحادثات'))
      .finally(() => setLoadingSessions(false))
  }, [])

  // Scroll to bottom on new message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const openSession = async (id: number) => {
    setActiveId(id)
    setShowSidebar(false)
    setLoadingMsgs(true)
    try {
      const r = await chatApi.getSession(id)
      setMessages(r.data?.messages ?? [])
    } catch {
      toast.error('تعذّر تحميل المحادثة')
    } finally {
      setLoadingMsgs(false)
    }
  }

  const newSession = async () => {
    try {
      const r = await chatApi.startSession('محادثة جديدة')
      const session = r.data
      setSessions(prev => [session, ...prev])
      setActiveId(session.id)
      setMessages([])
      setShowSidebar(false)
    } catch {
      toast.error('تعذّر إنشاء محادثة جديدة')
    }
  }

  const sendMessage = async () => {
    const text = input.trim()
    if (!text || sending) return

    if (!activeId) {
      try {
        const r = await chatApi.startSession('محادثة جديدة')
        const session = r.data
        setSessions(prev => [session, ...prev])
        setActiveId(session.id)
        await doSend(session.id, text)
      } catch {
        toast.error('تعذّر إنشاء جلسة')
      }
      return
    }
    await doSend(activeId, text)
  }

  const doSend = async (sessionId: number, text: string) => {
    setSending(true)
    setInput('')
    const tempMsg: Message = {
      id: Date.now(),
      role: 'user',
      content: text,
      createdAt: new Date().toISOString(),
    }
    setMessages(prev => [...prev, tempMsg])

    try {
      const r = await chatApi.send(sessionId, text)
      // Replace temp with real messages returned from server
      const returned = r.data?.messages ?? r.data
      if (Array.isArray(returned)) {
        setMessages(returned)
      } else if (returned?.content) {
        setMessages(prev => [...prev, returned])
      }
    } catch {
      toast.error('تعذّر إرسال الرسالة')
      setMessages(prev => prev.filter(m => m.id !== tempMsg.id))
      setInput(text)
    } finally {
      setSending(false)
    }
  }

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage() }
  }

  const activeSession = sessions.find(s => s.id === activeId)

  return (
    <div className="flex-1 flex overflow-hidden bg-[#FBF9FF]">

      {/* ── Sessions Sidebar ── */}
      <aside className={`
        fixed inset-y-0 right-0 z-30 w-72 bg-white border-l border-purple-100 shadow-xl flex flex-col
        transform transition-transform duration-300
        lg:static lg:translate-x-0 lg:shadow-none lg:z-auto
        ${showSidebar ? 'translate-x-0' : 'translate-x-full lg:translate-x-0'}
      `}>
        <div className="p-4 border-b border-purple-100 flex items-center justify-between">
          <h2 className="font-bold text-gray-800 text-sm">المحادثات</h2>
          <button onClick={newSession}
            className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-white text-lg font-bold hover:opacity-90 transition-opacity"
            title="محادثة جديدة">
            +
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {loadingSessions ? (
            <div className="flex items-center justify-center h-24 text-purple-300 text-sm">⏳ جارٍ التحميل...</div>
          ) : sessions.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-32 text-purple-200 gap-2 text-sm">
              <span className="text-3xl">💬</span>
              <span>لا توجد محادثات بعد</span>
            </div>
          ) : sessions.map(s => (
            <button key={s.id} onClick={() => openSession(s.id)}
              className={`w-full text-right px-3 py-2.5 rounded-xl text-sm transition-all ${
                activeId === s.id
                  ? 'bg-purple-50 text-purple-700 font-bold border border-purple-200'
                  : 'text-gray-600 hover:bg-gray-50'
              }`}>
              <div className="font-medium truncate">{s.title || 'محادثة'}</div>
              <div className="text-xs text-gray-400 mt-0.5">
                {new Date(s.createdAt).toLocaleDateString('ar-EG')}
              </div>
            </button>
          ))}
        </div>
      </aside>

      {/* Overlay for mobile sidebar */}
      {showSidebar && (
        <div className="fixed inset-0 z-20 bg-black/40 lg:hidden" onClick={() => setShowSidebar(false)} />
      )}

      {/* ── Chat Area ── */}
      <div className="flex-1 flex flex-col overflow-hidden">

        {/* Header */}
        <div className="bg-white border-b border-purple-100 px-4 py-3 flex items-center gap-3 flex-shrink-0">
          <button onClick={() => setShowSidebar(true)}
            className="lg:hidden w-8 h-8 rounded-lg bg-purple-50 flex items-center justify-center text-purple-600 hover:bg-purple-100 transition-colors">
            ☰
          </button>
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-xl flex-shrink-0">
            🔮
          </div>
          <div>
            <div className="font-bold text-gray-800 text-sm">
              {activeSession?.title || 'نور — مساعدك النفسي'}
            </div>
            <div className="text-xs text-green-500 font-medium">● متاح دائماً</div>
          </div>
          <button onClick={newSession}
            className="mr-auto px-3 py-1.5 rounded-lg bg-purple-50 text-purple-600 text-xs font-bold hover:bg-purple-100 transition-colors">
            + جديد
          </button>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {!activeId && !loadingMsgs && (
            <div className="flex flex-col items-center justify-center h-full gap-5 text-center px-4">
              <div className="w-20 h-20 rounded-3xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-4xl shadow-lg shadow-purple-500/30">
                🔮
              </div>
              <div>
                <h3 className="text-lg font-black text-gray-800 mb-1">مرحباً! أنا نور</h3>
                <p className="text-sm text-gray-500 max-w-xs">
                  مساعدك النفسي الذكي — هنا للاستماع إليك ودعمك في أي وقت.
                  شاركني ما يدور في ذهنك.
                </p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-sm">
                {[
                  'أشعر بالقلق اليوم',
                  'أحتاج للتحدث مع شخص',
                  'أريد تحسين مزاجي',
                  'أمر بوقت صعب',
                ].map(s => (
                  <button key={s} onClick={() => { setInput(s); sendMessage() }}
                    className="px-4 py-2.5 rounded-xl bg-white border border-purple-100 text-sm text-gray-600 hover:border-purple-300 hover:bg-purple-50 transition-all text-right">
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {loadingMsgs && (
            <div className="flex items-center justify-center h-32 text-purple-300 text-sm">
              ⏳ جارٍ تحميل المحادثة...
            </div>
          )}

          {!loadingMsgs && messages.map((msg) => (
            <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-start' : 'justify-end'}`}>
              <div className={`max-w-[80%] flex gap-2 items-end ${msg.role === 'user' ? 'flex-row' : 'flex-row-reverse'}`}>
                {msg.role === 'assistant' && (
                  <div className="w-7 h-7 rounded-xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-sm flex-shrink-0 mb-0.5">
                    🔮
                  </div>
                )}
                <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-white border border-purple-100 text-gray-700 rounded-tr-sm'
                    : 'bg-gradient-to-br from-[#7209B7] to-[#5B0EA6] text-white rounded-tl-sm'
                }`}>
                  {msg.content}
                </div>
              </div>
            </div>
          ))}

          {sending && (
            <div className="flex justify-end">
              <div className="flex gap-2 items-end flex-row-reverse">
                <div className="w-7 h-7 rounded-xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-sm flex-shrink-0">
                  🔮
                </div>
                <div className="px-4 py-3 rounded-2xl rounded-tl-sm bg-purple-100">
                  <div className="flex gap-1 items-center h-4">
                    <span className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="w-2 h-2 bg-purple-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                </div>
              </div>
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div className="bg-white border-t border-purple-100 px-4 py-3 flex-shrink-0">
          <div className="flex gap-2 items-end">
            <textarea
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="اكتب رسالتك هنا..."
              rows={1}
              className="flex-1 bg-purple-50 border border-purple-100 rounded-2xl px-4 py-3 text-sm text-gray-700 placeholder-gray-400 focus:outline-none focus:border-purple-400 focus:ring-2 focus:ring-purple-200 resize-none transition-all"
              style={{ minHeight: '48px', maxHeight: '120px' }}
            />
            <button
              onClick={sendMessage}
              disabled={!input.trim() || sending}
              className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#7209B7] to-[#F72585] flex items-center justify-center text-white text-xl disabled:opacity-40 hover:opacity-90 active:scale-95 transition-all shadow-md shadow-purple-500/30 flex-shrink-0"
            >
              {sending ? '⏳' : '➤'}
            </button>
          </div>
          <p className="text-xs text-gray-400 text-center mt-2">
            Enter للإرسال • Shift+Enter لسطر جديد
          </p>
        </div>
      </div>
    </div>
  )
}
