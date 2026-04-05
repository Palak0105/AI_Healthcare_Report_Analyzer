import { useCallback } from 'react'
import { useDropzone } from 'react-dropzone'
import { motion } from 'framer-motion'
import { FileText, Upload } from 'lucide-react'

type Props = {
  onFile: (file: File) => void
  disabled?: boolean
  busy?: boolean
}

export function UploadZone({ onFile, disabled, busy }: Props) {
  const onDrop = useCallback(
    (accepted: File[]) => {
      const f = accepted[0]
      if (f) onFile(f)
    },
    [onFile],
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    maxFiles: 1,
    disabled: disabled || busy,
    accept: {
      'application/pdf': ['.pdf'],
      'image/*': ['.png', '.jpg', '.jpeg', '.webp', '.tif', '.tiff'],
    },
  })

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      className="relative"
    >
      <div
        {...getRootProps()}
        className={[
          'group cursor-pointer rounded-2xl border-2 border-dashed p-10 text-center transition-all duration-300',
          isDragActive
            ? 'border-cyan-400/80 bg-cyan-500/10 shadow-[0_0_40px_-10px_rgba(34,211,238,0.5)]'
            : 'border-white/15 bg-white/[0.03] hover:border-cyan-500/40 hover:bg-white/[0.06]',
          disabled || busy ? 'pointer-events-none opacity-50' : '',
        ].join(' ')}
      >
        <input {...getInputProps()} />
        <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-violet-500 shadow-lg shadow-cyan-500/25">
          {busy ? (
            <span className="h-6 w-6 animate-spin rounded-full border-2 border-white/30 border-t-white" />
          ) : (
            <Upload className="h-7 w-7 text-slate-950" strokeWidth={2.2} />
          )}
        </div>
        <p className="mt-4 font-display text-lg font-semibold text-white">
          {busy ? 'Processing document…' : isDragActive ? 'Drop to upload' : 'Drag & drop your report'}
        </p>
        <p className="mt-1 text-sm text-slate-400">
          PDF or image (PNG, JPG, TIFF) — OCR runs automatically for scans
        </p>
        <div className="mt-6 inline-flex items-center gap-2 rounded-full bg-white/5 px-4 py-2 text-xs text-slate-400 ring-1 ring-white/10">
          <FileText className="h-3.5 w-3.5 text-cyan-300" />
          Max 25 MB · Encrypted in transit recommended (HTTPS in prod)
        </div>
      </div>
    </motion.div>
  )
}
