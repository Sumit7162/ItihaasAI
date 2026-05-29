/**
 * API Service Layer
 * Handles all HTTP communication with the FastAPI backend
 */

import axios from 'axios';
import toast from 'react-hot-toast';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
    // Required to bypass ngrok's browser warning page
    'ngrok-skip-browser-warning': 'true',
  },
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail || error.message || 'An unexpected error occurred';
    toast.error(message);
    return Promise.reject(error);
  }
);

/**
 * Chat API
 */
export const chatApi = {
  /**
   * Send a message and get a complete response (non-streaming)
   * @param {Object} params - Chat parameters
   * @param {string} params.message - User message
   * @param {string} [params.session_id] - Session ID for conversation continuity
   * @param {number} [params.max_tokens] - Maximum tokens to generate
   * @param {number} [params.temperature] - Sampling temperature
   * @param {boolean} [params.use_rag] - Whether to use RAG context
   * @returns {Promise<Object>} Chat response
   */
  async sendMessage({ message, session_id, max_tokens = 512, temperature = 0.7, use_rag = true }) {
    const { data } = await api.post('/chat', {
      message,
      session_id,
      max_tokens,
      temperature,
      use_rag,
    });
    return data;
  },

  /**
   * Send a message and get a streaming response via SSE
   * @param {Object} params - Chat parameters
   * @param {string} params.message - User message
   * @param {string} [params.session_id] - Session ID
   * @param {number} [params.max_tokens] - Maximum tokens to generate
   * @param {number} [params.temperature] - Sampling temperature
   * @param {boolean} [params.use_rag] - Whether to use RAG context
   * @param {Function} onToken - Callback for each token
   * @param {Function} onDone - Callback on completion
   * @param {Function} onError - Callback on error
   * @param {Function} onSources - Callback for source citations
   * @returns {Promise<void>}
   */
  async streamMessage({ message, session_id, max_tokens = 512, temperature = 0.7, use_rag = true, signal }, onToken, onDone, onError, onSources) {
    try {
      const response = await fetch(`/api/v1/stream-chat`, {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'ngrok-skip-browser-warning': 'true'
        },
        body: JSON.stringify({ message, session_id, max_tokens, temperature, use_rag }),
        signal,
      });

      if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'Stream request failed' }));
        throw new Error(error.detail || `HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              switch (data.type) {
                case 'token':
                  onToken?.(data.content);
                  break;
                case 'sources':
                  onSources?.(data.sources || []);
                  break;
                case 'done':
                  onDone?.(data);
                  break;
                case 'error':
                  onError?.(new Error(data.content));
                  break;
              }
            } catch (e) {
              console.warn('Failed to parse SSE data:', e);
            }
          }
        }
      }
    } catch (error) {
      onError?.(error);
      toast.error(error.message);
    }
  },

  /**
   * Upload documents for RAG indexing
   * @param {File[]} files - Array of files to upload
   * @returns {Promise<Object>} Upload result
   */
  async uploadDocuments(files) {
    const formData = new FormData();
    files.forEach((file) => formData.append('files', file));
    
    const { data } = await api.post('/upload-docs', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return data;
  },

  /**
   * Rebuild the FAISS index
   * @returns {Promise<Object>} Rebuild result
   */
  async rebuildIndex() {
    const { data } = await api.post('/rebuild-index');
    return data;
  },
};

/**
 * Session API
 */
export const sessionApi = {
  /**
   * List all active sessions
   * @returns {Promise<Array>} List of sessions
   */
  async listSessions() {
    const { data } = await api.get('/sessions');
    return data.sessions;
  },

  /**
   * Get session details
   * @param {string} sessionId - Session ID
   * @returns {Promise<Object>} Session details
   */
  async getSession(sessionId) {
    const { data } = await api.get(`/sessions/${sessionId}`);
    return data;
  },

  /**
   * Delete a session
   * @param {string} sessionId - Session ID
   * @returns {Promise<Object>} Deletion result
   */
  async deleteSession(sessionId) {
    const { data } = await api.delete(`/sessions/${sessionId}`);
    return data;
  },

  /**
   * Rename a session
   * @param {string} sessionId - Session ID
   * @param {string} title - New title
   * @returns {Promise<Object>} Rename result
   */
  async renameSession(sessionId, title) {
    const formData = new FormData();
    formData.append('title', title);
    const { data } = await api.post(`/sessions/${sessionId}/rename`, formData);
    return data;
  },
};

/**
 * Health API
 */
export const healthApi = {
  /**
   * Check API health
   * @returns {Promise<Object>} Health status
   */
  async check() {
    const { data } = await api.get('/health');
    return data;
  },

  /**
   * Get model status
   * @returns {Promise<Object>} Model status
   */
  async modelStatus() {
    const { data } = await api.get('/health/model');
    return data;
  },

  /**
   * Get RAG system status
   * @returns {Promise<Object>} RAG status
   */
  async ragStatus() {
    const { data } = await api.get('/health/rag');
    return data;
  },
};

export default api;
