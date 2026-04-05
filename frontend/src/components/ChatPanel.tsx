import { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { MessageCircle, Send } from 'lucide-react'
import { askReport } from '../api'

type Msg = { role: 'user' | 'assistant'; text: string; hint?: number }

type Props = {
  reportId: string | null
}

export function ChatPanel({ reportId }: Props) {
  const [messages, setMessages] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottom = useRef<HTMLDivElement>(null)

  useEffect(() => {
    setMessages([])
  }, [reportId])

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function send() {
    const q = input.trim()
    if (!q || !reportId || loading) return
    setInput('')
    setMessages((m) => [...m, { role: 'user', text: q }])
    setLoading(true)
    try {
      const res = await askReport(reportId, q)
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          text: res.answer,
          hint: res.retrieval_confidence_hint,
        },
      ])
    } catch (e) {
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          text: e instanceof Error ? e.message : 'Request failed',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <motion.div
      layout
      className="flex h-full min-h-[420px] flex-col overflow-hidden rounded-2xl border border-white/10 bg-slate-950/50 shadow-xl backdrop-blur-xl"
    >
      <div className="flex items-center gap-2 border-b border-white/10 px-5 py-4">
        <MessageCircle className="h-5 w-5 text-violet-300" />
        <div>
          <h3 className="font-display text-sm font-semibold text-white">Ask the report</h3>
          <p className="text-xs text-slate-500">RAG-grounded answers · not medical advice</p>
        </div>
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
        {!reportId && (
          <p className="py-8 text-center text-sm text-slate-500">Upload a report to start chatting.</p>
        )}
        <AnimatePresence initial={false}>
          {messages.map((msg, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={[
                  'max-w-[92%] rounded-2xl px-4 py-3 text-sm leading-relaxed',
                  msg.role === 'user'
                    ? 'bg-gradient-to-br from-cyan-500/30 to-violet-600/30 text-slate-100 ring-1 ring-white/10'
                    : 'bg-white/5 text-slate-200 ring-1 ring-white/10',
                ].join(' ')}
              >
                {msg.text}
                {msg.hint != null && msg.role === 'assistant' && (
                  <p className="mt-2 text-[10px] uppercase tracking-wider text-slate-500">
                    retrieval alignment ~{Math.round(msg.hint * 100)}%
                  </p>
                )}
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
        {loading && (
          <div className="flex justify-start">
            <div className="rounded-2xl bg-white/5 px-4 py-3 text-sm text-slate-400 ring-1 ring-white/10">
              <span className="inline-flex gap-1">
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-cyan-400 [animation-delay:-0.2s]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-cyan-400 [animation-delay:-0.1s]" />
                <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-cyan-400" />
              </span>
            </div>
          </div>
        )}
        <div ref={bottom} />
      </div>

      <div className="border-t border-white/10 p-3">
        <div className="flex gap-2 rounded-xl bg-slate-900/80 p-1.5 ring-1 ring-white/10">
          <input
            className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm text-white outline-none placeholder:text-slate-600"
            placeholder={reportId ? 'e.g. What was my LDL?' : 'Upload first…'}
            value={input}
            disabled={!reportId || loading}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && void send()}
          />
          <button
            type="button"
            disabled={!reportId || loading || !input.trim()}
            onClick={() => void send()}
            className="flex items-center gap-1.5 rounded-lg bg-gradient-to-r from-cyan-500 to-violet-500 px-4 py-2 text-sm font-medium text-slate-950 shadow-lg shadow-cyan-500/20 transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Send className="h-4 w-4" />
            Send
          </button>
        </div>
      </div>
    </motion.div>
  )
}
