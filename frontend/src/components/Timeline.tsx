import { useEffect, useRef } from 'react';
import { Activity } from 'lucide-react';
import { useTaskStore } from '../stores/taskStore';
import { EventCard } from './EventCard';
import { LoadingSpinner } from './LoadingSpinner';

export const Timeline = () => {
  const { events, status } = useTaskStore();
  const bottomRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom on new events
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [events.length]);

  if (events.length === 0 && status === 'idle') return null;

  const isRunning = status === 'RUNNING' || status === 'PENDING';

  return (
    <div className="glass-card p-8 animate-fade-in">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-surface-800 rounded-lg">
            <Activity className="w-4 h-4 text-brand-400" />
          </div>
          <h3 className="text-base font-semibold text-surface-100">Workflow Timeline</h3>
          <span className="text-xs text-surface-500 bg-surface-800/60 px-2.5 py-1 rounded-full">
            {events.length} event{events.length !== 1 ? 's' : ''}
          </span>
        </div>
      </div>

      <div className="space-y-0 relative">
        {/* Vertical timeline line */}
        {events.length > 1 && <div className="timeline-line" />}

        {events.map((event) => (
          <EventCard key={event.id} event={event} />
        ))}

        {/* Loading indicator for running workflows */}
        {isRunning && (
          <div className="flex items-center gap-4 pt-2">
            <div className="w-10 h-10 rounded-xl bg-surface-800/60 flex items-center justify-center">
              <LoadingSpinner size="sm" />
            </div>
            <p className="text-sm text-surface-400 animate-pulse">
              Agents are working...
            </p>
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
};
