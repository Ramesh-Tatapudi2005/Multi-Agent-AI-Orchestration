import { useEffect, useRef, useCallback } from 'react';
import { useTaskStore } from '../stores/taskStore';
import type { WebSocketMessage, TimelineEvent } from '../types';

export const useWebSocket = (taskId: string | null) => {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);
  const { addEvent, setStatus, setFinalResult, setErrorMessage, setConnectionStatus } =
    useTaskStore();

  const connect = useCallback(() => {
    if (!taskId) return;

    const wsBase = import.meta.env.VITE_WS_BASE_URL || `ws://${window.location.host}`;
    const url = `${wsBase}/api/ws/${taskId}`;

    setConnectionStatus('connecting');

    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnectionStatus('connected');
    };

    ws.onmessage = (event) => {
      try {
        const data: WebSocketMessage = JSON.parse(event.data);
        const evt = data.event;

        const timelineEvent: TimelineEvent = {
          id: `${evt.event_type}-${evt.timestamp}-${Math.random()}`,
          agentName: evt.agent_name,
          eventType: evt.event_type,
          message: evt.message || `${evt.agent_name}: ${evt.event_type}`,
          timestamp: evt.timestamp,
          payload: evt.payload,
          isLive: data.type === 'live',
        };

        addEvent(timelineEvent);

        // Update status based on event type
        if (evt.event_type === 'workflow_started') {
          setStatus('RUNNING');
        } else if (evt.event_type === 'workflow_completed') {
          setStatus('COMPLETED');
          const resultLength = (evt.payload as Record<string, unknown>)?.result_length;
          if (resultLength) {
            // Will get the actual result from the status endpoint
          }
        } else if (evt.event_type === 'workflow_failed') {
          setStatus('FAILED');
          const error = (evt.payload as Record<string, unknown>)?.error as string;
          if (error) setErrorMessage(error);
        }
      } catch {
        // Ignore parse errors
      }
    };

    ws.onclose = () => {
      setConnectionStatus('disconnected');
      // Reconnect after 3 seconds if not completed/failed
      const currentStatus = useTaskStore.getState().status;
      if (currentStatus !== 'COMPLETED' && currentStatus !== 'FAILED' && currentStatus !== 'idle') {
        reconnectTimeoutRef.current = window.setTimeout(() => {
          connect();
        }, 3000);
      }
    };

    ws.onerror = () => {
      setConnectionStatus('error');
    };
  }, [taskId, addEvent, setStatus, setFinalResult, setErrorMessage, setConnectionStatus]);

  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connect]);

  return wsRef.current;
};
