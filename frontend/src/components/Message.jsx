import { memo, useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { BookOpen, Check, Copy, RotateCcw } from 'lucide-react'

function Sources({ sources }) {
  return (
    <div className="mt-5">
      <h3 className="mb-2 flex items-center gap-2 text-sm text-muted">
        <BookOpen className="h-4 w-4" /> Passages used
      </h3>
      <ul className="grid gap-2 sm:grid-cols-2">
        {sources.map((s) => {
          const body = (
            <>
              <span className="block truncate font-medium text-paper">{s.source}</span>
              <span className="block truncate text-sm text-muted">{s.section}{s.url && ' · Wikipedia'}</span>
            </>
          )
          const box = 'block rounded-xl border border-line bg-panel px-3 py-2'
          return (
            <li key={s.source} className="min-w-0">
              {s.url?.startsWith('https://') ? (
                <a href={s.url} target="_blank" rel="noopener noreferrer" className={`${box} transition-colors hover:border-saffron`}>{body}</a>
              ) : (
                <div className={box}>{body}</div>
              )}
            </li>
          )
        })}
      </ul>
    </div>
  )
}

function Waiting() {
  const [seconds, setSeconds] = useState(0)
  useEffect(() => {
    const timer = setInterval(() => setSeconds((s) => s + 1), 1000)
    return () => clearInterval(timer)
  }, [])

  return (
    <p role="status" className="flex items-center gap-3 text-muted">
      <span className="h-2 w-2 animate-pulse rounded-full bg-saffron" />
      {seconds < 15 ? 'Searching the library' : `Waiting for a free GPU. This can take a few minutes when it's busy (${seconds}s).`}
    </p>
  )
}

function Message({ message, streaming, isLast, onRetry }) {
  const [copied, setCopied] = useState(false)

  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <p className="max-w-[85%] whitespace-pre-wrap break-words rounded-2xl rounded-br-md bg-raised px-4 py-3 text-paper">{message.content}</p>
      </div>
    )
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(message.content)
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      /* clipboard blocked by the browser */
    }
  }

  const action = 'flex items-center gap-1.5 rounded-lg px-2 py-1.5 text-sm text-muted hover:bg-panel hover:text-paper'
  return (
    <div>
      {message.content ? (
        <div className={`answer ${streaming ? 'answer-live' : ''}`}>
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>
      ) : (
        streaming && <Waiting />
      )}
      {message.error && <p role="alert" className="mt-3 rounded-xl border border-brick bg-brick/10 px-4 py-3 text-paper">{message.error}</p>}
      {message.stopped && !message.content && <p className="text-muted">Stopped.</p>}
      {!streaming && message.content && message.sources?.length > 0 && <Sources sources={message.sources} />}
      {!streaming && message.content && !message.stopped && message.kind === 'general' && (
        <p className="mt-4 text-sm text-muted">Not from the library: this is the model's own knowledge and has not been checked.</p>
      )}
      {!streaming && (
        <div className="-ml-2 mt-3 flex gap-1">
          {message.content && (
            <button onClick={copy} className={action}>
              {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} {copied ? 'Copied' : 'Copy'}
            </button>
          )}
          {isLast && (
            <button onClick={onRetry} className={action}>
              <RotateCcw className="h-4 w-4" /> Try again
            </button>
          )}
        </div>
      )}
    </div>
  )
}

export default memo(Message)
