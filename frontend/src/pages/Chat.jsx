import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router-dom'
import { Download, Menu } from 'lucide-react'
import AskBox from '../components/AskBox'
import Message from '../components/Message'
import Sidebar from '../components/Sidebar'
import { connect } from '../lib/api'
import { useChats } from '../lib/chats'
import { ERAS } from '../lib/config'

const STATUS = {
  connecting: ['Waking the model', 'bg-saffron animate-pulse'],
  ready: ['Ready', 'bg-leaf'],
  offline: ['Model offline', 'bg-brick'],
}

function download(chat) {
  const text = chat.messages.map((m) => {
    if (m.role === 'user') return `## ${m.content}`
    const sources = (m.sources ?? []).map((s) => `- ${s.source}${s.url ? `: ${s.url}` : ''}`).join('\n')
    return m.content + (sources ? `\n\nSources:\n${sources}` : '')
  }).join('\n\n')
  const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }))
  Object.assign(document.createElement('a'), { href: url, download: 'ithaas-chat.md' }).click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export default function Chat() {
  const { id } = useParams()
  const { state } = useLocation()
  const navigate = useNavigate()
  const { chats, streamingId, send, retry, stop, remove } = useChats()
  const [menu, setMenu] = useState(false)
  const [status, setStatus] = useState('connecting')
  const scroller = useRef(null)
  const pinned = useRef(true) // follow the answer unless the reader scrolls up
  const asked = useRef(false)
  const chat = chats.find((c) => c.id === id)
  const streaming = Boolean(chat) && streamingId === chat.id

  const check = useCallback(() => {
    connect().then(() => setStatus('ready'), () => setStatus('offline'))
  }, [])
  useEffect(check, [check])

  const submit = useCallback((text) => {
    pinned.current = true
    check()
    const next = send(id, text)
    if (next && next !== id) navigate(`/chat/${next}`, { replace: true, state: null })
  }, [check, id, navigate, send])

  // A question typed on the home page
  useEffect(() => {
    if (state?.question && !asked.current) {
      asked.current = true
      submit(state.question)
    }
  }, [state, submit])

  useEffect(() => {
    pinned.current = true
  }, [id])

  useEffect(() => {
    if (pinned.current) scroller.current.scrollTop = scroller.current.scrollHeight
  }, [chat])

  const [label, dot] = STATUS[status]
  return (
    <div className="flex h-dvh bg-ink text-paper">
      <Sidebar
        chats={chats}
        activeId={id}
        open={menu}
        onClose={() => setMenu(false)}
        onRemove={(gone) => {
          remove(gone)
          if (gone === id) navigate('/chat')
        }}
      />
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center gap-3 border-b border-line px-4">
          <button onClick={() => setMenu(true)} aria-label="Open menu" className="-ml-2 p-2 text-muted hover:text-paper md:hidden"><Menu className="h-5 w-5" /></button>
          <h1 className="min-w-0 flex-1 truncate">{chat?.title ?? 'New chat'}</h1>
          {chat && !streaming && (
            <button onClick={() => download(chat)} aria-label="Download chat" title="Download chat" className="p-2 text-muted hover:text-paper"><Download className="h-5 w-5" /></button>
          )}
          <span role="status" className="flex shrink-0 items-center gap-2 text-sm text-muted"><span className={`h-2 w-2 rounded-full ${dot}`} />{label}</span>
        </header>

        <main
          ref={scroller}
          onScroll={(e) => {
            const el = e.currentTarget
            pinned.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80
          }}
          className="flex-1 overflow-y-auto"
        >
          <div className="mx-auto max-w-3xl px-4 py-8">
            {chat ? (
              <div className="space-y-8">
                {chat.messages.map((m, i) => {
                  const last = i === chat.messages.length - 1
                  return <Message key={i} message={m} isLast={last} streaming={last && streaming} onRetry={last ? () => retry(chat.id) : undefined} />
                })}
              </div>
            ) : (
              <div className="pt-[8vh]">
                <h2 className="font-display text-4xl">What would you like to know?</h2>
                <ul className="mt-8 divide-y divide-line border-y border-line">
                  {[ERAS[1], ERAS[5], ERAS[7], ERAS[9]].map((era) => (
                    <li key={era.name}>
                      <button onClick={() => submit(era.question)} className="w-full py-4 text-left text-lg text-muted hover:text-saffron">{era.question}</button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </main>

        <div className="mx-auto w-full max-w-3xl px-4 pb-4">
          <AskBox autoFocus onSend={submit} onStop={stop} streaming={Boolean(streamingId)} placeholder={chat ? 'Ask a follow-up' : undefined} />
          <p className="mt-2 text-center text-sm text-muted">Answers can be wrong. Check the passages.</p>
        </div>
      </div>
    </div>
  )
}
