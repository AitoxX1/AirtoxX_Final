export function Badge({ text, className: badgeClass }) {
  return (
    <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider ${badgeClass}`}>
      {text}
    </span>
  );
}
