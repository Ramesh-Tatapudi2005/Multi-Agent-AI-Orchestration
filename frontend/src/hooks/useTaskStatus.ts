import { useQuery } from '@tanstack/react-query';
import { getTaskStatus } from '../api/client';

export const useTaskStatus = (taskId: string | null) => {
  return useQuery({
    queryKey: ['taskStatus', taskId],
    queryFn: () => getTaskStatus(taskId!),
    enabled: !!taskId,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (data?.status === 'COMPLETED' || data?.status === 'FAILED') return false;
      return 5000;
    },
  });
};
