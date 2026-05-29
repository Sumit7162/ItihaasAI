/**
 * ChatPage Component
 * Main chat interface with sidebar, message list, and input area
 * Resembles Claude/ChatGPT/Perplexity UI with streaming support
 */
import { useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Menu, Sparkles } from 'lucide-react';
import { useChat } from '../context/ChatContext';
import ChatSidebar from '../components/chat/ChatSidebar';
import ChatMessage from '../components/chat/ChatMessage';
import ChatInput from '../components/chat/ChatInput';
import TypingIndicator from '../components/chat/TypingIndicator';
import LoadingSkeleton from '../components/ui/LoadingSkeleton';
import { useChatUI } from '../hooks/useChat';

export default function ChatPage() {
  const { sessionId: routeSessionId } = useParams();
  const {
    messages,
    sessionId,
    isStreaming,
    isLoading,
    error,
    isConnected,
    sendMessage,
    stopStream,
    newChat,
    loadSession,
    sidebarOpen,
    setSidebarOpen,
  } = useChat();

  const { copiedIndex, messagesEndRef, copyToClipboard } = useChatUI(messages);

  // Load session from URL param
  useEffect(() => {
    if (routeSessionId) {
      loadSession(routeSessionId);
    }
  }, [routeSessionId]);

  return (
    <div className="flex h-screen bg-dark-950 overflow-hidden">
      {/* Sidebar */}
      <ChatSidebar
        isOpen={sidebarOpen}
        onToggle={() => setSidebarOpen(!sidebarOpen)}
      />

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Chat Header */}
        <header className="flex items-center justify-between px-4 py-3 border-b border-dark-800 bg-dark-900/50 backdrop-blur-xl">
          <div className="flex items-center gap-3">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="p-2 rounded-lg text-gray-400 hover:text-white hover:bg-dark-800 transition-colors"
              >
                <Menu className="w-5 h-5" />
              </button>
            )}
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <div>
                <h1 className="text-sm font-semibold text-gray-200">Indian History Assistant</h1>
                <p className="text-xs text-gray-500">Powered by Llama AI + RAG</p>
              </div>
            </div>
          </div>

          {/* Status Indicator */}
          <div className="flex items-center gap-2" title={isConnected ? "Connected to Backend" : "Disconnected from Backend"}>
            <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400 animate-pulse' : 'bg-red-500'}`} />
            <span className={`text-xs hidden sm:inline ${isConnected ? 'text-gray-500' : 'text-red-400'}`}>
              {isConnected ? 'Online' : 'Offline'}
            </span>
          </div>
        </header>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto scrollbar-thin">
          <div className="max-w-4xl mx-auto">
            {/* Empty State */}
            {messages.length === 0 && !isLoading && (
              <div className="flex flex-col items-center justify-center h-full min-h-[60vh] px-4">
                <motion.div
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ duration: 0.5 }}
                  className="text-center max-w-md"
                >
                  {/* Illustration */}
                  <div className="w-24 h-24 mx-auto mb-6 rounded-full bg-gradient-to-br from-primary-500/20 to-accent-500/20 flex items-center justify-center">
                    <Sparkles className="w-10 h-10 text-primary-400" />
                  </div>

                  <h2 className="text-xl font-semibold text-gray-300 mb-3">
                    Ask Me About Indian History
                  </h2>
                  <p className="text-sm text-gray-500 leading-relaxed mb-8">
                    I can help you explore Ancient India, the Mughal Empire, the Freedom Struggle,
                    and much more. Just type your question below!
                  </p>

                  {/* Example Questions */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {[
                      'Tell me about Ashoka the Great',
                      'What caused the decline of the Mughal Empire?',
                      'Explain the significance of the Dandi March',
                      'Describe the Gupta Empire golden age',
                      'Who was Chhatrapati Shivaji Maharaj?',
                      'What were the causes of the 1857 Rebellion?',
                    ].map((question) => (
                      <button
                        key={question}
                        onClick={() => sendMessage(question)}
                        className="text-left p-3 rounded-xl glass text-sm text-gray-400 hover:text-gray-200 hover:bg-dark-700/50 transition-all duration-200 border border-dark-700 hover:border-primary-500/20"
                      >
                        {question}
                      </button>
                    ))}
                  </div>
                </motion.div>
              </div>
            )}

            {/* Loading State */}
            {isLoading && messages.length === 0 && (
              <div className="px-4 py-8">
                <LoadingSkeleton type="chat-message" count={3} />
              </div>
            )}

            {/* Messages */}
            <AnimatePresence>
              {messages.map((message, index) => (
                message.content || message.role === 'user' ? (
                  <ChatMessage
                    key={index}
                    message={message}
                    index={index}
                    onCopy={copyToClipboard}
                    copiedIndex={copiedIndex}
                  />
                ) : null
              ))}
            </AnimatePresence>

            {/* Typing Indicator */}
            <AnimatePresence>
              {isStreaming && (
                <TypingIndicator />
              )}
            </AnimatePresence>

            {/* Error Message */}
            <AnimatePresence>
              {error && (
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0 }}
                  className="flex items-center gap-2 px-4 py-3 mx-4 my-2 rounded-xl bg-red-500/10 border border-red-500/20"
                >
                  <span className="text-sm text-red-400">{error}</span>
                </motion.div>
              )}
            </AnimatePresence>

            {/* Scroll Anchor */}
            <div ref={messagesEndRef} className="h-4" />
          </div>
        </div>

        {/* Input Area */}
        <ChatInput
          onSend={sendMessage}
          onNewChat={newChat}
          isStreaming={isStreaming}
          onStop={stopStream}
        />
      </div>
    </div>
  );
}
