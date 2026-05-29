/**
 * ChatSidebar Component
 * Slide-out sidebar with chat history and session management
 */
import { motion, AnimatePresence } from 'framer-motion';
import { MessageSquare, Plus, Trash2, LogOut, Clock, ChevronLeft, History } from 'lucide-react';
import { clsx } from 'clsx';
import { useChat } from '../../context/ChatContext';

export default function ChatSidebar({ isOpen, onToggle }) {
  const {
    sessions,
    sessionId,
    newChat,
    loadSession,
    deleteSession,
    isLoading,
  } = useChat();

  const formatDate = (timestamp) => {
    const date = new Date(timestamp * 1000);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));

    if (days === 0) return 'Today';
    if (days === 1) return 'Yesterday';
    if (days < 7) return `${days} days ago`;
    return date.toLocaleDateString('en-IN', { day: 'numeric', month: 'short' });
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <motion.aside
          initial={{ x: -320, opacity: 0 }}
          animate={{ x: 0, opacity: 1 }}
          exit={{ x: -320, opacity: 0 }}
          transition={{ type: 'spring', damping: 25, stiffness: 200 }}
          className="fixed left-0 top-0 h-full w-72 z-40 flex flex-col bg-dark-900/95 backdrop-blur-xl border-r border-dark-800"
        >
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-dark-800">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center">
                <History className="w-4 h-4 text-white" />
              </div>
              <span className="text-sm font-semibold text-gray-200">Chat History</span>
            </div>
            <button
              onClick={onToggle}
              className="p-1.5 rounded-lg text-gray-500 hover:text-gray-300 hover:bg-dark-800 transition-colors"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          </div>

          {/* New Chat Button */}
          <div className="p-3">
            <button
              onClick={newChat}
              className={clsx(
                'w-full flex items-center gap-2 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200',
                'bg-gradient-to-r from-primary-500/10 to-accent-500/10 text-primary-300',
                'border border-primary-500/20 hover:border-primary-500/40',
                'hover:shadow-lg hover:shadow-primary-500/5'
              )}
            >
              <Plus className="w-4 h-4" />
              New Chat
            </button>
          </div>

          {/* Sessions List */}
          <div className="flex-1 overflow-y-auto px-3 pb-3 scrollbar-thin">
            {isLoading ? (
              <div className="space-y-2 mt-2">
                {[1, 2, 3, 4].map((i) => (
                  <div key={i} className="h-14 rounded-xl bg-dark-800/50 animate-pulse" />
                ))}
              </div>
            ) : sessions.length === 0 ? (
              <div className="flex flex-col items-center justify-center h-full text-center px-4">
                <MessageSquare className="w-8 h-8 text-dark-600 mb-2" />
                <p className="text-sm text-gray-600">No chat history yet</p>
                <p className="text-xs text-gray-700 mt-1">Start a new conversation</p>
              </div>
            ) : (
              <div className="space-y-1">
                {sessions.map((session) => (
                  <motion.button
                    key={session.session_id}
                    initial={{ opacity: 0, x: -20 }}
                    animate={{ opacity: 1, x: 0 }}
                    onClick={() => loadSession(session.session_id)}
                    className={clsx(
                      'w-full text-left p-3 rounded-xl transition-all duration-200 group',
                      session.session_id === sessionId
                        ? 'bg-primary-500/10 border border-primary-500/20'
                        : 'hover:bg-dark-800/50 border border-transparent'
                    )}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <p className={clsx(
                          'text-sm truncate',
                          session.session_id === sessionId ? 'text-primary-200' : 'text-gray-300'
                        )}>
                          {session.title || 'New Chat'}
                        </p>
                        <div className="flex items-center gap-1.5 mt-1">
                          <Clock className="w-3 h-3 text-gray-600" />
                          <span className="text-xs text-gray-600">
                            {formatDate(session.last_active)}
                          </span>
                          <span className="text-xs text-gray-700">
                            · {session.message_count} messages
                          </span>
                        </div>
                      </div>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          deleteSession(session.session_id);
                        }}
                        className="p-1.5 rounded-lg text-gray-600 opacity-0 group-hover:opacity-100 hover:text-red-400 hover:bg-red-500/10 transition-all duration-200 flex-shrink-0"
                        title="Delete chat"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </motion.button>
                ))}
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="p-3 border-t border-dark-800">
            <div className="flex items-center gap-2 px-3 py-2">
              <div className="w-2 h-2 rounded-full bg-green-400 animate-pulse" />
              <span className="text-xs text-gray-500">System Active</span>
            </div>
          </div>
        </motion.aside>
      )}
    </AnimatePresence>
  );
}
