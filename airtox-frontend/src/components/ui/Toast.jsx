import { useState, useEffect, useCallback } from 'react';
import { CheckCircle, XCircle, AlertTriangle } from 'lucide-react';

let toastIdCounter = 0;

export function useToast() {
  const [toasts, setToasts] = useState([]);

  const removeToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id));
  }, []);

  const showToast = useCallback((message, type = 'success') => {
    const id = ++toastIdCounter;
    setToasts(prev => [...prev, { id, message, type }]);
    setTimeout(() => removeToast(id), 3500);
  }, [removeToast]);

  return { toasts, showToast, removeToast };
}

const ICONS = {
  success: CheckCircle,
  error: XCircle,
  warning: AlertTriangle,
  info: CheckCircle,
};

const STYLES = {
  success: 'bg-emerald-600 border-emerald-700',
  error: 'bg-red-600 border-red-700',
  warning: 'bg-amber-600 border-amber-700',
  info: 'bg-blue-600 border-blue-700',
};

export function ToastContainer({ toasts, onRemove }) {
  return (
    <div className="fixed bottom-6 right-6 z-[9999] flex flex-col gap-3">
      {toasts.map(toast => {
        const Icon = ICONS[toast.type] || ICONS.success;
        return (
          <div
            key={toast.id}
            className={`${STYLES[toast.type] || STYLES.success} text-white px-5 py-3 rounded-2xl shadow-2xl flex items-center gap-3 min-w-[300px] max-w-md animate-slide-up border`}
          >
            <Icon size={18} className="flex-shrink-0" />
            <p className="text-sm font-semibold flex-1">{toast.message}</p>
            <button onClick={() => onRemove(toast.id)} className="text-white/60 hover:text-white transition-colors">
              <XCircle size={16} />
            </button>
          </div>
        );
      })}
    </div>
  );
}
