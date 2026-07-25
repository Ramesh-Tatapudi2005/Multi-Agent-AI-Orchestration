import { create } from 'zustand';
import type { TimelineEvent, ConnectionStatus } from '../types';

interface TaskState {
  taskId: string | null;
  prompt: string;
  status: 'idle' | 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  events: TimelineEvent[];
  finalResult: string | null;
  errorMessage: string | null;
  connectionStatus: ConnectionStatus;
  isSubmitting: boolean;

  setTaskId: (id: string) => void;
  setPrompt: (prompt: string) => void;
  setStatus: (status: TaskState['status']) => void;
  addEvent: (event: TimelineEvent) => void;
  setFinalResult: (result: string) => void;
  setErrorMessage: (error: string) => void;
  setConnectionStatus: (status: ConnectionStatus) => void;
  setIsSubmitting: (submitting: boolean) => void;
  reset: () => void;
}

const initialState = {
  taskId: null,
  prompt: '',
  status: 'idle' as const,
  events: [],
  finalResult: null,
  errorMessage: null,
  connectionStatus: 'disconnected' as ConnectionStatus,
  isSubmitting: false,
};

export const useTaskStore = create<TaskState>((set) => ({
  ...initialState,

  setTaskId: (id) => set({ taskId: id }),
  setPrompt: (prompt) => set({ prompt }),
  setStatus: (status) => set({ status }),
  addEvent: (event) =>
    set((state) => ({
      events: [...state.events, event],
    })),
  setFinalResult: (result) => set({ finalResult: result }),
  setErrorMessage: (error) => set({ errorMessage: error }),
  setConnectionStatus: (status) => set({ connectionStatus: status }),
  setIsSubmitting: (submitting) => set({ isSubmitting: submitting }),
  reset: () => set(initialState),
}));
