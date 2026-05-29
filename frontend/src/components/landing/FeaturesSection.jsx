/**
 * FeaturesSection Component
 * Grid of feature cards highlighting the chatbot's capabilities
 */
import { motion } from 'framer-motion';
import { Search, Database, Brain, Book, Quote, Zap, Shield, Globe } from 'lucide-react';

const features = [
  {
    icon: Search,
    title: 'AI-Powered Search',
    description: 'Advanced semantic search across Indian history topics using fine-tuned LLM and RAG technology.',
    gradient: 'from-primary-500 to-blue-500',
  },
  {
    icon: Database,
    title: 'RAG Retrieval',
    description: 'Retrieval-Augmented Generation ensures accurate, context-aware answers from curated historical documents.',
    gradient: 'from-accent-500 to-pink-500',
  },
  {
    icon: Brain,
    title: 'Smart Answers',
    description: 'Intelligent responses with source citations, structured explanations, and detailed historical context.',
    gradient: 'from-emerald-500 to-teal-500',
  },
  {
    icon: Book,
    title: 'Historical Knowledge',
    description: 'Comprehensive coverage of Ancient, Medieval, and Modern Indian history with expert-level detail.',
    gradient: 'from-amber-500 to-orange-500',
  },
  {
    icon: Quote,
    title: 'Source Citations',
    description: 'Every answer can include references to historical documents and sources for verification.',
    gradient: 'from-violet-500 to-purple-500',
  },
  {
    icon: Zap,
    title: 'Streaming Responses',
    description: 'Real-time token streaming with typing animation for an engaging conversational experience.',
    gradient: 'from-rose-500 to-red-500',
  },
  {
    icon: Shield,
    title: 'Context Memory',
    description: 'Session-based conversation memory that maintains context throughout your historical exploration.',
    gradient: 'from-cyan-500 to-sky-500',
  },
  {
    icon: Globe,
    title: 'UPSC & NCERT Ready',
    description: 'Designed for students preparing for UPSC, competitive exams, and NCERT-style history questions.',
    gradient: 'from-indigo-500 to-primary-500',
  },
];

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5 },
  },
};

export default function FeaturesSection() {
  return (
    <section id="features" className="relative py-24 overflow-hidden">
      {/* Background Gradient */}
      <div className="absolute inset-0 bg-gradient-radial from-primary-500/5 via-transparent to-transparent" />

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6">
        {/* Section Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            <span className="gradient-text">Powerful Features</span>
          </h2>
          <p className="text-gray-400 max-w-2xl mx-auto text-lg">
            Everything you need to explore and understand Indian history through the power of AI
          </p>
        </motion.div>

        {/* Features Grid */}
        <motion.div
          variants={containerVariants}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true }}
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6"
        >
          {features.map((feature, index) => (
            <motion.div
              key={feature.title}
              variants={itemVariants}
              className="group relative p-6 rounded-2xl glass hover:bg-dark-800/80 transition-all duration-300 hover:scale-[1.02] hover:shadow-xl hover:shadow-primary-500/5"
            >
              {/* Icon */}
              <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${feature.gradient} p-2.5 mb-4 group-hover:scale-110 transition-transform duration-300`}>
                <feature.icon className="w-full h-full text-white" />
              </div>

              {/* Title */}
              <h3 className="text-base font-semibold text-gray-200 mb-2 group-hover:text-white transition-colors">
                {feature.title}
              </h3>

              {/* Description */}
              <p className="text-sm text-gray-500 leading-relaxed group-hover:text-gray-400 transition-colors">
                {feature.description}
              </p>

              {/* Hover Glow */}
              <div className={`absolute inset-0 rounded-2xl bg-gradient-to-br ${feature.gradient} opacity-0 group-hover:opacity-5 transition-opacity duration-300 pointer-events-none`} />
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  );
}
