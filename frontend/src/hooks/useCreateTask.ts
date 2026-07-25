import { useMutation } from '@tanstack/react-query';
import { createTask } from '../api/client';
import type { TaskCreateRequest } from '../types';

export const useCreateTask = () => {
  return useMutation({
    mutationFn: (data: TaskCreateRequest) => createTask(data),
  });
};
