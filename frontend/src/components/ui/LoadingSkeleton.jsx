/**
 * LoadingSkeleton Component
 * Reusable loading skeleton with shimmer animation
 */
import { clsx } from 'clsx';

function SkeletonLine({ width = '100%', className }) {
  return (
    <div
      className={clsx(
        'h-4 rounded-lg bg-gradient-to-r from-dark-700 via-dark-600 to-dark-700 animate-pulse',
        className
      )}
      style={{ width }}
    />
  );
}

function SkeletonBlock({ className }) {
  return (
    <div className={clsx('rounded-xl bg-gradient-to-r from-dark-700 via-dark-600 to-dark-700 animate-pulse', className)} />
  );
}

export function ChatMessageSkeleton() {
  return (
    <div className="flex gap-4 p-4">
      <div className="w-8 h-8 rounded-full bg-dark-600 animate-pulse flex-shrink-0" />
      <div className="flex-1 space-y-3">
        <SkeletonLine width="40%" />
        <SkeletonLine width="90%" />
        <SkeletonLine width="75%" />
        <SkeletonLine width="60%" />
      </div>
    </div>
  );
}

export function ChatSidebarSkeleton() {
  return (
    <div className="space-y-3 p-3">
      {[1, 2, 3, 4, 5].map((i) => (
        <div key={i} className="flex items-center gap-3 p-3 rounded-lg">
          <div className="w-2 h-2 rounded-full bg-dark-600 animate-pulse" />
          <div className="flex-1 space-y-2">
            <SkeletonLine width="80%" />
            <SkeletonLine width="40%" className="h-3" />
          </div>
        </div>
      ))}
    </div>
  );
}

export function FeatureCardSkeleton() {
  return (
    <div className="p-6 rounded-2xl glass space-y-4">
      <div className="w-12 h-12 rounded-xl bg-dark-600 animate-pulse" />
      <SkeletonLine width="60%" />
      <SkeletonLine width="100%" />
      <SkeletonLine width="90%" />
    </div>
  );
}

export function HeroSkeleton() {
  return (
    <div className="flex flex-col items-center justify-center space-y-6 p-8">
      <div className="w-24 h-24 rounded-full bg-dark-600 animate-pulse" />
      <SkeletonBlock className="h-12 w-96" />
      <SkeletonBlock className="h-6 w-80" />
      <SkeletonBlock className="h-12 w-48 rounded-xl" />
    </div>
  );
}

export default function LoadingSkeleton({ type = 'chat-message', count = 1 }) {
  const skeletons = {
    'chat-message': ChatMessageSkeleton,
    'chat-sidebar': ChatSidebarSkeleton,
    'feature-card': FeatureCardSkeleton,
    'hero': HeroSkeleton,
  };

  const Component = skeletons[type] || ChatMessageSkeleton;

  return (
    <div className="space-y-4 animate-fade-in">
      {Array.from({ length: count }).map((_, i) => (
        <Component key={i} />
      ))}
    </div>
  );
}
