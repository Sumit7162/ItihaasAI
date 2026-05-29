/**
 * Footer Component
 * Site footer with links and copyright
 */
import { Github, Heart, ExternalLink } from 'lucide-react';

export default function Footer() {
  return (
    <footer className="relative border-t border-dark-800/50 bg-dark-950">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {/* Brand */}
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <div className="w-6 h-6 rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center">
                <span className="text-white text-xs font-bold">AI</span>
              </div>
              <span className="text-sm font-semibold text-gray-200">Indian History AI</span>
            </div>
            <p className="text-sm text-gray-500 leading-relaxed">
              Explore the rich tapestry of Indian history through the power of AI.
              Powered by fine-tuned Llama models and RAG technology.
            </p>
          </div>

          {/* Quick Links */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-300">Quick Links</h3>
            <ul className="space-y-2">
              <li>
                <a href="/chat" className="text-sm text-gray-500 hover:text-primary-400 transition-colors">
                  Start Chatting
                </a>
              </li>
              <li>
                <a href="https://huggingface.co/Sumit67/llama-indian-history-v2" target="_blank" rel="noopener noreferrer" className="text-sm text-gray-500 hover:text-primary-400 transition-colors inline-flex items-center gap-1">
                  Hugging Face Model <ExternalLink className="w-3 h-3" />
                </a>
              </li>
              <li>
                <a href="https://github.com" target="_blank" rel="noopener noreferrer" className="text-sm text-gray-500 hover:text-primary-400 transition-colors inline-flex items-center gap-1">
                  GitHub Repository <ExternalLink className="w-3 h-3" />
                </a>
              </li>
            </ul>
          </div>

          {/* Tech Stack */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-gray-300">Powered By</h3>
            <ul className="space-y-2">
              <li className="text-sm text-gray-500">FastAPI + Hugging Face</li>
              <li className="text-sm text-gray-500">LangChain + FAISS</li>
              <li className="text-sm text-gray-500">React + Vite + TailwindCSS</li>
              <li className="text-sm text-gray-500">Sentence Transformers</li>
            </ul>
          </div>
        </div>

        {/* Copyright */}
        <div className="mt-10 pt-6 border-t border-dark-800/50 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-xs text-gray-600">
            &copy; {new Date().getFullYear()} Indian History AI. Built with{' '}
            <Heart className="w-3 h-3 inline text-red-400" /> for history enthusiasts.
          </p>
          <div className="flex items-center gap-4">
            <a
              href="https://github.com"
              target="_blank"
              rel="noopener noreferrer"
              className="text-gray-600 hover:text-gray-400 transition-colors"
            >
              <Github className="w-4 h-4" />
            </a>
            <a
              href="https://huggingface.co/Sumit67/llama-indian-history-v2"
              target="_blank"
              rel="noopener noreferrer"
              className="text-gray-600 hover:text-gray-400 transition-colors text-xs"
            >
              HF Model
            </a>
          </div>
        </div>
      </div>
    </footer>
  );
}
