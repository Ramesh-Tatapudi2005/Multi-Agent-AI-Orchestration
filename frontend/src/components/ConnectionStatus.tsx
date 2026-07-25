import { Wifi, WifiOff, Loader2 } from 'lucide-react';
import { useTaskStore } from '../stores/taskStore';

export const ConnectionStatus = () => {
  const connectionStatus = useTaskStore((s) => s.connectionStatus);

  const config = {
    connected: { icon: Wifi, color: 'text-emerald-400', bg: 'bg-emerald-500/20', label: 'Live' },
    connecting: { icon: Loader2, color: 'text-amber-400', bg: 'bg-amber-500/20', label: 'Connecting' },
    disconnected: { icon: WifiOff, color: 'text-surface-400', bg: 'bg-surface-500/20', label: 'Offline' },
    error: { icon: WifiOff, color: 'text-red-400', bg: 'bg-red-500/20', label: 'Error' },
  }[connectionStatus];

  const Icon = config.icon;

  return (
    <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-full ${config.bg}`}>
      <Icon
        className={`w-3.5 h-3.5 ${config.color} ${connectionStatus === 'connecting' ? 'animate-spin' : ''}`}
      />
      <span className={`text-xs font-medium ${config.color}`}>{config.label}</span>
    </div>
  );
};
