import axios from 'axios';
import type { TaskCreateRequest, TaskCreateResponse, TaskStatusResponse, TaskListResponse } from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export const apiClient = axios.create({
  baseURL: `${API_BASE}/api`,
  headers: { 'Content-Type': 'application/json' },
  timeout: 10000,
});

export const createTask = async (data: TaskCreateRequest): Promise<TaskCreateResponse> => {
  const response = await apiClient.post<TaskCreateResponse>('/tasks', data);
  return response.data;
};

export const getTaskStatus = async (taskId: string): Promise<TaskStatusResponse> => {
  const response = await apiClient.get<TaskStatusResponse>(`/tasks/${taskId}`);
  return response.data;
};

export const listTasks = async (limit: number = 50): Promise<TaskListResponse> => {
  const response = await apiClient.get<TaskListResponse>(`/tasks`, { params: { limit } });
  return response.data;
};
