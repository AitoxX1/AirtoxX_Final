import { useState, useEffect, useCallback } from 'react';
import * as violationsApi from '../api/violations';

export function useViolations(token, initialPage = 1, initialPageSize = 20) {
  const [violations, setViolations] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [pagination, setPagination] = useState({
    page: initialPage,
    pageSize: initialPageSize,
    total: 0,
    totalPages: 0
  });

  const fetchViolations = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const res = await violationsApi.getViolations(token, null, null, page, pageSize);
      setViolations(res.results || res);
      setPagination({
        page: res.page || page,
        pageSize: res.page_size || pageSize,
        total: res.total || 0,
        totalPages: Math.ceil((res.total || 0) / (res.page_size || pageSize))
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [token, pagination.page, pagination.pageSize]);

  useEffect(() => {
    fetchViolations();
  }, [fetchViolations]);

  const goToPage = (page) => {
    fetchViolations(page, pagination.pageSize);
  };

  const changePageSize = (pageSize) => {
    fetchViolations(1, pageSize); // Reset to page 1 when changing page size
  };

  return {
    violations, setViolations, loading, error, refetch: fetchViolations,
    pagination, goToPage, changePageSize
  };
}

export function useAppeals(token, initialPage = 1, initialPageSize = 20) {
  const [appeals, setAppeals] = useState([]);
  const [loading, setLoading] = useState(false);
  const [pagination, setPagination] = useState({
    page: initialPage,
    pageSize: initialPageSize,
    total: 0,
    totalPages: 0
  });

  const fetchAppeals = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!token) return;
    setLoading(true);
    try {
      const res = await violationsApi.getAppeals(token, page, pageSize);
      setAppeals(res.results || res);
      setPagination({
        page: res.page || page,
        pageSize: res.page_size || pageSize,
        total: res.total || 0,
        totalPages: Math.ceil((res.total || 0) / (res.page_size || pageSize))
      });
    } catch (err) {
      console.error('Error fetching appeals:', err);
    } finally {
      setLoading(false);
    }
  }, [token, pagination.page, pagination.pageSize]);

  useEffect(() => {
    fetchAppeals();
  }, [fetchAppeals]);

  const goToPage = (page) => {
    fetchAppeals(page, pagination.pageSize);
  };

  const changePageSize = (pageSize) => {
    fetchAppeals(1, pageSize);
  };

  return { appeals, setAppeals, loading, refetch: fetchAppeals, pagination, goToPage, changePageSize };
}
