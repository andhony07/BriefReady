import React from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import {
  FilePlus2,
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  CircleSlash,
  Sparkles,
  History,
  FileText,
  RefreshCw,
  AlertCircle,
} from 'lucide-react';
import { fetchHealth, fetchHistory, fetchSampleExamples } from '../services/api';
import { FALLBACK_EXAMPLES } from '../data/examples';
import { useBrief } from '../context/BriefContext';

export const DashboardOverview: React.FC = () => {
  const navigate = useNavigate();
  const { runAnalysis, loadSavedAnalysis, currentAnalysis } = useBrief();

  const healthQuery = useQuery({ queryKey: ['health'], queryFn: fetchHealth });
  const isDemoMode = Boolean(healthQuery.data?.demo_mode);

  const historyQuery = useQuery({
    queryKey: ['history'],
    queryFn: () => fetchHistory(),
    enabled: !healthQuery.isLoading && !isDemoMode,
  });

  const examplesQuery = useQuery({
    queryKey: ['examples'],
    queryFn: fetchSampleExamples,
  });

  const metricsUnavailable = historyQuery.isError || isDemoMode;
  const metricsLoading = healthQuery.isLoading || (!isDemoMode && historyQuery.isLoading);
  const records = historyQuery.data ?? [];
  const examples = (examplesQuery.data && examplesQuery.data.length > 0) ? examplesQuery.data : FALLBACK_EXAMPLES;

  const totalConfirmed = records.reduce((s, r) => s + r.confirmed_count, 0);
  const totalUnclear = records.reduce((s, r) => s + r.unclear_count, 0);
  const totalMissing = records.reduce((s, r) => s + r.missing_count, 0);
  const avgClarity =
    records.length > 0
      ? Math.round(records.reduce((s, r) => s + r.clarity_score, 0) / records.length)
      : 0;

  const formatMetric = (value: number) => {
    if (metricsUnavailable) return '—';
    if (metricsLoading) return '…';
    return String(value);
  };

  const chartData = records
    .slice(0, 6)
    .reverse()
    .map((r, i) => ({
      shortName: `#${i + 1} ${r.project_type.replace(/ website| application/gi, '')}`,
      fullTitle: r.title,
      clarity: r.clarity_score,
      Confirmed: r.confirmed_count,
      Unclear: r.unclear_count,
      Missing: r.missing_count,
    }));

  const handleOpenRecord = async (id: string) => {
    const loaded = await loadSavedAnalysis(id);
    if (loaded) navigate('/results');
  };

  const handleRunExample = async (text: string) => {
    const res = await runAnalysis(text);
    if (res) navigate('/results');
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
            Dashboard
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            BriefReady Command Center
          </h1>
          <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
            {isDemoMode
              ? 'Public demo mode — analyse briefs in memory without saving to a shared database.'
              : 'Real metrics aggregated from your SQLite analysis history.'}
          </p>
        </div>
        <button
          onClick={() => navigate('/analyze')}
          className="inline-flex items-center justify-center gap-2 rounded-xl gradient-accent px-5 py-2.5 text-sm font-semibold text-white shadow-glow hover:opacity-95 transition-all shrink-0"
        >
          <FilePlus2 className="h-4 w-4" />
          New Analysis
        </button>
      </div>

      {/* Active Analysis Quick Resume */}
      {currentAnalysis && (
        <div className="br-card px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 border-[#6557F5]/30 bg-[#6557F5]/5 dark:bg-[#6557F5]/10">
          <div className="min-w-0">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#6557F5] dark:text-[#A78BFA]">
              Active Blueprint · v{currentAnalysis.analysis_version ?? 1}
            </p>
            <p className="text-sm font-bold text-[#10152B] dark:text-white truncate">
              {currentAnalysis.project_overview.title}
            </p>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <button
              onClick={() => navigate('/questions')}
              className="rounded-xl border border-[#E7E9F1] dark:border-[#262F54] bg-white dark:bg-[#11162C] px-3.5 py-2 text-xs font-semibold text-[#10152B] dark:text-white hover:border-[#6557F5]/50"
            >
              Clarifications
            </button>
            <button
              onClick={() => navigate('/results')}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-3.5 py-2 text-xs font-semibold text-white hover:opacity-90"
            >
              Open Results
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* History Fetch Error Banner */}
      {historyQuery.isError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200 dark:border-rose-800/60 bg-rose-50 dark:bg-rose-950/40 px-5 py-3.5 text-sm text-rose-800 dark:text-rose-200"
        >
          <span className="inline-flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            Could not load saved metrics from the backend.
          </span>
          <button
            onClick={() => historyQuery.refetch()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-300 dark:border-rose-700 px-3 py-1 text-xs font-semibold hover:bg-rose-100 dark:hover:bg-rose-900/40"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="br-card p-5" data-testid="kpi-saved-analyses">
          <div className="flex items-center justify-between text-xs font-semibold text-[#747B91] dark:text-slate-400 mb-2">
            <span>Saved Analyses</span>
            <FileText className="h-4 w-4 text-[#6557F5]" />
          </div>
          <p className="text-3xl font-extrabold text-[#10152B] dark:text-white">
            {formatMetric(records.length)}
          </p>
          <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
            {metricsUnavailable ? (
              <span>Unavailable</span>
            ) : (
              <>
                Avg clarity:{' '}
                <strong className="text-[#6557F5] dark:text-[#A78BFA]">
                  {metricsLoading ? '…' : `${avgClarity}%`}
                </strong>
              </>
            )}
          </p>
        </div>

        <div className="br-card p-5" data-testid="kpi-confirmed">
          <div className="flex items-center justify-between text-xs font-semibold text-emerald-700 dark:text-emerald-300 mb-2">
            <span>Confirmed</span>
            <CheckCircle2 className="h-4 w-4 text-[#48D6AE]" />
          </div>
          <p className="text-3xl font-extrabold text-[#10152B] dark:text-white">
            {formatMetric(totalConfirmed)}
          </p>
          <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
            {metricsUnavailable ? 'Unavailable' : 'Evidence-backed facts'}
          </p>
        </div>

        <div className="br-card p-5" data-testid="kpi-unclear">
          <div className="flex items-center justify-between text-xs font-semibold text-[#6557F5] dark:text-[#A78BFA] mb-2">
            <span>Unclear</span>
            <AlertTriangle className="h-4 w-4 text-amber-500" />
          </div>
          <p className="text-3xl font-extrabold text-[#10152B] dark:text-white">
            {formatMetric(totalUnclear)}
          </p>
          <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
            {metricsUnavailable ? 'Unavailable' : 'Ambiguous phrases'}
          </p>
        </div>

        <div className="br-card p-5" data-testid="kpi-missing">
          <div className="flex items-center justify-between text-xs font-semibold text-rose-600 dark:text-rose-400 mb-2">
            <span>Missing</span>
            <CircleSlash className="h-4 w-4 text-rose-500" />
          </div>
          <p className="text-3xl font-extrabold text-[#10152B] dark:text-white">
            {formatMetric(totalMissing)}
          </p>
          <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
            {metricsUnavailable ? 'Unavailable' : 'To be confirmed'}
          </p>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid lg:grid-cols-12 gap-6">
        {/* Chart & History */}
        <div className="lg:col-span-7 space-y-6">
          <div className="br-card p-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-base font-bold text-[#10152B] dark:text-white">
                  Requirement Breakdown Trend
                </h2>
                <p className="text-xs text-[#747B91] dark:text-slate-400">
                  Confirmed vs. Unclear vs. Missing across recent analyses
                </p>
              </div>
            </div>

            {chartData.length === 0 ? (
              <div className="h-52 flex flex-col items-center justify-center text-center rounded-xl border border-dashed border-[#E7E9F1] dark:border-[#262F54] p-6">
                <Sparkles className="h-7 w-7 text-[#6557F5] mb-2" />
                <p className="text-sm font-semibold text-[#10152B] dark:text-white">
                  No chart data yet
                </p>
                <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
                  Analyse a brief to populate real classification metrics.
                </p>
              </div>
            ) : (
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 10, right: 12, left: -18, bottom: 26 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E7E9F1" opacity={0.45} />
                    <XAxis
                      dataKey="shortName"
                      tick={{ fontSize: 11, fill: '#747B91' }}
                      interval={0}
                      angle={-15}
                      textAnchor="end"
                      height={44}
                    />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#747B91' }} />
                    <Tooltip
                      content={({ active, payload }) => {
                        if (!active || !payload?.length) return null;
                        const row = payload[0].payload as {
                          fullTitle: string;
                          clarity: number;
                          Confirmed: number;
                          Unclear: number;
                          Missing: number;
                        };
                        return (
                          <div className="rounded-xl bg-[#10152B] text-white px-3.5 py-2.5 shadow-xl border border-white/10 text-xs space-y-1">
                            <p className="font-bold text-white">{row.fullTitle}</p>
                            <p className="text-[#A78BFA] font-semibold">Clarity: {row.clarity}%</p>
                            <div className="flex items-center gap-3 pt-0.5">
                              <span className="text-[#48D6AE]">Confirmed: {row.Confirmed}</span>
                              <span className="text-violet-300">Unclear: {row.Unclear}</span>
                              <span className="text-rose-300">Missing: {row.Missing}</span>
                            </div>
                          </div>
                        );
                      }}
                    />
                    <Bar dataKey="Confirmed" fill="#48D6AE" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                    <Bar dataKey="Unclear" fill="#6557F5" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                    <Bar dataKey="Missing" fill="#F43F5E" radius={[4, 4, 0, 0]} isAnimationActive={false} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="br-card overflow-hidden">
            <div className="flex items-center justify-between px-6 py-4 border-b border-[#E7E9F1] dark:border-[#1E2542]">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-[#6557F5]" />
                <h2 className="text-base font-bold text-[#10152B] dark:text-white">
                  Recent Analyses
                </h2>
              </div>
              <button
                onClick={() => navigate('/history')}
                className="text-xs font-semibold text-[#6557F5] dark:text-[#A78BFA] hover:underline"
              >
                View all
              </button>
            </div>

            {isDemoMode ? (
              <div
                data-testid="recent-analyses-demo"
                className="p-8 text-center space-y-2.5"
              >
                <p className="text-sm font-semibold text-[#10152B] dark:text-white">
                  Public Demo Mode — Session Only
                </p>
                <p className="text-xs text-[#747B91] dark:text-slate-400 max-w-md mx-auto">
                  Shared analysis history is disabled to protect visitor privacy. Run an analysis
                  to review, edit, and export your brief within this session.
                </p>
                <button
                  onClick={() => navigate('/analyze')}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
                >
                  Start Analysis
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : historyQuery.isLoading ? (
              <div className="p-8 text-center text-xs text-[#747B91] dark:text-slate-400">
                Loading recent analyses...
              </div>
            ) : historyQuery.isError ? (
              <div
                role="alert"
                data-testid="recent-analyses-error"
                className="p-8 text-center space-y-3"
              >
                <AlertCircle className="h-6 w-6 text-rose-500 mx-auto" />
                <p className="text-sm font-semibold text-[#10152B] dark:text-white">
                  Failed to load recent analyses
                </p>
                <p className="text-xs text-[#747B91] dark:text-slate-400">
                  {historyQuery.error instanceof Error
                    ? historyQuery.error.message
                    : 'Unable to reach the analysis history service.'}
                </p>
                <button
                  type="button"
                  data-testid="recent-analyses-retry"
                  onClick={() => historyQuery.refetch()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Retry
                </button>
              </div>
            ) : records.length === 0 ? (
              <div className="p-8 text-center space-y-3">
                <p className="text-sm font-semibold text-[#10152B] dark:text-white">
                  Your history is empty
                </p>
                <p className="text-xs text-[#747B91] dark:text-slate-400">
                  Run your first brief analysis or pick a sample request to get started.
                </p>
                <button
                  onClick={() => navigate('/analyze')}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-4 py-2 text-xs font-semibold text-white hover:opacity-90"
                >
                  Start Analysis
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <div className="divide-y divide-[#E7E9F1] dark:divide-[#1E2542]">
                {records.slice(0, 5).map((r) => (
                  <button
                    key={r.id}
                    onClick={() => handleOpenRecord(r.id)}
                    className="w-full text-left px-6 py-3.5 hover:bg-[#F7F8FC] dark:hover:bg-white/5 transition-colors flex items-center justify-between gap-4"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2 mb-0.5">
                        <span className="text-xs font-bold text-[#10152B] dark:text-white truncate">
                          {r.title}
                        </span>
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#10152B] dark:bg-[#29265F] text-white shrink-0">
                          v{r.analysis_version ?? 1}
                        </span>
                        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#6557F5]/10 text-[#6557F5] dark:text-[#A78BFA] shrink-0">
                          {r.clarity_score}%
                        </span>
                        <span className="text-[10px] font-semibold uppercase text-[#747B91] dark:text-slate-400 shrink-0">
                          {r.parent_analysis_id ? 'Refined' : 'Original'}
                        </span>
                      </div>
                      <p className="text-xs text-[#747B91] dark:text-slate-400 truncate">
                        {r.request_preview}
                      </p>
                    </div>
                    <ArrowRight className="h-4 w-4 text-[#747B91] shrink-0" />
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Sample Launcher */}
        <div className="lg:col-span-5 br-card overflow-hidden h-fit">
          <div className="px-6 py-4 border-b border-[#E7E9F1] dark:border-[#1E2542]">
            <h2 className="text-base font-bold text-[#10152B] dark:text-white">
              Quick Demo Requests
            </h2>
            <p className="text-xs text-[#747B91] dark:text-slate-400 mt-0.5">
              {isDemoMode
                ? 'Analysed live by FastAPI · Session only (not stored)'
                : 'Analysed live by FastAPI & saved to SQLite'}
            </p>
          </div>
          <div className="p-4 space-y-2.5">
            {examples.map((ex) => (
              <button
                key={ex.id}
                onClick={() => handleRunExample(ex.request_text)}
                className="w-full text-left rounded-xl border border-[#E7E9F1] dark:border-[#262F54] p-3.5 hover:border-[#6557F5]/50 hover:bg-[#F7F8FC] dark:hover:bg-white/5 transition-all group"
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-bold text-[#10152B] dark:text-white group-hover:text-[#6557F5] dark:group-hover:text-[#A78BFA]">
                    {ex.label}
                  </span>
                  <span className="text-[10px] font-semibold uppercase tracking-wide text-[#6557F5] dark:text-[#A78BFA] bg-[#6557F5]/10 px-1.5 py-0.5 rounded whitespace-nowrap shrink-0">
                    {ex.category}
                  </span>
                </div>
                <p className="text-xs text-[#747B91] dark:text-slate-400 line-clamp-2">
                  &ldquo;{ex.request_text}&rdquo;
                </p>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
