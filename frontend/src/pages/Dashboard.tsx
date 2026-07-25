import { useTaskStore } from '../stores/taskStore';
import { useWebSocket } from '../hooks/useWebSocket';
import { TaskForm } from '../components/TaskForm';
import { Timeline } from '../components/Timeline';
import { ResultPanel } from '../components/ResultPanel';

export const Dashboard = () => {
  const { taskId } = useTaskStore();

  // Connect WebSocket when taskId is available
  useWebSocket(taskId);

  return (
    <div className="space-y-6">
      <TaskForm />
      <Timeline />
      <ResultPanel />
    </div>
  );
};
