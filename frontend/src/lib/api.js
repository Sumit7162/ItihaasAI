import { SPACE } from './config'

let connection = null

/** Connect to the Hugging Face Space once. A sleeping Space wakes up here. */
export function connect(onStatus) {
  connection ??= import('@gradio/client')
    .then(({ Client }) => Client.connect(SPACE, { events: ['data', 'status'], status_callback: onStatus }))
    .catch((error) => {
      connection = null // so the next attempt can try again
      throw error
    })
  return connection
}

/** Ask a question. Calls onUpdate({ answer, sources }) with the full answer so far. */
export async function ask({ message, history, signal, onUpdate }) {
  const app = await connect()
  if (signal.aborted) return
  const job = app.submit('/ask', { message, history })
  const stop = () => job.cancel()
  signal.addEventListener('abort', stop)
  try {
    for await (const event of job) {
      if (signal.aborted) return
      if (event.type === 'data' && event.data?.[0]) onUpdate(event.data[0])
      if (event.type === 'status' && event.stage === 'error') throw new Error(event.message || '')
      if (event.type === 'status' && event.stage === 'complete') return
    }
  } finally {
    signal.removeEventListener('abort', stop)
  }
}

export function explainError(error) {
  const text = String(error?.message || '')
  if (/quota/i.test(text)) return "You've used today's free GPU time. Please try again later."
  if (/queue|busy|no gpu/i.test(text)) return 'The model is busy right now. Please try again in a minute.'
  return "Couldn't get an answer. The model may still be waking up, so please try again in a minute."
}
