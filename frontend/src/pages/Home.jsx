import { useNavigate } from 'react-router-dom'
import AskBox from '../components/AskBox'
import Logo, { Wheel } from '../components/Logo'
import { ERAS, LINKS } from '../lib/config'

export default function Home() {
  const navigate = useNavigate()
  const start = (question) => navigate('/chat', { state: { question } })
  const link = 'text-muted hover:text-paper'

  return (
    <div className="relative min-h-dvh overflow-hidden bg-ink text-paper">
      <Wheel className="wheel pointer-events-none absolute -right-48 -top-40 h-[42rem] w-[42rem] text-saffron opacity-[0.09] md:-right-24" />

      <header className="relative mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
        <Logo />
        <nav className="flex gap-5">
          <a href={LINKS.model} target="_blank" rel="noopener noreferrer" className={link}>Model</a>
          <a href={LINKS.github} target="_blank" rel="noopener noreferrer" className={link}>GitHub</a>
        </nav>
      </header>

      <main className="relative mx-auto max-w-6xl px-5">
        <section className="max-w-3xl pb-16 pt-16 md:pb-24 md:pt-28">
          <h1 className="font-display text-5xl leading-[1.05] [text-wrap:balance] sm:text-6xl md:text-7xl">
            Five thousand years, <span className="text-saffron">one question</span> at a time.
          </h1>
          <p className="mt-6 max-w-xl text-lg text-muted">
            Ask about Indian history, from the Indus Valley to Independence. Answers come with the passages they were written from.
          </p>
          <div className="mt-9 max-w-2xl">
            <AskBox onSend={start} placeholder="Who was Rani Lakshmibai?" />
          </div>
        </section>

        <section aria-labelledby="eras" className="pb-20">
          <h2 id="eras" className="font-display text-3xl">Start from an era</h2>
          <ol className="mt-8 grid border-l border-line sm:grid-cols-2 sm:border-l-0 lg:grid-cols-3">
            {ERAS.map((era) => (
              <li key={era.name} className="sm:border-t sm:border-line">
                <button onClick={() => start(era.question)} className="group flex h-full w-full flex-col px-5 py-5 text-left transition-colors hover:bg-panel sm:px-4">
                  <span className="flex items-baseline justify-between gap-3">
                    <span className="font-display text-xl group-hover:text-saffron">{era.name}</span>
                    <span className="shrink-0 tabular-nums text-muted">{era.years}</span>
                  </span>
                  <span className="mt-1.5 block text-muted">{era.question}</span>
                </button>
              </li>
            ))}
          </ol>
        </section>
      </main>

      <footer className="relative border-t border-line">
        <p className="mx-auto max-w-6xl px-5 py-6 text-sm text-muted">
          A Llama 3.2 3B model tuned on Indian history, searching about 490 Wikipedia articles (CC BY-SA 4.0). It can make mistakes, so check the sources. Built with Llama.
        </p>
      </footer>
    </div>
  )
}
