/**
 * LandingPage Component
 * Main landing/home page with hero section, features, and footer
 */
import { motion } from 'framer-motion';
import Navbar from '../components/layout/Navbar';
import Footer from '../components/layout/Footer';
import HeroSection from '../components/landing/HeroSection';
import FeaturesSection from '../components/landing/FeaturesSection';

export default function LandingPage() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="min-h-screen bg-dark-950"
    >
      <Navbar />
      <HeroSection />
      <FeaturesSection />
      <Footer />
    </motion.div>
  );
}
