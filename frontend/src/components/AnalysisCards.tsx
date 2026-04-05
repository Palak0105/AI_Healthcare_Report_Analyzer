import { motion } from 'framer-motion'
import { Activity, AlertTriangle, Brain, Stethoscope, Tags } from 'lucide-react'
import type { AnalyzeResponse } from '../api'

const card = {
  hidden: { opacity: 0, y: 16 },
  show: (i: number) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.06, duration: 0.4, ease: [0.22, 1, 0.36, 1] as const },
  }),
}

export function AnalysisCards({ data }: { data: AnalyzeResponse | null }) {
  if (!data) return null

  const insights = data.key_insights ?? []
  const risks = data.risk_flags ?? []
  const abnormal = data.abnormal_values ?? []
  const keywords = data.medical_keywords ?? []
  const conf = typeof data.confidence === 'number' ? Math.round(data.confidence * 100) : null

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <motion.article
        custom={0}
        variants={card}
        initial="hidden"
        animate="show"
        className="rounded-2xl border border-white/10 bg-gradient-to-br from-cyan-500/10 via-transparent to-transparent p-6 shadow-lg backdrop-blur-xl lg:col-span-2"
      >
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-2 text-cyan-300">
            <Brain className="h-5 w-5" />
            <span className="font-display text-sm font-semibold uppercase tracking-wide">Summary</span>
          </div>
          {conf != null && (
            <span className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-300 ring-1 ring-white/10">
              model confidence {conf}%
            </span>
          )}
        </div>
        <p className="mt-4 text-base leading-relaxed text-slate-200">{data.summary || '—'}</p>
        {data.disclaimer && (
          <p className="mt-4 border-t border-white/10 pt-4 text-xs text-amber-200/80">{data.disclaimer}</p>
        )}
      </motion.article>

      <motion.article
        custom={1}
        variants={card}
        initial="hidden"
        animate="show"
        className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 backdrop-blur-xl"
      >
        <div className="flex items-center gap-2 text-violet-300">
          <Stethoscope className="h-5 w-5" />
          <span className="font-display text-sm font-semibold uppercase tracking-wide">Key insights</span>
        </div>
        <ul className="mt-4 space-y-3">
          {insights.length === 0 && <li className="text-sm text-slate-500">No structured insights.</li>}
          {insights.map((t, i) => (
            <li key={i} className="flex gap-3 text-sm text-slate-200">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-violet-400" />
              {t}
            </li>
          ))}
        </ul>
      </motion.article>

      <motion.article
        custom={2}
        variants={card}
        initial="hidden"
        animate="show"
        className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 backdrop-blur-xl"
      >
        <div className="flex items-center gap-2 text-amber-300">
          <AlertTriangle className="h-5 w-5" />
          <span className="font-display text-sm font-semibold uppercase tracking-wide">Risk flags</span>
        </div>
        <ul className="mt-4 space-y-3">
          {risks.length === 0 && <li className="text-sm text-slate-500">No flags extracted.</li>}
          {risks.map((r, i) => (
            <li
              key={i}
              className="rounded-xl bg-amber-500/5 p-3 text-sm text-slate-200 ring-1 ring-amber-500/20"
            >
              <span className="font-medium text-amber-100">{r.label}</span>
              {r.severity && (
                <span className="ml-2 rounded-md bg-white/10 px-2 py-0.5 text-[10px] uppercase text-slate-300">
                  {r.severity}
                </span>
              )}
              {r.rationale && <p className="mt-1 text-slate-400">{r.rationale}</p>}
            </li>
          ))}
        </ul>
      </motion.article>

      <motion.article
        custom={3}
        variants={card}
        initial="hidden"
        animate="show"
        className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 backdrop-blur-xl"
      >
        <div className="flex items-center gap-2 text-rose-300">
          <Activity className="h-5 w-5" />
          <span className="font-display text-sm font-semibold uppercase tracking-wide">
            Abnormal / notable values
          </span>
        </div>
        <ul className="mt-4 max-h-64 space-y-2 overflow-y-auto pr-1">
          {abnormal.length === 0 && <li className="text-sm text-slate-500">None highlighted.</li>}
          {abnormal.map((a, i) => (
            <li
              key={i}
              className="flex flex-wrap items-baseline gap-2 rounded-lg bg-rose-500/5 px-3 py-2 text-sm ring-1 ring-rose-500/15"
            >
              <span className="font-medium text-rose-100">{a.test_name || 'Finding'}</span>
              {a.flag && (
                <span className="rounded bg-white/10 px-2 py-0.5 text-[10px] uppercase tracking-wide text-rose-200">
                  {a.flag}
                </span>
              )}
              <span className="text-slate-300">{a.value_or_finding}</span>
            </li>
          ))}
        </ul>
      </motion.article>

      <motion.article
        custom={4}
        variants={card}
        initial="hidden"
        animate="show"
        className="rounded-2xl border border-white/10 bg-white/[0.03] p-6 backdrop-blur-xl"
      >
        <div className="flex items-center gap-2 text-emerald-300">
          <Tags className="h-5 w-5" />
          <span className="font-display text-sm font-semibold uppercase tracking-wide">Medical keywords</span>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          {keywords.length === 0 && <span className="text-sm text-slate-500">—</span>}
          {keywords.map((k, i) => (
            <span
              key={i}
              className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs text-emerald-100 ring-1 ring-emerald-500/25"
            >
              {k}
            </span>
          ))}
        </div>
        {data.rag_chunks_used != null && (
          <p className="mt-4 text-[11px] text-slate-500">RAG chunks used in analysis: {data.rag_chunks_used}</p>
        )}
      </motion.article>
    </div>
  )
}
