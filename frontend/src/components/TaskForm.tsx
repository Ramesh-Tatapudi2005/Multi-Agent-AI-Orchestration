import { useState } from 'react';
import { Send, Sparkles } from 'lucide-react';
import { useCreateTask } from '../hooks/useCreateTask';
import { useTaskStore } from '../stores/taskStore';

export const TaskForm = () => {
  const [input, setInput] = useState('');
  const { setTaskId, setStatus, setPrompt, reset, isSubmitting, setIsSubmitting } = useTaskStore();
  const createTask = useCreateTask();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isSubmitting) return;

    reset();
    setIsSubmitting(true);
    setPrompt(input.trim());

    try {
      const result = await createTask.mutateAsync({ prompt: input.trim() });
      setTaskId(result.task_id);
      setStatus('PENDING');
    } catch {
      setStatus('FAILED');
    } finally {
      setIsSubmitting(false);
    }
  };

  const examples = [
    "What's the weather in Tokyo and London? Compare the temperatures.",
    "Search for the latest developments in quantum computing and summarize.",
    "Calculate the compound interest on $10,000 at 5% for 10 years, then search for current savings account rates.",
  ];

  return (
    <div className="glass-card p-8 animate-fade-in">
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2.5 bg-gradient-to-br from-brand-500 to-purple-500 rounded-xl shadow-lg shadow-brand-500/20">
          <Sparkles className="w-5 h-5 text-white" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-surface-100">Multi-Agent AI</h2>
          <p className="text-sm text-surface-400">Ask anything — agents will collaborate to find the answer</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask me anything... e.g., What's the weather in Paris?"
          className="input-field min-h-[120px] font-normal text-base leading-relaxed"
          disabled={isSubmitting}
          rows={4}
        />

        <div className="flex items-center justify-between gap-4">
          <p className="text-xs text-surface-500">
            Powered by Planner → Researcher → Writer agents
          </p>
          <button
            type="submit"
            disabled={!input.trim() || isSubmitting}
            className="btn-primary flex items-center gap-2 text-sm"
          >
            {isSubmitting ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Processing...
              </>
            ) : (
              <>
                <Send className="w-4 h-4" />
                Run Agents
              </>
            )}
          </button>
        </div>
      </form>

      {/* Example Prompts */}
      <div className="mt-6 pt-6 border-t border-surface-700/50">
        <p className="text-xs text-surface-500 mb-3 font-medium uppercase tracking-wider">Try an example</p>
        <div className="grid gap-2">
          {examples.map((ex, i) => (
            <button
              key={i}
              onClick={() => setInput(ex)}
              className="text-left text-sm text-surface-300 hover:text-brand-300 
                         px-4 py-2.5 rounded-lg hover:bg-surface-800/60 
                         transition-all duration-200 border border-transparent hover:border-surface-700/50"
            >
              <span className="text-surface-500 mr-2">→</span>
              {ex}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};
