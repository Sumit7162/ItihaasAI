import { Link } from 'react-router-dom'

/** A 24-spoke wheel, after the Ashoka Chakra. */
export function Wheel({ className = '' }) {
  return (
    <svg viewBox="0 0 100 100" fill="none" stroke="currentColor" aria-hidden="true" className={className}>
      <circle cx="50" cy="50" r="45" strokeWidth="5" />
      <circle cx="50" cy="50" r="7" fill="currentColor" stroke="none" />
      {Array.from({ length: 24 }, (_, i) => (
        <line key={i} x1="50" y1="43" x2="50" y2="7" strokeWidth="1.6" transform={`rotate(${i * 15} 50 50)`} />
      ))}
    </svg>
  )
}

export default function Logo() {
  return (
    <Link to="/" className="flex items-center gap-2.5 text-paper">
      <Wheel className="h-7 w-7 text-saffron" />
      <span className="font-display text-xl">IthaasAI</span>
    </Link>
  )
}
