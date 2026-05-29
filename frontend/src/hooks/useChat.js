/**
 * useChat Hook
 * Custom hook for chat message handling and UI state management
 */
import { useState, useCallback, useRef, useEffect } from 'react';

export function useChatUI(messages) {
  return useChat(messages);
}

export function useChat(messages) {
  const [copiedIndex, setCopiedIndex] = useState(null);
  const messagesEndRef = useRef(null);
  const chatContainerRef = useRef(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (messagesEndRef.current) {
      messagesEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  /**
   * Copy text to clipboard
   */
  const copyToClipboard = useCallback(async (text, index) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    } catch (err) {
      console.error('Failed to copy:', err);
    }
  }, []);

  /**
   * Format message content (handle code blocks, etc.)
   */
  const formatMessage = useCallback((content) => {
    if (!content) return '';
    
    // Basic cleanup
    let formatted = content
      .replace(/\n{3,}/g, '\n\n') // Remove excessive newlines
      .trim();
    
    return formatted;
  }, []);

  /**
   * Check if content has code blocks
   */
  const hasCodeBlocks = useCallback((content) => {
    return /```[\s\S]*?```/.test(content);
  }, []);

  return {
    copiedIndex,
    messagesEndRef,
    chatContainerRef,
    copyToClipboard,
    formatMessage,
    hasCodeBlocks,
  };
}
