import { Routes, Route } from 'react-router-dom'
import { ChatProvider } from './context/ChatContext'
import LandingPage from './pages/LandingPage'
import ChatPage from './pages/ChatPage'

export default function App() {
  return (
    <ChatProvider>
      <div className="min-h-screen bg-dark-950 text-white">
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/chat/:sessionId" element={<ChatPage />} />
        </Routes>
      </div>
    </ChatProvider>
  )
}
