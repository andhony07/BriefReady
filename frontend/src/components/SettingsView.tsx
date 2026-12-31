import React from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Server, Shield, Trash2, RefreshCw, Sun, Moon } from 'lucide-react';
import { clearAllHistory, fetchHealth, fetchHistory } from '../services/api';
import { useTheme } from '../context/ThemeContext';
import { useBrief } from '../context/BriefContext';

export const SettingsView: React.FC = () => {
  const queryClient = useQueryClient();
  const { theme, toggleTheme } = useTheme();
  const { resetActiveAnalysis } = useBrief();

  const healthQuery = useQuery({ queryKey: ['health'], queryFn: fetchHealth });
  const isDemoMode = Boolean(healthQuery.data?.demo_mode);
  const historyQuery = useQuery({
    queryKey: ['history'],
    queryFn: () => fetchHistory(),
    enabled: !healthQuery.isLoading && !isDemoMode,
  });

  const health = healthQuery.data;
  const count = historyQuery.data?.length ?? 0;

  const handleClear = async () => {
    try {
      await clearAllHistory();
      resetActiveAnalysis();
      queryClient.invalidateQueries({ queryKey: ['history'] });
      toast.success('SQLite history cleared.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to clear history.');
    }
  };

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
          Configuration
        </p>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
          Settings
        </h1>
      </div>

      {/* Appearance */}
      <div className="br-card p-6 flex items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-[#6557F5]/10 text-[#6557F5] flex items-center justify-center">
            {theme === 'dark' ? <Sun className="h-5 w-5 text-amber-400" /> : <Moon className="h-5 w-5" />}
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#10152B] dark:text-white">Appearance Theme</h2>
            <p className="text-xs text-[#747B91] dark:text-slate-400">
              Current theme: <strong className="capitalize">{theme}</strong>
            </p>
          </div>
        </div>
        <button
          onClick={toggleTheme}
          className="rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-4 py-2 text-xs font-semibold text-[#20243A] dark:text-slate-200 hover:border-[#6557F5]/50"
        >
          Switch to {theme === 'dark' ? 'Light' : 'Dark'}
        </button>
      </div>

      {/* API Health */}
      <div className="br-card p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="h-10 w-10 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 flex items-center justify-center shrink-0">
            <Server className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#10152B] dark:text-white">
              FastAPI Backend &amp; Engine
            </h2>
            <p className="text-xs text-[#747B91] dark:text-slate-400 mt-0.5">
              Status:{' '}
              <strong className={health ? 'text-emerald-600 dark:text-emerald-300' : 'text-rose-600'}>
                {health ? `Online (${health.version})` : 'Unreachable'}
              </strong>
            </p>
            {health?.engine && (
              <p className="text-xs text-[#747B91] dark:text-slate-400 mt-0.5">
                Engine mode: <code>{health.engine.mode}</code> ({health.engine.provider})
              </p>
            )}
          </div>
        </div>
        <button
          onClick={() => healthQuery.refetch()}
          className="inline-flex items-center gap-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-4 py-2 text-xs font-semibold text-[#20243A] dark:text-slate-200 hover:border-[#6557F5]/50"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Recheck
        </button>
      </div>

      {/* Data */}
      <div className="br-card p-6 space-y-4">
        <div className="flex items-start gap-3">
          <div className="h-10 w-10 rounded-xl bg-[#6557F5]/10 text-[#6557F5] flex items-center justify-center shrink-0">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#10152B] dark:text-white">
              {isDemoMode ? 'Public Demo Mode — No Shared Storage' : 'Local SQLite Storage'}
            </h2>
            <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1 leading-relaxed">
              {isDemoMode
                ? 'This deployment runs in public demo mode. Analyses are processed in memory for your current session and are not saved to a shared database. Uploaded documents are extracted in memory only.'
                : 'Analysis results and edited briefs are stored locally in SQLite so your history persists across reloads. Uploaded documents are extracted in memory only and never saved to disk.'}
            </p>
          </div>
        </div>
        {!isDemoMode && (
          <div className="flex items-center justify-between pt-3 border-t border-[#E7E9F1] dark:border-[#1E2542]">
            <span className="text-xs text-[#747B91] dark:text-slate-400">
              Saved records: <strong className="text-[#20243A] dark:text-white">{count}</strong>
            </span>
            <button
              onClick={handleClear}
              disabled={count === 0}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/40 px-3.5 py-2 text-xs font-semibold text-rose-700 dark:text-rose-300 disabled:opacity-40"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear All History
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
