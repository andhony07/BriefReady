import React from 'react';
import { useNavigate } from 'react-router-dom';
import { FilePlus2, History, Sparkles } from 'lucide-react';

interface EmptyAnalysisStateProps {
  pageName: string;
}

export const EmptyAnalysisState: React.FC<EmptyAnalysisStateProps> = ({ pageName }) => {
  const navigate = useNavigate();

  return (
    <div className="br-card p-10 sm:p-14 text-center max-w-xl mx-auto mt-10 space-y-5">
      <div className="mx-auto h-14 w-14 rounded-2xl bg-[#6557F5]/10 text-[#6557F5] dark:text-[#A78BFA] flex items-center justify-center">
        <Sparkles className="h-7 w-7" />
      </div>
      <div className="space-y-2">
        <h2 className="text-xl font-bold text-[#10152B] dark:text-white">
          No Active Brief Selected
        </h2>
        <p className="text-sm text-[#747B91] dark:text-slate-400">
          Run a new request analysis or open a saved record from history to inspect{' '}
          <strong className="text-[#20243A] dark:text-slate-200">{pageName}</strong>.
        </p>
      </div>
      <div className="flex flex-wrap items-center justify-center gap-3 pt-1">
        <button
          onClick={() => navigate('/analyze')}
          className="inline-flex items-center gap-2 rounded-xl gradient-accent px-5 py-2.5 text-sm font-semibold text-white shadow-glow hover:opacity-95 transition-opacity"
        >
          <FilePlus2 className="h-4 w-4" />
          New Analysis
        </button>
        <button
          onClick={() => navigate('/history')}
          className="inline-flex items-center gap-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-5 py-2.5 text-sm font-semibold text-[#20243A] dark:text-slate-200 hover:border-[#6557F5]/40 transition-colors"
        >
          <History className="h-4 w-4" />
          Browse History
        </button>
      </div>
    </div>
  );
};
