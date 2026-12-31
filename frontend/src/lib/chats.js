import { useCallback, useEffect, useRef, useState } from 'react'
import { ask, explainError } from './api'

const KEY = 'ithaas-chats'
const MAX_CHATS = 50

function load() {
  try {
    const chats = JSON.parse(localStorage.getItem(KEY))
    return Array.isArray(chats) ? chats : []
  } catch {
    return []
  }
}

/** Chats live in this browser only. */
export function useChats() {
  const [chats, setChats] = useState(load)
  const [streamingId, setStreamingId] = useState(null)
  const controller = useRef(null)

  useEffect(() => {
    if (streamingId) return // save once the answer is finished, not on every word
    try {
      localStorage.setItem(KEY, JSON.stringify(chats.slice(0, MAX_CHATS)))
    } catch {
      /* storage full or blocked: the chat still works */
    }
  }, [chats, streamingId])

  useEffect(() => () => controller.current?.abort(), [])

  const update = useCallback((id, change) => {
    setChats((all) => all.map((c) => (c.id === id ? change(c) : c)))
  }, [])

  const run = useCallback(async (id, question, earlier) => {
    const abort = new AbortController()
    controller.current = abort
    setStreamingId(id)
    const setAnswer = (fields) =>
      update(id, (c) => ({ ...c, messages: [...c.messages.slice(0, -1), { ...c.messages.at(-1), ...fields }] }))
    try {
      await ask({
        message: question,
        history: earlier.filter((m) => m.content && !m.error).map(({ role, content }) => ({ role, content })),
        signal: abort.signal,
        onUpdate: ({ answer, sources, kind }) => setAnswer({ content: answer, sources, kind }),
      })
    } catch (error) {
      if (!abort.signal.aborted) {
        console.error(error)
        setAnswer({ error: explainError(error) })
      }
    } finally {
      if (abort.signal.aborted) setAnswer({ stopped: true })
      if (controller.current === abort) {
        controller.current = null
        setStreamingId(null)
      }
    }
  }, [update])

  const blank = { role: 'assistant', content: '', sources: [] }

  /** Send a question. Starts a new chat when id is empty. Returns the chat id. */
  const send = useCallback((id, text) => {
    const question = text.trim()
    if (!question || controller.current) return id
    const chat = chats.find((c) => c.id === id)
    const earlier = chat?.messages ?? []
    const messages = [...earlier, { role: 'user', content: question }, blank]
    const next = { id: chat?.id ?? crypto.randomUUID(), title: chat?.title ?? question.slice(0, 60), updated: Date.now(), messages }
    setChats((all) => [next, ...all.filter((c) => c.id !== next.id)])
    run(next.id, question, earlier)
    return next.id
  }, [chats, run])

  /** Answer the last question again. */
  const retry = useCallback((id) => {
    const chat = chats.find((c) => c.id === id)
    if (!chat || controller.current) return
    const question = chat.messages.at(-2)
    update(id, (c) => ({ ...c, messages: [...c.messages.slice(0, -1), blank] }))
    run(id, question.content, chat.messages.slice(0, -2))
  }, [chats, run, update])

  const stop = useCallback(() => controller.current?.abort(), [])

  const remove = useCallback((id) => {
    if (id === streamingId) controller.current?.abort()
    setChats((all) => all.filter((c) => c.id !== id))
  }, [streamingId])

  return { chats, streamingId, send, retry, stop, remove }
}
