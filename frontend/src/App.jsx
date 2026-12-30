import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import Home from './pages/Home'

const Chat = lazy(() => import('./pages/Chat'))

export default function App() {
  return (
    <Suspense fallback={<div className="min-h-dvh bg-ink" />}>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/chat/:id?" element={<Chat />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  )
}
