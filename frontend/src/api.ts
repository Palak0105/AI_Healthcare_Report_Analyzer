const base = import.meta.env.VITE_API_URL || ''

function authHeaders(json = false): HeadersInit {
  const h: Record<string, string> = {}
  if (json) h['Content-Type'] = 'application/json'
  const key = import.meta.env.VITE_API_KEY as string | undefined
  if (key) h['X-API-Key'] = key
  return h
}

export type UploadResponse = {
  report_id: string
  filename: string
  char_count: number
  preview: string
}

export type AbnormalValue = {
  test_name?: string
  value_or_finding?: string
  context?: string
  flag?: string
}

export type RiskFlag = {
  label: string
  severity?: string
  rationale?: string
}

export type AnalyzeResponse = {
  summary?: string
  key_insights?: string[]
  risk_flags?: RiskFlag[]
  abnormal_values?: AbnormalValue[]
  medical_keywords?: string[]
  confidence?: number
  disclaimer?: string
  rag_chunks_used?: number
  report_id?: string
  raw?: string
}

export type AskResponse = {
  report_id: string
  answer: string
  citations?: { chunk_index?: number; score?: number }[]
  retrieval_confidence_hint?: number
}

async function parseJson<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const err = (data as { error?: string; detail?: string }).error || res.statusText
    const detail = (data as { detail?: string }).detail
    throw new Error(detail ? `${err}: ${detail}` : err)
  }
  return data as T
}

export async function uploadReport(file: File): Promise<UploadResponse> {
  const fd = new FormData()
  fd.append('file', file)
  const res = await fetch(`${base}/upload`, { method: 'POST', headers: authHeaders(false), body: fd })
  return parseJson<UploadResponse>(res)
}

export async function analyzeReport(reportId: string): Promise<AnalyzeResponse> {
  const res = await fetch(`${base}/analyze`, {
    method: 'POST',
    headers: authHeaders(true),
    body: JSON.stringify({ report_id: reportId }),
  })
  return parseJson<AnalyzeResponse>(res)
}

export async function askReport(reportId: string, message: string): Promise<AskResponse> {
  const res = await fetch(`${base}/ask`, {
    method: 'POST',
    headers: authHeaders(true),
    body: JSON.stringify({ report_id: reportId, message }),
  })
  return parseJson<AskResponse>(res)
}
