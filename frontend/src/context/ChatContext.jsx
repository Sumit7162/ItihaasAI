/**
 * Chat Context Provider
 * Manages global chat state including messages, sessions, and streaming
 */
import { createContext, useContext, useState, useCallback, useEffect, useRef } from 'react';
import { chatApi, sessionApi, healthApi } from '../services/api';
import toast from 'react-hot-toast';

const ChatContext = createContext(null);

export function ChatProvider({ children }) {
  const [messages, setMessages] = useState([]);
  const [sessionId, setSessionId] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  const [sources, setSources] = useState([]);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const abortControllerRef = useRef(null);
  const streamAbortRef = useRef(null);

  // Load sessions on mount
  useEffect(() => {
    loadSessions();
  }, []);

  /**
   * Load all active chat sessions
   */
  const loadSessions = useCallback(async () => {
    try {
      const data = await sessionApi.listSessions();
      setSessions(data);
    } catch (err) {
      console.error('Failed to load sessions:', err);
    }
  }, []);

  /**
   * Create a new chat session
   */
  const newChat = useCallback(() => {
    setMessages([]);
    setSessionId(null);
    setSources([]);
    setError(null);
  }, []);

  /**
   * Load a specific session's messages
   */
  const loadSession = useCallback(async (id) => {
    try {
      setIsLoading(true);
      setError(null);
      const session = await sessionApi.getSession(id);
      setSessionId(session.session_id);
      setMessages(session.messages || []);
      return session;
    } catch (err) {
      setError('Failed to load session');
      return null;
    } finally {
      setIsLoading(false);
    }
  }, []);

  /**
   * Send a message and get streaming response
   */
  const sendMessage = useCallback(async (content, options = {}) => {
    if (!content.trim() || isStreaming) return;

    const userMessage = { role: 'user', content, timestamp: Date.now() };
    const assistantMessage = { role: 'assistant', content: '', timestamp: Date.now() };

    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setIsStreaming(true);
    setError(null);
    setSources([]);

    // Create abort controller for this request
    const abortController = new AbortController();
    streamAbortRef.current = abortController;

    try {
      await chatApi.streamMessage(
        {
          message: content,
          session_id: sessionId,
          signal: abortController.signal,
          ...options,
        },
        // onToken
        (token) => {
          setMessages((prev) => {
            const updated = [...prev];
            const lastMsg = updated[updated.length - 1];
            if (lastMsg?.role === 'assistant') {
              lastMsg.content += token;
            }
            return [...updated];
          });
        },
        // onDone
        (data) => {
          setIsStreaming(false);
          if (data.sources) {
            setSources(data.sources);
          }
          // Update session ID if new
          if (data.session_id) {
            setSessionId(data.session_id);
          }
          loadSessions();
        },
        // onError
        (err) => {
          setIsStreaming(false);
          setError(err.message);
          // Remove the empty assistant message
          setMessages((prev) => prev.filter((m) => m.content !== '' || m.role !== 'assistant'));
          toast.error(err.message);
        },
        // onSources
        (srcs) => {
          setSources(srcs);
        }
      );
    } catch (err) {
      if (err.name === 'AbortError') {
        // Stream was intentionally cancelled - don't show error
        setMessages((prev) => prev.filter((m) => m.content !== '' || m.role !== 'assistant'));
      } else {
        setIsStreaming(false);
        setError(err.message);
        setMessages((prev) => prev.filter((m) => m.content !== '' || m.role !== 'assistant'));
      }
    } finally {
      streamAbortRef.current = null;
    }
  }, [sessionId, isStreaming, loadSessions]);

  /**
   * Stop the current stream
   */
  const stopStream = useCallback(() => {
    if (streamAbortRef.current) {
      streamAbortRef.current.abort();
      streamAbortRef.current = null;
    }
    setIsStreaming(false);
  }, []);

  /**
   * Delete a session
   */
  const deleteSession = useCallback(async (id) => {
    try {
      await sessionApi.deleteSession(id);
      setSessions((prev) => prev.filter((s) => s.session_id !== id));
      if (sessionId === id) {
        newChat();
      }
      toast.success('Chat deleted');
    } catch (err) {
      toast.error('Failed to delete chat');
    }
  }, [sessionId, newChat]);

  /**
   * Retry the last message
   */
  const retryLast = useCallback(() => {
    const lastUserMessage = [...messages].reverse().find((m) => m.role === 'user');
    if (lastUserMessage) {
      // Remove the last user message and assistant response
      setMessages((prev) => {
        const index = prev.lastIndexOf(lastUserMessage);
        return prev.slice(0, index);
      });
      sendMessage(lastUserMessage.content);
    }
  }, [messages, sendMessage]);

  // Connection status state
  const [isConnected, setIsConnected] = useState(true);

  // Poll health endpoint periodically to check connection status
  useEffect(() => {
    const checkConnection = async () => {
      try {
        await healthApi.check();
        setIsConnected(true);
      } catch (err) {
        setIsConnected(false);
      }
    };
    
    // Initial check
    checkConnection();
    
    // Poll every 30 seconds
    const interval = setInterval(checkConnection, 30000);
    return () => clearInterval(interval);
  }, []);

  const value = {
    messages,
    sessionId,
    sessions,
    isStreaming,
    isLoading,
    error,
    sources,
    sidebarOpen,
    isConnected,
    setSidebarOpen,
    sendMessage,
    stopStream,
    newChat,
    loadSession,
    deleteSession,
    retryLast,
    loadSessions,
  };

  return (
    <ChatContext.Provider value={value}>
      {children}
    </ChatContext.Provider>
  );
}

export function useChat() {
  const context = useContext(ChatContext);
  if (!context) {
    throw new Error('useChat must be used within a ChatProvider');
  }
  return context;
}
