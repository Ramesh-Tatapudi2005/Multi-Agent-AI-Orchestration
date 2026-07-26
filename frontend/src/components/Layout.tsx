import { Bot } from 'lucide-react';
import { ConnectionStatus } from './ConnectionStatus';
import { useTaskStore } from '../stores/taskStore';

export const Layout = ({ children }: { children: React.ReactNode }) => {
  const { taskId } = useTaskStore();

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="sticky top-0 z-50 backdrop-blur-xl bg-surface-950/80 border-b border-surface-800/50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-brand-500 to-purple-600 rounded-xl shadow-lg shadow-brand-500/20">
              <Bot className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold gradient-text">Multi-Agent AI</h1>
              <p className="text-xs text-surface-500">Orchestration System</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {taskId && <ConnectionStatus />}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-6">
        {children}
      </main>

      {/* Footer */}
      <footer className="border-t border-surface-800/30 mt-12">
        <div className="max-w-7xl mx-auto px-6 py-6 text-center">
          <p className="text-xs text-surface-600">
            Built with FastAPI • LangGraph • React • PostgreSQL • Redis • Celery
          </p>
        </div>
      </footer>
    </div>
  );
};
