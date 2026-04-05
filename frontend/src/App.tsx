import { useState } from 'react'
import { motion } from 'framer-motion'
import { Sparkles } from 'lucide-react'
import { analyzeReport, uploadReport, type AnalyzeResponse, type UploadResponse } from './api'
import { AnalysisCards } from './components/AnalysisCards'
import { ChatPanel } from './components/ChatPanel'
import { UploadZone } from './components/UploadZone'

export default function App() {
  const [upload, setUpload] = useState<UploadResponse | null>(null)
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null)
  const [uploadBusy, setUploadBusy] = useState(false)
  const [analyzeBusy, setAnalyzeBusy] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  async function onFile(file: File) {
    setErr(null)
    setAnalysis(null)
    setUploadBusy(true)
    try {
      const res = await uploadReport(file)
      setUpload(res)
    } catch (e) {
      setUpload(null)
      setErr(e instanceof Error ? e.message : 'Upload failed')
    } finally {
      setUploadBusy(false)
    }
  }

  async function runAnalyze() {
    if (!upload) return
    setErr(null)
    setAnalyzeBusy(true)
    try {
      const res = await analyzeReport(upload.report_id)
      setAnalysis(res)
    } catch (e) {
      setErr(e instanceof Error ? e.message : 'Analysis failed')
    } finally {
      setAnalyzeBusy(false)
    }
  }

  return (
    <div className="relative min-h-dvh overflow-x-hidden bg-slate-950 text-slate-100">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_80%_50%_at_50%_-20%,rgba(34,211,238,0.18),transparent)]" />
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_60%_40%_at_100%_50%,rgba(139,92,246,0.12),transparent)]" />

      <header className="relative z-10 border-b border-white/5 bg-slate-950/80 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-5 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-violet-600 shadow-lg shadow-cyan-500/30">
              <Sparkles className="h-5 w-5 text-slate-950" />
            </div>
            <div>
              <h1 className="font-display text-lg font-bold tracking-tight text-white sm:text-xl">
                Clinical Lens
              </h1>
              <p className="text-xs text-slate-500">AI healthcare report analyzer · RAG + OCR</p>
            </div>
          </div>
          <span className="hidden rounded-full bg-white/5 px-3 py-1 text-[11px] text-slate-400 ring-1 ring-white/10 sm:inline">
            Not a medical device · Educational use
          </span>
        </div>
      </header>

      <main className="relative z-10 mx-auto max-w-6xl px-4 py-10 sm:px-6">
        {err && (
          <motion.div
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-100"
          >
            {err}
          </motion.div>
        )}

        <div className="grid gap-10 lg:grid-cols-5">
          <div className="space-y-6 lg:col-span-2">
            <UploadZone onFile={onFile} busy={uploadBusy} />

            {upload && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-2xl border border-white/10 bg-white/[0.04] p-5 backdrop-blur-xl"
              >
                <p className="font-display text-sm font-semibold text-white">Uploaded</p>
                <p className="mt-1 truncate text-sm text-cyan-200/90">{upload.filename}</p>
                <p className="mt-1 text-xs text-slate-500">{upload.char_count.toLocaleString()} characters</p>
                <button
                  type="button"
                  disabled={analyzeBusy}
                  onClick={() => void runAnalyze()}
                  className="mt-4 w-full rounded-xl bg-gradient-to-r from-cyan-500 to-violet-500 py-3 text-sm font-semibold text-slate-950 shadow-lg shadow-cyan-500/25 transition hover:opacity-95 disabled:opacity-50"
                >
                  {analyzeBusy ? 'Running AI pipeline…' : 'Run analysis'}
                </button>
              </motion.div>
            )}

            <div className="lg:sticky lg:top-24">
              <ChatPanel reportId={upload?.report_id ?? null} />
            </div>
          </div>

          <div className="space-y-6 lg:col-span-3">
            {upload?.preview && !analysis && (
              <motion.section
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="rounded-2xl border border-white/10 bg-slate-900/40 p-6 backdrop-blur-xl"
              >
                <h2 className="font-display text-sm font-semibold uppercase tracking-wide text-slate-400">
                  Text preview
                </h2>
                <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-xl bg-black/40 p-4 text-left text-xs leading-relaxed text-slate-400 ring-1 ring-white/5">
                  {upload.preview}
                </pre>
              </motion.section>
            )}

            {analysis && <AnalysisCards data={analysis} />}

            {!upload && (
              <p className="text-center text-sm text-slate-500 lg:pt-16">
                Upload a lab or imaging report to generate summaries, structured insights, and chat.
              </p>
            )}
          </div>
        </div>
      </main>

      <footer className="relative z-10 border-t border-white/5 py-8 text-center text-xs text-slate-600">
        Stack: Flask · LangChain · Groq · FAISS · Tesseract · React · Tailwind
      </footer>
    </div>
  )
}
