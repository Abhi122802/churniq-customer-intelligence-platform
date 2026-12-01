import { useState, useEffect } from 'react';
import apiService from '../services/api';

export const useApiHealth = () => {
  const [health, setHealth] = useState<{ status: string; environment?: string } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    const fetchHealth = async () => {
      try {
        const res = await apiService.getHealth();
        if (mounted) setHealth(res);
      } catch {
        if (mounted) setHealth(null);
      } finally {
        if (mounted) setLoading(false);
      }
    };
    fetchHealth();
    const timer = setInterval(fetchHealth, 30000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, []);

  return { health, loading };
};
