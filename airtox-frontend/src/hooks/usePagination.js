import { useState, useEffect, useCallback } from 'react';

/**
 * Generic pagination hook for any API endpoint
 * @param {Function} apiFunction - The API function to call
 * @param {*} token - Authentication token
 * @param {number} initialPage - Starting page number
 * @param {number} initialPageSize - Items per page
 * @param {Object} extraParams - Additional parameters to pass to API
 */
export function usePagination(apiFunction, token, initialPage = 1, initialPageSize = 20, extraParams = {}) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [pagination, setPagination] = useState({
    page: initialPage,
    pageSize: initialPageSize,
    total: 0,
    totalPages: 0
  });

  const fetchData = useCallback(async (page = pagination.page, pageSize = pagination.pageSize) => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiFunction(token, { page, pageSize, ...extraParams });
      const items = res.results || res.data || res;
      setData(Array.isArray(items) ? items : []);
      setPagination({
        page: res.page || page,
        pageSize: res.page_size || pageSize,
        total: res.total || items.length || 0,
        totalPages: Math.ceil((res.total || items.length || 0) / (res.page_size || pageSize))
      });
    } catch (err) {
      setError(err.message);
      setData([]);
    } finally {
      setLoading(false);
    }
  }, [token, apiFunction, extraParams, pagination.page, pagination.pageSize]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const goToPage = (page) => {
    fetchData(page, pagination.pageSize);
  };

  const changePageSize = (pageSize) => {
    fetchData(1, pageSize); // Reset to page 1 when changing page size
  };

  const refetch = () => {
    fetchData(pagination.page, pagination.pageSize);
  };

  return {
    data,
    setData,
    loading,
    error,
    pagination,
    goToPage,
    changePageSize,
    refetch
  };
}
