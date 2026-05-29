/**
 * Button Component
 * Reusable button with multiple variants, sizes, and gradient styles
 */
import { motion } from 'framer-motion';
import { clsx } from 'clsx';

const variants = {
  primary: 'bg-gradient-to-r from-primary-500 to-accent-500 text-white hover:shadow-lg hover:shadow-primary-500/25',
  secondary: 'glass text-gray-200 hover:bg-dark-700 hover:border-primary-500/30',
  ghost: 'text-gray-400 hover:text-white hover:bg-dark-800',
  gradient: 'bg-gradient-to-r from-primary-600 via-accent-500 to-pink-500 text-white animate-gradient bg-[length:200%_200%] hover:shadow-xl hover:shadow-primary-500/30',
  outline: 'border border-primary-500/30 text-primary-300 hover:bg-primary-500/10 hover:border-primary-500/50',
  danger: 'bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 hover:border-red-500/40',
};

const sizes = {
  xs: 'px-2.5 py-1.5 text-xs',
  sm: 'px-3 py-2 text-sm',
  md: 'px-4 py-2.5 text-sm',
  lg: 'px-6 py-3 text-base',
  xl: 'px-8 py-4 text-lg',
};

export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  className,
  disabled = false,
  loading = false,
  icon: Icon,
  iconPosition = 'left',
  onClick,
  type = 'button',
  ...props
}) {
  return (
    <motion.button
      whileHover={!disabled ? { scale: 1.02 } : undefined}
      whileTap={!disabled ? { scale: 0.98 } : undefined}
      type={type}
      disabled={disabled || loading}
      onClick={onClick}
      className={clsx(
        'inline-flex items-center justify-center gap-2 rounded-xl font-medium transition-all duration-200',
        'focus:outline-none focus:ring-2 focus:ring-primary-500/40 focus:ring-offset-2 focus:ring-offset-dark-900',
        'disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none',
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {loading ? (
        <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
        </svg>
      ) : Icon && iconPosition === 'left' ? (
        <Icon className="h-4 w-4" />
      ) : null}
      {children}
      {Icon && iconPosition === 'right' && !loading ? (
        <Icon className="h-4 w-4" />
      ) : null}
    </motion.button>
  );
}
