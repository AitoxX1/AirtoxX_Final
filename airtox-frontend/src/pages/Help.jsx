import { HelpCircle, ChevronRight, Phone, Mail } from 'lucide-react';

const faqs = [
  { q: 'How are the fines calculated?', a: 'Fines are based on the duration of the breach and the percentage exceeding PEQS limits. The formula is: PKR 10,000 × (% over limit) × days active. Critical violations carry a 2× multiplier.' },
  { q: 'What if my sensor is malfunctioning?', a: 'Report it immediately via the Sensor Management tab. Automated fines are paused for documented maintenance windows. Failure to report malfunctions may result in additional penalties.' },
  { q: 'How can I appeal a ticket?', a: 'Factory owners have 48 hours to submit an appeal with supporting evidence. Go to My Violations → select the ticket → click Appeal. Upload sensor calibration logs, maintenance records, or any relevant documentation.' },
  { q: 'What are PEQS limits?', a: 'Punjab Environmental Quality Standards define maximum allowed concentrations: PM2.5 ≤75 µg/m³ (warning) / 150 µg/m³ (critical), CO2 ≤500 PPM / 700 PPM, CO ≤9 PPM / 35 PPM, VOC ≤5 mg/m³ / 10 mg/m³.' },
  { q: 'How often is data updated?', a: 'Sensor readings are transmitted every 30 seconds. The dashboard updates in real-time using live data streams. Historical data is retained for 5 years per EPA regulation.' },
];

export default function HelpPage() {
  return (
    <div className="p-8 space-y-6">
      <div>
        <h1 className="text-2xl font-black text-slate-800">Help & FAQ</h1>
        <p className="text-slate-400 text-sm mt-0.5">Find answers to common questions</p>
      </div>

      <div className="bg-white rounded-2xl border border-slate-100 shadow-sm">
        <div className="p-6 border-b border-slate-100">
          <h3 className="font-black text-slate-800 flex items-center gap-2"><HelpCircle size={18} /> Frequently Asked Questions</h3>
        </div>
        <div className="divide-y divide-slate-50">
          {faqs.map((f, i) => (
            <div key={i} className="p-6 hover:bg-slate-50/50 transition-colors cursor-pointer group">
              <div className="flex items-start gap-4">
                <div className="w-8 h-8 bg-emerald-100 rounded-lg flex items-center justify-center text-emerald-600 font-black text-sm flex-shrink-0">
                  {i + 1}
                </div>
                <div className="flex-1">
                  <h4 className="font-black text-slate-800 text-sm">{f.q}</h4>
                  <p className="text-sm text-slate-500 mt-2 leading-relaxed">{f.a}</p>
                </div>
                <ChevronRight size={16} className="text-slate-300 flex-shrink-0 mt-1 group-hover:text-emerald-400 transition-colors" />
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="bg-gradient-to-br from-emerald-50 to-emerald-100 p-8 rounded-2xl border border-emerald-200 flex items-center gap-6">
        <div className="bg-emerald-500 text-white p-4 rounded-2xl shadow-lg shadow-emerald-200 flex-shrink-0">
          <HelpCircle size={28} />
        </div>
        <div>
          <h4 className="font-black text-emerald-900">Still need help?</h4>
          <p className="text-emerald-700 text-sm mt-1">Contact our 24/7 technical helpdesk</p>
          <div className="flex flex-wrap gap-4 mt-3">
            <div className="flex items-center gap-2 text-emerald-800 text-sm font-bold">
              <Phone size={14} /> 042-99212223
            </div>
            <div className="flex items-center gap-2 text-emerald-800 text-sm font-bold">
              <Mail size={14} /> support@epa.punjab.gov.pk
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
