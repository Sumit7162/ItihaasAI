import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Plus, Search, Trash2, X } from 'lucide-react'
import Logo from './Logo'

function group(time) {
  const days = Math.floor((new Date().setHours(0, 0, 0, 0) - new Date(time).setHours(0, 0, 0, 0)) / 864e5)
  if (days <= 0) return 'Today'
  if (days === 1) return 'Yesterday'
  return days < 7 ? 'This week' : 'Older'
}

export default function Sidebar({ chats, activeId, open, onClose, onRemove }) {
  const [query, setQuery] = useState('')
  const q = query.trim().toLowerCase()
  const shown = q ? chats.filter((c) => c.messages.some((m) => m.content.toLowerCase().includes(q))) : chats
  const groups = {}
  for (const chat of shown) (groups[group(chat.updated)] ??= []).push(chat)

  return (
    <>
      {open && <button aria-label="Close menu" onClick={onClose} className="fixed inset-0 z-30 bg-black/60 md:hidden" />}
      <aside className={`fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-line bg-deep transition-[transform,visibility] md:visible md:static md:translate-x-0 ${open ? 'visible translate-x-0' : 'invisible -translate-x-full'}`}>
        <div className="flex items-center justify-between p-4">
          <Logo />
          <button onClick={onClose} aria-label="Close menu" className="p-2 text-muted hover:text-paper md:hidden"><X className="h-5 w-5" /></button>
        </div>
        <div className="space-y-2 px-3">
          <Link to="/chat" onClick={onClose} className="flex items-center gap-2 rounded-xl border border-line px-3 py-2.5 text-paper hover:border-saffron">
            <Plus className="h-4 w-4" /> New chat
          </Link>
          {chats.length > 0 && (
            <label className="flex items-center gap-2 rounded-xl px-3 py-2 text-muted focus-within:bg-panel">
              <Search className="h-4 w-4 shrink-0" />
              <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search chats" aria-label="Search chats" className="w-full bg-transparent text-paper outline-none placeholder:text-muted" />
            </label>
          )}
        </div>
        <nav aria-label="Chats" className="flex-1 overflow-y-auto p-3">
          {Object.entries(groups).map(([label, items]) => (
            <section key={label} className="mb-4">
              <h2 className="px-3 pb-1 text-sm text-muted">{label}</h2>
              {items.map((c) => (
                <div key={c.id} className={`group flex items-center rounded-lg ${c.id === activeId ? 'bg-raised' : 'hover:bg-panel'}`}>
                  <Link to={`/chat/${c.id}`} onClick={onClose} aria-current={c.id === activeId ? 'page' : undefined} className="min-w-0 flex-1 truncate px-3 py-2 text-paper">{c.title}</Link>
                  <button onClick={() => onRemove(c.id)} aria-label={`Delete ${c.title}`} className="p-2 text-muted hover:text-brick focus:opacity-100 md:opacity-0 md:group-hover:opacity-100">
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </section>
          ))}
          {q && shown.length === 0 && <p className="px-3 text-muted">No chats match.</p>}
        </nav>
        <p className="border-t border-line p-4 text-sm text-muted">Chats are saved in this browser only.</p>
      </aside>
    </>
  )
}
