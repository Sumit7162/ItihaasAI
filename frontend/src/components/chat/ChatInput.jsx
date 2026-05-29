/**
 * ChatInput Component
 * Message input field with send button, auto-resize, and keyboard shortcuts
 */
import { useState, useRef, useCallback, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Send, Plus, Sparkles, StopCircle } from 'lucide-react';
import { clsx } from 'clsx';

export default function ChatInput({ onSend, onNewChat, isStreaming, onStop }) {
  const [input, setInput] = useState('');
  const textareaRef = useRef(null);

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
    }
  }, [input]);

  // Focus input on mount
  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  const handleSubmit = useCallback((e) => {
    e?.preventDefault();
    if (!input.trim() || isStreaming) return;
    onSend(input.trim());
    setInput('');
    // Reset height
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  }, [input, isStreaming, onSend]);

  const handleKeyDown = useCallback((e) => {
    // Send on Enter (without Shift)
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
    // New line on Shift+Enter
  }, [handleSubmit]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="border-t border-dark-800 bg-dark-900/80 backdrop-blur-xl"
    >
      <div className="max-w-4xl mx-auto px-4 py-3">
        <form onSubmit={handleSubmit} className="relative">
          {/* Input Container */}
          <div className={clsx(
            'relative flex items-end gap-2 rounded-2xl transition-all duration-200',
            'bg-dark-800/80 border border-dark-700',
            'focus-within:border-primary-500/40 focus-within:shadow-lg focus-within:shadow-primary-500/5',
            isStreaming && 'opacity-75'
          )}>
            {/* New Chat Button */}
            <button
              type="button"
              onClick={onNewChat}
              className="flex-shrink-0 p-3 text-gray-500 hover:text-gray-300 hover:bg-dark-700 rounded-l-2xl transition-colors"
              title="New Chat"
            >
              <Plus className="w-5 h-5" />
            </button>

            {/* Text Input */}
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={isStreaming ? 'AI is generating...' : 'Ask about Indian history...'}
              rows={1}
              disabled={isStreaming}
              className={clsx(
                'flex-1 bg-transparent text-white placeholder-gray-500 resize-none outline-none py-3 text-sm leading-relaxed',
                'max-h-[200px] scrollbar-thin',
                isStreaming && 'cursor-not-allowed'
              )}
            />

            {/* Action Buttons */}
            <div className="flex-shrink-0 flex items-center gap-1 pr-2 pb-2">
              {/* Stop Button (when streaming) */}
              {isStreaming ? (
                <motion.button
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  type="button"
                  onClick={onStop}
                  className="p-2 text-red-400 hover:text-red-300 hover:bg-red-500/10 rounded-xl transition-colors"
                  title="Stop generating"
                >
                  <StopCircle className="w-5 h-5" />
                </motion.button>
              ) : (
                <motion.button
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  type="submit"
                  disabled={!input.trim()}
                  className={clsx(
                    'p-2 rounded-xl transition-all duration-200',
                    input.trim()
                      ? 'bg-gradient-to-r from-primary-500 to-accent-500 text-white hover:shadow-lg hover:shadow-primary-500/25'
                      : 'text-gray-500 cursor-not-allowed'
                  )}
                  title="Send message"
                >
                  <Send className="w-5 h-5" />
                </motion.button>
              )}
            </div>
          </div>

          {/* Hint Text */}
          {!isStreaming && (
            <p className="text-xs text-gray-600 text-center mt-2">
              Press <kbd className="px-1.5 py-0.5 rounded bg-dark-700 text-gray-400 text-xs font-mono">Enter</kbd> to send,{' '}
              <kbd className="px-1.5 py-0.5 rounded bg-dark-700 text-gray-400 text-xs font-mono">Shift+Enter</kbd> for new line
            </p>
          )}
        </form>
      </div>
    </motion.div>
  );
}
