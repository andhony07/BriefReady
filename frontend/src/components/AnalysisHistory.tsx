import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { Search, Trash2, ArrowRight, History, FilePlus2, FileText, AlertCircle, RefreshCw, Loader2, Shield } from 'lucide-react';
import { clearAllHistory, deleteHistoryItem, fetchHealth, fetchHistory } from '../services/api';
import { useBrief } from '../context/BriefContext';

export const AnalysisHistory: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { loadSavedAnalysis, currentAnalysis, resetActiveAnalysis } = useBrief();
  const [search, setSearch] = useState('');

  const healthQuery = useQuery({ queryKey: ['health'], queryFn: fetchHealth });
  const isDemoMode = Boolean(healthQuery.data?.demo_mode);

  const historyQuery = useQuery({
    queryKey: ['history', search],
    queryFn: () => fetchHistory(search),
    enabled: !healthQuery.isLoading && !isDemoMode,
  });

  const records = historyQuery.data ?? [];

  const handleOpen = async (id: string) => {
    const loaded = await loadSavedAnalysis(id);
    if (loaded) navigate('/results');
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteHistoryItem(id);
      if (currentAnalysis?.history_id === id) resetActiveAnalysis();
      queryClient.invalidateQueries({ queryKey: ['history'] });
      toast.success('History record deleted.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to delete record.');
    }
  };

  const handleClearAll = async () => {
    try {
      await clearAllHistory();
      resetActiveAnalysis();
      queryClient.invalidateQueries({ queryKey: ['history'] });
      toast.success('All history records cleared.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to clear history.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
            {isDemoMode ? 'Public Demo Mode' : 'SQLite Persistence'}
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            Analysis History
          </h1>
          <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
            Reopen, search, or remove previously analysed project briefs.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {!isDemoMode && records.length > 0 && (
            <button
              onClick={handleClearAll}
              className="inline-flex items-center gap-1.5 rounded-xl border border-rose-200 dark:border-rose-800 bg-rose-50 dark:bg-rose-950/40 px-3.5 py-2 text-xs font-semibold text-rose-700 dark:text-rose-300 hover:opacity-90"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear All
            </button>
          )}
          <button
            onClick={() => navigate('/analyze')}
            className="inline-flex items-center gap-1.5 rounded-xl gradient-accent px-4 py-2 text-xs font-semibold text-white shadow-sm hover:opacity-95"
          >
            <FilePlus2 className="h-3.5 w-3.5" />
            New Analysis
          </button>
        </div>
      </div>

      {isDemoMode ? (
        <div
          data-testid="demo-mode-history-banner"
          className="br-card p-10 text-center space-y-3 border-indigo-200 dark:border-indigo-800/60"
        >
          <div className="h-12 w-12 rounded-2xl bg-[#6557F5]/10 text-[#6557F5] dark:text-[#A78BFA] flex items-center justify-center mx-auto">
            <Shield className="h-6 w-6" />
          </div>
          <h2 className="text-base font-bold text-[#10152B] dark:text-white">
            Shared History Disabled in Public Demo Mode
          </h2>
          <p className="text-sm text-[#747B91] dark:text-slate-400 max-w-lg mx-auto leading-relaxed">
            To protect visitor privacy, analyses run in memory for your current browser session and
            are not saved to a shared database. You can still analyse briefs, edit outputs, and
            export Markdown, PDF, or DOCX reports.
          </p>
          <div className="pt-2">
            <button
              onClick={() => navigate('/analyze')}
              className="inline-flex items-center gap-1.5 rounded-xl gradient-accent px-5 py-2.5 text-sm font-semibold text-white shadow-sm hover:opacity-95"
            >
              <FilePlus2 className="h-4 w-4" />
              Analyse a Brief
            </button>
          </div>
        </div>
      ) : (
        <>
      {/* Search */}
      <div className="br-card p-4">
        <div className="relative max-w-md">
          <Search className="h-4 w-4 text-[#747B91] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search saved briefs by title or wording..."
            className="br-input w-full pl-9 pr-3 py-2 text-sm"
          />
        </div>
      </div>

      {/* List */}
      {historyQuery.isLoading ? (
        <div className="br-card p-12 text-center space-y-2">
          <Loader2 className="h-7 w-7 text-[#6557F5] animate-spin mx-auto" />
          <p className="text-xs text-[#747B91] dark:text-slate-400">Loading analysis history...</p>
        </div>
      ) : historyQuery.isError ? (
        <div role="alert" className="br-card p-8 text-center space-y-3 border-rose-200 dark:border-rose-800/60">
          <AlertCircle className="h-7 w-7 text-rose-500 mx-auto" />
          <p className="text-sm font-bold text-[#10152B] dark:text-white">
            Unable to load analysis history
          </p>
          <p className="text-xs text-[#747B91] dark:text-slate-400">
            {historyQuery.error instanceof Error ? historyQuery.error.message : 'Check that the FastAPI server is running.'}
          </p>
          <button
            onClick={() => historyQuery.refetch()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      ) : records.length === 0 ? (
        <div className="br-card p-12 text-center space-y-3">
          <History className="h-8 w-8 text-[#747B91] mx-auto" />
          <h3 className="text-base font-bold text-[#10152B] dark:text-white">
            No saved analyses found
          </h3>
          <p className="text-xs text-[#747B91] dark:text-slate-400">
            Run a new analysis and it will be saved automatically in SQLite.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {records.map((r) => (
            <div
              key={r.id}
              className="br-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4 hover:border-[#6557F5]/40 transition-colors"
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <h3 className="text-sm font-bold text-[#10152B] dark:text-white">{r.title}</h3>
                  <span className="rounded-full bg-[#10152B] dark:bg-[#29265F] px-2 py-0.5 text-[10px] font-bold text-white">
                    v{r.analysis_version ?? 1}
                  </span>
                  <span className="rounded-full bg-[#6557F5]/10 px-2 py-0.5 text-[10px] font-bold text-[#6557F5] dark:text-[#A78BFA]">
                    {r.clarity_score}% Clarity
                  </span>
                  <span className="rounded-full bg-slate-100 dark:bg-slate-800 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-600 dark:text-slate-300">
                    {r.effective_mode ?? 'rule_based'}
                  </span>
                  {r.parent_analysis_id ? (
                    <span className="rounded-full bg-emerald-50 dark:bg-emerald-950/50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 dark:text-emerald-300">
                      Refined
                    </span>
                  ) : (
                    <span className="rounded-full bg-sky-50 dark:bg-sky-950/50 px-2 py-0.5 text-[10px] font-semibold text-sky-700 dark:text-sky-300">
                      Original
                    </span>
                  )}
                  {r.provider_name && (
                    <span className="text-[10px] font-medium text-[#747B91] dark:text-slate-400">
                      {r.provider_name}
                    </span>
                  )}
                  {r.fallback_used && (
                    <span className="rounded-full bg-amber-100 dark:bg-amber-950/60 px-2 py-0.5 text-[10px] font-bold text-amber-800 dark:text-amber-200">
                      Fallback
                    </span>
                  )}
                  {r.source_filename && (
                    <span className="inline-flex items-center gap-1 text-[10px] font-medium text-[#747B91] dark:text-slate-400">
                      <FileText className="h-3 w-3" /> {r.source_filename}
                    </span>
                  )}
                </div>
                <p className="text-xs text-[#747B91] dark:text-slate-400 truncate">
                  &ldquo;{r.request_preview}&rdquo;
                </p>
                <div className="flex flex-wrap items-center gap-3 mt-2 text-xs">
                  <span className="text-emerald-700 dark:text-emerald-300 font-semibold">
                    {r.confirmed_count} confirmed
                  </span>
                  <span className="text-[#6557F5] dark:text-[#A78BFA] font-semibold">
                    {r.unclear_count} unclear
                  </span>
                  <span className="text-rose-600 dark:text-rose-400 font-semibold">
                    {r.missing_count} missing
                  </span>
                  <span className="text-[#747B91] dark:text-slate-500">
                    {new Date(r.created_at).toLocaleString()}
                  </span>
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                <button
                  onClick={() => handleOpen(r.id)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90"
                >
                  Open
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
                <button
                  onClick={() => handleDelete(r.id)}
                  data-testid={`delete-history-${r.id}`}
                  aria-label={`Delete ${r.title}`}
                  className="p-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] text-[#747B91] hover:text-rose-600 hover:border-rose-200 transition-colors"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
        </>
      )}
    </div>
  );
};
