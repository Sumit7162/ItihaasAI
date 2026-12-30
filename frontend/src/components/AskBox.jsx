import { useEffect, useRef, useState } from 'react'
import { ArrowUp, Square } from 'lucide-react'

const MAX = 1000

export default function AskBox({ onSend, onStop, streaming = false, autoFocus = false, placeholder = 'Ask about Indian history' }) {
  const [text, setText] = useState('')
  const box = useRef(null)

  useEffect(() => {
    box.current.style.height = 'auto'
    box.current.style.height = `${Math.min(box.current.scrollHeight, 180)}px`
  }, [text])

  function submit(e) {
    e?.preventDefault()
    if (streaming || !text.trim()) return
    onSend(text)
    setText('')
  }

  return (
    <form onSubmit={submit} className="flex items-end gap-2 rounded-2xl border border-line bg-panel p-2 pl-4 transition-colors focus-within:border-saffron">
      <textarea
        ref={box}
        rows={1}
        value={text}
        maxLength={MAX}
        autoFocus={autoFocus}
        aria-label="Your question"
        placeholder={placeholder}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) submit(e)
        }}
        className="max-h-44 flex-1 resize-none bg-transparent py-2 text-base text-paper outline-none placeholder:text-muted"
      />
      {streaming ? (
        <button type="button" onClick={onStop} aria-label="Stop" className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-line text-paper hover:border-saffron">
          <Square className="h-4 w-4 fill-current" />
        </button>
      ) : (
        <button type="submit" disabled={!text.trim()} aria-label="Send" className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-saffron text-ink transition-opacity hover:opacity-90 disabled:opacity-30">
          <ArrowUp className="h-5 w-5" />
        </button>
      )}
    </form>
  )
}
