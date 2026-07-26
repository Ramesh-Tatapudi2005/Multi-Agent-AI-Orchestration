import { useTaskStore } from '../stores/taskStore';
import { useWebSocket } from '../hooks/useWebSocket';
import { TaskForm } from '../components/TaskForm';
import { Timeline } from '../components/Timeline';
import { ResultPanel } from '../components/ResultPanel';
import { TaskHistory } from '../components/TaskHistory';

export const Dashboard = () => {
  const { taskId } = useTaskStore();

  // Connect WebSocket when taskId is available
  useWebSocket(taskId);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
      {/* Sidebar */}
      <div className="lg:col-span-4 lg:sticky lg:top-24 h-auto lg:h-[calc(100vh-8rem)]">
        <TaskHistory />
      </div>
      
      {/* Main Content */}
      <div className="lg:col-span-8 space-y-6">
        <TaskForm />
        <Timeline />
        <ResultPanel />
      </div>
    </div>
  );
};
