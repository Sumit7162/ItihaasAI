/**
 * ChatMessage Component
 * Individual chat message with markdown rendering, code blocks, and copy functionality
 */
import { useState } from 'react';
import { motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { Copy, Check, User, Bot, ThumbsUp, ThumbsDown } from 'lucide-react';
import { clsx } from 'clsx';

export default function ChatMessage({ message, index, onCopy, copiedIndex }) {
  const [liked, setLiked] = useState(null);
  const isUser = message.role === 'user';

  const handleCopy = () => {
    onCopy?.(message.content, index);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.05 }}
      className={clsx(
        'flex gap-3 px-4 py-4 group',
        isUser ? 'justify-end' : 'justify-start'
      )}
    >
      {/* AI Avatar (left side for AI messages) */}
      {!isUser && (
        <div className="flex-shrink-0 w-8 h-8 mt-1 rounded-full bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center shadow-lg shadow-primary-500/20">
          <Bot className="w-4 h-4 text-white" />
        </div>
      )}

      {/* Message Bubble */}
      <div className={clsx(
        'max-w-[80%] md:max-w-[70%]',
        isUser ? 'order-1' : 'order-1'
      )}>
        <div className={clsx(
          'rounded-2xl px-4 py-3',
          isUser
            ? 'bg-gradient-to-r from-primary-600 to-accent-600 text-white rounded-tr-md'
            : 'glass text-gray-200 rounded-tl-md'
        )}>
          {/* Message Content */}
          {isUser ? (
            <p className="text-sm md:text-base leading-relaxed whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="markdown-content text-sm md:text-base leading-relaxed">
              <ReactMarkdown
                components={{
                  code({ node, inline, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || '');
                    const codeString = String(children).replace(/\n$/, '');

                    if (!inline && match) {
                      return (
                        <div className="code-block-wrapper my-3">
                          <div className="flex items-center justify-between px-4 py-2 bg-dark-800 rounded-t-lg border-b border-dark-700">
                            <span className="text-xs text-gray-500">{match[1]}</span>
                            <button
                              onClick={() => navigator.clipboard.writeText(codeString)}
                              className="flex items-center gap-1 px-2 py-1 text-xs text-gray-500 hover:text-gray-300 transition-colors rounded-md hover:bg-dark-700"
                            >
                              <Copy className="w-3 h-3" />
                              Copy
                            </button>
                          </div>
                          <SyntaxHighlighter
                            style={oneDark}
                            language={match[1]}
                            PreTag="div"
                            customStyle={{
                              margin: 0,
                              borderTopLeftRadius: 0,
                              borderTopRightRadius: 0,
                              borderBottomLeftRadius: '8px',
                              borderBottomRightRadius: '8px',
                            }}
                            {...props}
                          >
                            {codeString}
                          </SyntaxHighlighter>
                        </div>
                      );
                    }

                    if (!inline) {
                      return (
                        <div className="code-block-wrapper my-3">
                          <div className="flex items-center justify-between px-4 py-2 bg-dark-800 rounded-t-lg border-b border-dark-700">
                            <span className="text-xs text-gray-500">code</span>
                            <button
                              onClick={() => navigator.clipboard.writeText(codeString)}
                              className="flex items-center gap-1 px-2 py-1 text-xs text-gray-500 hover:text-gray-300 transition-colors rounded-md hover:bg-dark-700"
                            >
                              <Copy className="w-3 h-3" />
                              Copy
                            </button>
                          </div>
                          <SyntaxHighlighter
                            style={oneDark}
                            PreTag="div"
                            customStyle={{
                              margin: 0,
                              borderTopLeftRadius: 0,
                              borderTopRightRadius: 0,
                              borderBottomLeftRadius: '8px',
                              borderBottomRightRadius: '8px',
                            }}
                            {...props}
                          >
                            {codeString}
                          </SyntaxHighlighter>
                        </div>
                      );
                    }

                    return (
                      <code className="bg-primary-500/10 text-primary-300 px-1.5 py-0.5 rounded text-sm" {...props}>
                        {children}
                      </code>
                    );
                  },
                }}
              >
                {message.content || ''}
              </ReactMarkdown>
            </div>
          )}
        </div>

        {/* Action Buttons (for AI messages) */}
        {!isUser && message.content && (
          <div className="flex items-center gap-2 mt-1.5 px-2 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
            <button
              onClick={handleCopy}
              className={clsx(
                'p-1 rounded-md transition-colors',
                copiedIndex === index
                  ? 'text-green-400 bg-green-400/10'
                  : 'text-gray-500 hover:text-gray-300 hover:bg-dark-800'
              )}
              title="Copy response"
            >
              {copiedIndex === index ? (
                <Check className="w-3.5 h-3.5" />
              ) : (
                <Copy className="w-3.5 h-3.5" />
              )}
            </button>
            <button
              onClick={() => setLiked(liked === 'up' ? null : 'up')}
              className={clsx(
                'p-1 rounded-md transition-colors',
                liked === 'up' ? 'text-primary-400 bg-primary-400/10' : 'text-gray-500 hover:text-gray-300 hover:bg-dark-800'
              )}
              title="Like"
            >
              <ThumbsUp className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setLiked(liked === 'down' ? null : 'down')}
              className={clsx(
                'p-1 rounded-md transition-colors',
                liked === 'down' ? 'text-red-400 bg-red-400/10' : 'text-gray-500 hover:text-gray-300 hover:bg-dark-800'
              )}
              title="Dislike"
            >
              <ThumbsDown className="w-3.5 h-3.5" />
            </button>
          </div>
        )}
      </div>

      {/* User Avatar (right side for user messages) */}
      {isUser && (
        <div className="flex-shrink-0 w-8 h-8 mt-1 rounded-full bg-gradient-to-br from-primary-400 to-primary-600 flex items-center justify-center shadow-lg shadow-primary-500/20">
          <User className="w-4 h-4 text-white" />
        </div>
      )}
    </motion.div>
  );
}
