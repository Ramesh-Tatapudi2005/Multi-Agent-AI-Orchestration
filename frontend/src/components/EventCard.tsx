import { Brain, Search, PenTool, Wrench, AlertCircle, CheckCircle2, Play, Zap } from 'lucide-react';
import type { TimelineEvent } from '../types';

const getIcon = (agentName: string, eventType: string) => {
  if (eventType === 'error') return <AlertCircle className="w-4 h-4" />;
  if (eventType === 'workflow_completed') return <CheckCircle2 className="w-4 h-4" />;
  if (eventType === 'workflow_started') return <Play className="w-4 h-4" />;

  switch (agentName) {
    case 'planner': return <Brain className="w-4 h-4" />;
    case 'researcher': return eventType.includes('tool') ? <Wrench className="w-4 h-4" /> : <Search className="w-4 h-4" />;
    case 'writer': return <PenTool className="w-4 h-4" />;
    default: return <Zap className="w-4 h-4" />;
  }
};

const getColor = (agentName: string, eventType: string) => {
  if (eventType === 'error' || eventType === 'workflow_failed') return { bg: 'bg-red-500/20', text: 'text-red-400', ring: 'ring-red-500/30' };
  if (eventType === 'workflow_completed') return { bg: 'bg-emerald-500/20', text: 'text-emerald-400', ring: 'ring-emerald-500/30' };

  switch (agentName) {
    case 'planner': return { bg: 'bg-violet-500/20', text: 'text-violet-400', ring: 'ring-violet-500/30' };
    case 'researcher': return { bg: 'bg-cyan-500/20', text: 'text-cyan-400', ring: 'ring-cyan-500/30' };
    case 'writer': return { bg: 'bg-amber-500/20', text: 'text-amber-400', ring: 'ring-amber-500/30' };
    default: return { bg: 'bg-brand-500/20', text: 'text-brand-400', ring: 'ring-brand-500/30' };
  }
};

const getLabel = (agentName: string) => {
  return agentName.charAt(0).toUpperCase() + agentName.slice(1);
};

export const EventCard = ({ event }: { event: TimelineEvent }) => {
  const color = getColor(event.agentName, event.eventType);
  const icon = getIcon(event.agentName, event.eventType);
  const time = new Date(event.timestamp).toLocaleTimeString();

  return (
    <div className={`animate-slide-up flex gap-4 group`}>
      {/* Timeline dot */}
      <div className="flex flex-col items-center">
        <div
          className={`w-10 h-10 rounded-xl ${color.bg} ring-1 ${color.ring} flex items-center justify-center ${color.text} 
                      group-hover:scale-110 transition-transform duration-200`}
        >
          {icon}
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 pb-6">
        <div className="glass-card-light p-4 hover:bg-surface-800/60 transition-colors duration-200">
          <div className="flex items-center justify-between mb-1.5">
            <div className="flex items-center gap-2">
              <span className={`text-xs font-semibold uppercase tracking-wider ${color.text}`}>
                {getLabel(event.agentName)}
              </span>
              <span className="text-xs text-surface-500">•</span>
              <span className="text-xs text-surface-500 font-mono">
                {event.eventType.replace(/_/g, ' ')}
              </span>
            </div>
            <span className="text-xs text-surface-500 font-mono">{time}</span>
          </div>
          <p className="text-sm text-surface-300 leading-relaxed">{event.message}</p>

          {/* Tool payload details */}
          {event.payload && Object.keys(event.payload).length > 0 && event.eventType !== 'workflow_started' && (
            <div className="mt-3 pt-3 border-t border-surface-700/30">
              <pre className="text-xs text-surface-400 font-mono overflow-x-auto max-h-32 overflow-y-auto whitespace-pre-wrap break-all">
                {JSON.stringify(event.payload, null, 2)}
              </pre>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
