/**
 * Navbar Component
 * Top navigation bar with logo and links
 */
import { Link, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Github, MessageSquare, Sparkles } from 'lucide-react';

export default function Navbar() {
  const location = useLocation();
  const isChatPage = location.pathname.startsWith('/chat');

  return (
    <motion.nav
      initial={{ y: -20, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      className="fixed top-0 left-0 right-0 z-50 glass-strong border-b border-dark-800/50"
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2.5 group">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center group-hover:shadow-lg group-hover:shadow-primary-500/25 transition-shadow">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <div className="hidden sm:block">
              <span className="text-sm font-bold text-white">Indian History AI</span>
              <span className="text-xs text-gray-500 ml-2">v1.0</span>
            </div>
          </Link>

          {/* Right Section */}
          <div className="flex items-center gap-3">
            {!isChatPage && (
              <Link
                to="/chat"
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-xl bg-gradient-to-r from-primary-500 to-accent-500 text-white hover:shadow-lg hover:shadow-primary-500/25 transition-all duration-200"
              >
                <MessageSquare className="w-4 h-4" />
                <span className="hidden sm:inline">Start Chatting</span>
              </Link>
            )}

            <a
              href="https://github.com"
              target="_blank"
              rel="noopener noreferrer"
              className="p-2.5 rounded-xl text-gray-400 hover:text-white hover:bg-dark-800 transition-all duration-200"
              title="GitHub"
            >
              <Github className="w-5 h-5" />
            </a>
          </div>
        </div>
      </div>
    </motion.nav>
  );
}
