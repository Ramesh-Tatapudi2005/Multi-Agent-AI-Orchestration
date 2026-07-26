/** Shared TypeScript types for the frontend. */

export interface TaskCreateRequest {
  prompt: string;
}

export interface TaskCreateResponse {
  task_id: string;
  status: string;
  message: string;
}

export interface AgentEvent {
  id: string;
  agent_name: string;
  event_type: string;
  payload: Record<string, unknown>;
  message: string | null;
  created_at: string;
}

export interface TaskStatusResponse {
  id: string;
  prompt: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED';
  final_result: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  events: AgentEvent[];
}

export interface TaskListResponse {
  tasks: TaskStatusResponse[];
  total: number;
}

export interface WebSocketMessage {
  type: 'catch_up' | 'live';
  event: {
    task_id: string;
    agent_name: string;
    event_type: string;
    payload: Record<string, unknown>;
    message: string | null;
    timestamp: string;
  };
}

export type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error';

export interface TimelineEvent {
  id: string;
  agentName: string;
  eventType: string;
  message: string;
  timestamp: string;
  payload: Record<string, unknown>;
  isLive: boolean;
}
