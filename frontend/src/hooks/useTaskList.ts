import { useQuery } from '@tanstack/react-query';
import { listTasks } from '../api/client';

export const useTaskList = (limit: number = 50) => {
  return useQuery({
    queryKey: ['taskList', limit],
    queryFn: () => listTasks(limit),
  });
};
