import { Wind } from 'lucide-react';

export function Logo({ collapsed = false }) {
  return (
    <div className={`flex items-center gap-2.5 font-black tracking-tighter ${collapsed ? 'justify-center' : ''}`}>
      <div className="bg-gradient-to-br from-emerald-400 to-emerald-600 p-2 rounded-xl shadow-lg shadow-emerald-200">
        <Wind size={20} className="text-white" />
      </div>
      {!collapsed && (
        <span className="text-xl">
          <span className="text-emerald-500">Air</span>
          <span className="text-slate-800">ToxX</span>
        </span>
      )}
    </div>
  );
}
