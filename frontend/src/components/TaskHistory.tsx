import { MessageSquare, Clock, CheckCircle2, XCircle, Loader2 } from 'lucide-react';
import { useTaskList } from '../hooks/useTaskList';
import { useTaskStore } from '../stores/taskStore';
import type { TaskStatusResponse } from '../types';

export const TaskHistory = () => {
  const { data, isLoading, error } = useTaskList(50);
  const { loadTask, taskId: currentTaskId } = useTaskStore();

  if (isLoading) {
    return (
      <div className="glass-card p-6 animate-pulse flex flex-col gap-4 h-[600px] overflow-hidden">
        <div className="h-6 bg-surface-800 rounded w-1/3 mb-4"></div>
        {[...Array(6)].map((_, i) => (
          <div key={i} className="h-20 bg-surface-800 rounded-xl"></div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="glass-card p-6 text-red-400 text-sm h-[600px]">
        Failed to load task history.
      </div>
    );
  }

  const tasks = data?.tasks || [];

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'COMPLETED':
        return <CheckCircle2 className="w-4 h-4 text-green-500" />;
      case 'FAILED':
        return <XCircle className="w-4 h-4 text-red-500" />;
      case 'RUNNING':
        return <Loader2 className="w-4 h-4 text-brand-400 animate-spin" />;
      default:
        return <Clock className="w-4 h-4 text-surface-500" />;
    }
  };

  const formatDate = (dateString: string) => {
    const d = new Date(dateString);
    return d.toLocaleDateString() + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="glass-card flex flex-col h-[600px] md:h-[800px]">
      <div className="p-5 border-b border-surface-800/50 flex items-center gap-3 shrink-0">
        <MessageSquare className="w-5 h-5 text-brand-400" />
        <h2 className="font-semibold text-surface-100">History</h2>
      </div>
      
      <div className="overflow-y-auto flex-1 p-3 space-y-2 custom-scrollbar">
        {tasks.length === 0 ? (
          <p className="text-sm text-surface-500 p-4 text-center">No tasks found.</p>
        ) : (
          tasks.map((task: TaskStatusResponse) => (
            <button
              key={task.id}
              onClick={() => loadTask(task)}
              className={`w-full text-left p-4 rounded-xl transition-all duration-200 border ${
                currentTaskId === task.id
                  ? 'bg-brand-500/10 border-brand-500/30 shadow-[inset_0_0_20px_rgba(139,92,246,0.1)]'
                  : 'bg-surface-900/40 border-transparent hover:bg-surface-800 hover:border-surface-700/50'
              }`}
            >
              <div className="flex justify-between items-start mb-2 gap-2">
                <span className="text-xs text-surface-500 font-medium tracking-wide">
                  {formatDate(task.created_at)}
                </span>
                {getStatusIcon(task.status)}
              </div>
              <p className="text-sm text-surface-200 line-clamp-2 leading-relaxed">
                {task.prompt}
              </p>
            </button>
          ))
        )}
      </div>
    </div>
  );
};
