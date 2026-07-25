import { CheckCircle2, FileText, AlertTriangle } from 'lucide-react';
import { useTaskStore } from '../stores/taskStore';
import { useTaskStatus } from '../hooks/useTaskStatus';
import ReactMarkdown from 'react-markdown';

export const ResultPanel = () => {
  const { taskId, status, errorMessage } = useTaskStore();
  const { data: taskData } = useTaskStatus(taskId);

  const finalResult = taskData?.final_result;

  if (status !== 'COMPLETED' && status !== 'FAILED') return null;

  if (status === 'FAILED') {
    return (
      <div className="glass-card p-8 border-red-500/20 animate-fade-in">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2.5 bg-red-500/20 rounded-xl">
            <AlertTriangle className="w-5 h-5 text-red-400" />
          </div>
          <h3 className="text-lg font-semibold text-red-400">Workflow Failed</h3>
        </div>
        <p className="text-sm text-surface-300 bg-red-500/5 border border-red-500/10 rounded-lg p-4 font-mono">
          {errorMessage || taskData?.error_message || 'An unknown error occurred.'}
        </p>
      </div>
    );
  }

  return (
    <div className="glass-card p-8 border-emerald-500/20 animate-fade-in">
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2.5 bg-gradient-to-br from-emerald-500 to-teal-500 rounded-xl shadow-lg shadow-emerald-500/20">
          <CheckCircle2 className="w-5 h-5 text-white" />
        </div>
        <div>
          <h3 className="text-lg font-semibold text-surface-100">Final Answer</h3>
          <p className="text-sm text-emerald-400">Workflow completed successfully</p>
        </div>
      </div>

      <div className="prose prose-invert prose-sm max-w-none 
                      prose-headings:text-surface-100 prose-p:text-surface-300 
                      prose-a:text-brand-400 prose-strong:text-surface-200
                      prose-code:text-brand-300 prose-code:bg-surface-800/60 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded
                      prose-pre:bg-surface-800/80 prose-pre:border prose-pre:border-surface-700/50
                      prose-ul:text-surface-300 prose-ol:text-surface-300
                      prose-li:marker:text-surface-500">
        {finalResult ? (
          <ReactMarkdown>{finalResult}</ReactMarkdown>
        ) : (
          <div className="flex items-center gap-2 text-surface-400">
            <FileText className="w-4 h-4" />
            <span>Loading result...</span>
          </div>
        )}
      </div>
    </div>
  );
};
