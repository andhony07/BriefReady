import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';
import {
  CheckCircle2,
  AlertTriangle,
  CircleSlash,
  Ban,
  Quote,
  ArrowRight,
  FileText,
  ListChecks,
  MessageSquareMore,
  Map,
  SearchCheck,
  ShieldAlert,
  Info,
} from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import type { ConflictItem, RequirementItem } from '../types/brief';

const CLASS_BADGE: Record<string, string> = {
  explicit:
    'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800',
  inferred:
    'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/50 dark:text-sky-300 dark:border-sky-800',
  pending:
    'bg-violet-50 text-[#6557F5] border-violet-200 dark:bg-violet-950/50 dark:text-[#A78BFA] dark:border-violet-800',
  excluded:
    'bg-slate-100 text-slate-700 border-slate-200 dark:bg-slate-800 dark:text-slate-200 dark:border-slate-700',
};

const ISSUE_META: Record<
  NonNullable<ConflictItem['issue_type']>,
  { label: string; badge: string; card: string; icon: React.ComponentType<{ className?: string }> }
> = {
  contradiction: {
    label: 'Contradiction',
    badge: 'bg-rose-100 text-rose-800 dark:bg-rose-950/70 dark:text-rose-200',
    card: 'border-rose-300 dark:border-rose-800/60 bg-rose-50/70 dark:bg-rose-950/30',
    icon: ShieldAlert,
  },
  scope_tension: {
    label: 'Scope Tension',
    badge: 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-200',
    card: 'border-amber-300 dark:border-amber-800/60 bg-amber-50/70 dark:bg-amber-950/30',
    icon: AlertTriangle,
  },
  missing_clarification: {
    label: 'Pending Clarification',
    badge: 'bg-violet-100 text-[#29265F] dark:bg-violet-950/70 dark:text-violet-200',
    card: 'border-violet-200 dark:border-violet-800/60 bg-violet-50/60 dark:bg-violet-950/25',
    icon: Info,
  },
};

const ReqCard: React.FC<{ item: RequirementItem }> = ({ item }) => {
  const isExclusion = Boolean(item.is_exclusion || item.classification === 'excluded');
  const cls = item.classification || (isExclusion ? 'excluded' : item.status === 'confirmed' ? 'explicit' : 'pending');

  return (
    <div className="rounded-xl border border-[#E7E9F1] dark:border-[#1E2542] bg-white dark:bg-[#0E1326] p-4 space-y-2.5">
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2 min-w-0">
          {isExclusion ? (
            <Ban className="h-4 w-4 text-slate-500 shrink-0 mt-0.5" />
          ) : item.status === 'confirmed' ? (
            <CheckCircle2 className="h-4 w-4 text-[#48D6AE] shrink-0 mt-0.5" />
          ) : item.status === 'unclear' ? (
            <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
          ) : (
            <CircleSlash className="h-4 w-4 text-rose-500 shrink-0 mt-0.5" />
          )}
          <h4 className="text-sm font-bold text-[#10152B] dark:text-white leading-snug">
            {item.title}
          </h4>
        </div>
        <span
          className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase whitespace-nowrap ${
            CLASS_BADGE[cls] || CLASS_BADGE.pending
          }`}
        >
          {cls}
        </span>
      </div>

      <p className="text-xs text-[#20243A] dark:text-slate-300 leading-relaxed max-w-prose">
        {item.explanation}
      </p>

      {item.evidence ? (
        <div className="flex items-start gap-1.5 rounded-lg bg-[#F7F8FC] dark:bg-[#131936] px-2.5 py-2 text-xs">
          <Quote className="h-3.5 w-3.5 text-[#6557F5] shrink-0 mt-0.5" />
          <span className="text-[#20243A] dark:text-slate-200 leading-relaxed">
            &ldquo;{item.evidence}&rdquo;
          </span>
        </div>
      ) : (
        <p className="text-xs font-semibold text-rose-600 dark:text-rose-400">To be confirmed</p>
      )}

      <div className="flex items-center justify-between gap-2 pt-0.5 text-[11px] text-[#747B91] dark:text-slate-400">
        <span className="truncate" title={item.confidence_reason}>
          {item.confidence_reason || 'Rule-based match confidence'}
        </span>
        <span className="font-bold text-[#20243A] dark:text-slate-200 shrink-0">
          {item.confidence ?? 85}%
        </span>
      </div>

      {item.suggestion && item.status === 'unclear' && (
        <p className="text-[11px] text-[#6557F5] dark:text-[#A78BFA] bg-[#6557F5]/5 rounded-lg px-2.5 py-1.5 leading-relaxed">
          Suggestion: {item.suggestion}
        </p>
      )}
    </div>
  );
};

export const AnalysisResults: React.FC = () => {
  const navigate = useNavigate();
  const { currentAnalysis, editedBrief } = useBrief();

  if (!currentAnalysis || !editedBrief) {
    return <EmptyAnalysisState pageName="Analysis Results" />;
  }

  const { summary, confirmed, unclear, missing, conflicts, engine_metadata } = currentAnalysis;
  const aiSuggestions = currentAnalysis.ai_suggestions ?? [];
  const aiDisagreements = currentAnalysis.ai_disagreements ?? [];
  const rejectedFindings = currentAnalysis.rejected_ai_findings ?? [];

  const contradictions = conflicts.filter((c) => c.issue_type === 'contradiction');
  const tensions = conflicts.filter((c) => c.issue_type === 'scope_tension');
  const clarifications = conflicts.filter(
    (c) => !c.issue_type || c.issue_type === 'missing_clarification'
  );

  const pieData = [
    { name: 'Confirmed', value: summary.confirmed_count, color: '#48D6AE' },
    { name: 'Unclear', value: summary.unclear_count, color: '#6557F5' },
    { name: 'Missing', value: summary.missing_count, color: '#F43F5E' },
  ].filter((d) => d.value > 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA]">
              Analysis Results
            </p>
            <span className="rounded-full bg-[#10152B] dark:bg-[#29265F] text-white px-2 py-0.5 text-[10px] font-bold">
              v{currentAnalysis.analysis_version ?? 1}
            </span>
            {currentAnalysis.parent_analysis_id && (
              <span className="rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 px-2 py-0.5 text-[10px] font-bold uppercase">
                Refined Version
              </span>
            )}
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            {editedBrief.title}
          </h1>
          {currentAnalysis.source_filename && (
            <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
              Source document: {currentAnalysis.source_filename}
            </p>
          )}
        </div>
        <button
          onClick={() => navigate('/brief')}
          className="inline-flex items-center gap-2 rounded-xl gradient-accent px-4 py-2.5 text-sm font-semibold text-white shadow-glow hover:opacity-95 shrink-0"
        >
          Open Brief Editor
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>

      {/* Execution Metadata Strip */}
      {engine_metadata && (
        <div
          data-testid="engine-metadata-strip"
          className="br-card px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 text-xs"
        >
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="rounded-full bg-[#10152B] dark:bg-[#29265F] text-white px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wide">
              Mode: {engine_metadata.requested_mode}
            </span>
            <span className="rounded-full bg-[#6557F5]/10 text-[#6557F5] dark:text-[#A78BFA] px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wide">
              Effective: {engine_metadata.effective_mode}
            </span>
            <span className="font-semibold text-[#20243A] dark:text-slate-200">
              Provider: <span className="text-[#6557F5] dark:text-[#A78BFA]">{engine_metadata.provider}</span>
              {engine_metadata.model ? ` (${engine_metadata.model})` : ''}
            </span>
            {engine_metadata.provider_fallback_used && (
              <span className="rounded-full bg-indigo-100 text-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-200 px-2.5 py-0.5 text-[10px] font-bold uppercase">
                Provider Fallback
              </span>
            )}
            {engine_metadata.fallback_used && (
              <span className="rounded-full bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-200 px-2.5 py-0.5 text-[10px] font-bold uppercase">
                Mode Fallback
              </span>
            )}
            {engine_metadata.enrichment_attempted && (
              <span
                className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                  engine_metadata.enrichment_succeeded
                    ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
                }`}
              >
                Enrichment: {engine_metadata.enrichment_succeeded ? 'Applied' : 'Unavailable'}
              </span>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#747B91] dark:text-slate-400">
            <span>Verified: {engine_metadata.evidence_verified_count}</span>
            <span>Rejected: {engine_metadata.evidence_rejected_count}</span>
            <span>{engine_metadata.latency_ms} ms</span>
          </div>
          {engine_metadata.fallback_reason && (
            <p className="w-full text-[11px] text-amber-700 dark:text-amber-300">
              Fallback note: {engine_metadata.fallback_reason}
            </p>
          )}
        </div>
      )}

      {/* Original request & Clarity Donut */}
      <div className="grid lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 br-card p-6 flex flex-col justify-between gap-4">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400 mb-1.5">
              Original Client Request (Preserved)
            </p>
            <p className="text-sm sm:text-base font-medium text-[#20243A] dark:text-slate-100 leading-relaxed">
              &ldquo;{currentAnalysis.original_request}&rdquo;
            </p>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1">
            <div className="rounded-xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800/60 p-3">
              <p className="text-[10px] font-bold uppercase text-emerald-800 dark:text-emerald-300">
                Explicit
              </p>
              <p className="text-2xl font-extrabold text-[#10152B] dark:text-white">
                {summary.explicit_count ?? confirmed.filter((c) => !c.is_exclusion).length}
              </p>
            </div>
            <div className="rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 p-3">
              <p className="text-[10px] font-bold uppercase text-slate-700 dark:text-slate-300">
                Excluded
              </p>
              <p className="text-2xl font-extrabold text-[#10152B] dark:text-white">
                {summary.excluded_count ?? summary.exclusions_count}
              </p>
            </div>
            <div className="rounded-xl bg-violet-50 dark:bg-violet-950/40 border border-violet-200 dark:border-violet-800/60 p-3">
              <p className="text-[10px] font-bold uppercase text-[#29265F] dark:text-[#A78BFA]">
                Pending
              </p>
              <p className="text-2xl font-extrabold text-[#10152B] dark:text-white">
                {summary.pending_count ?? summary.unclear_count + summary.missing_count}
              </p>
            </div>
            <div className="rounded-xl bg-sky-50 dark:bg-sky-950/40 border border-sky-200 dark:border-sky-800/60 p-3">
              <p className="text-[10px] font-bold uppercase text-sky-800 dark:text-sky-300">
                Inferred Tasks
              </p>
              <p className="text-2xl font-extrabold text-[#10152B] dark:text-white">
                {summary.inferred_count ?? 0}
              </p>
            </div>
          </div>
        </div>

        <div className="lg:col-span-4 br-card p-5 flex items-center gap-4">
          <div className="h-36 w-36 shrink-0">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  dataKey="value"
                  innerRadius={42}
                  outerRadius={60}
                  paddingAngle={3}
                  isAnimationActive={false}
                >
                  {pieData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400">
              Clarity Score
            </p>
            <p className="text-3xl font-extrabold text-[#10152B] dark:text-white">
              {summary.clarity_score}%
            </p>
            <p className="text-xs font-semibold text-[#6557F5] dark:text-[#A78BFA]">
              {summary.clarity_label}
            </p>
            <p className="text-[11px] text-[#747B91] dark:text-slate-400">
              {contradictions.length} contradiction · {tensions.length} tension ·{' '}
              {clarifications.length} clarification
            </p>
          </div>
        </div>
      </div>

      {/* Distinct Issue Detection Panels */}
      {conflicts.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-xs font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400">
            Detected Issues &amp; Clarifications ({conflicts.length})
          </h2>
          <div className="grid md:grid-cols-2 gap-3.5">
            {conflicts.map((issue) => {
              const type = issue.issue_type || 'missing_clarification';
              const meta = ISSUE_META[type];
              const Icon = meta.icon;
              return (
                <div key={issue.id} className={`rounded-2xl border p-4 space-y-2 ${meta.card}`}>
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-start gap-2">
                      <Icon className="h-4 w-4 shrink-0 mt-0.5 text-[#10152B] dark:text-white" />
                      <h3 className="text-sm font-bold text-[#10152B] dark:text-white leading-snug">
                        {issue.title}
                      </h3>
                    </div>
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase whitespace-nowrap ${meta.badge}`}>
                      {meta.label}
                    </span>
                  </div>
                  <p className="text-xs text-[#20243A] dark:text-slate-200 leading-relaxed">
                    {issue.description}
                  </p>
                  {issue.reason && (
                    <p className="text-[11px] text-[#747B91] dark:text-slate-300 leading-relaxed">
                      <strong>Why detected:</strong> {issue.reason}
                    </p>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Hybrid AI Enrichment Transparency Panels */}
      {(aiSuggestions.length > 0 || aiDisagreements.length > 0 || rejectedFindings.length > 0) && (
        <div className="grid md:grid-cols-3 gap-4">
          {aiSuggestions.length > 0 && (
            <div className="br-card p-5 space-y-2.5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-sky-700 dark:text-sky-300">
                AI Suggestions ({aiSuggestions.length})
              </h3>
              <ul className="space-y-2 text-xs">
                {aiSuggestions.map((s, idx) => (
                  <li key={idx} className="rounded-lg bg-[#F7F8FC] dark:bg-[#0D1124] p-2.5 space-y-1">
                    <p className="font-bold text-[#10152B] dark:text-white">{s.title}</p>
                    <p className="text-[#747B91] dark:text-slate-400">{s.description}</p>
                    <p className="text-[11px] text-[#6557F5] dark:text-[#A78BFA]">&ldquo;{s.evidence}&rdquo;</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {aiDisagreements.length > 0 && (
            <div className="br-card p-5 space-y-2.5 border-amber-300 dark:border-amber-800/60">
              <h3 className="text-xs font-bold uppercase tracking-wider text-amber-700 dark:text-amber-300">
                AI Disagreements ({aiDisagreements.length})
              </h3>
              <ul className="space-y-2 text-xs">
                {aiDisagreements.map((d, idx) => (
                  <li key={idx} className="rounded-lg bg-amber-50/70 dark:bg-amber-950/30 p-2.5 space-y-1">
                    <p className="font-bold text-[#10152B] dark:text-white">{d.title}</p>
                    <p className="text-[#747B91] dark:text-slate-300">{d.explanation}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {rejectedFindings.length > 0 && (
            <div className="br-card p-5 space-y-2.5 border-rose-200 dark:border-rose-800/60">
              <h3 className="text-xs font-bold uppercase tracking-wider text-rose-700 dark:text-rose-300">
                Rejected AI Findings ({rejectedFindings.length})
              </h3>
              <ul className="space-y-2 text-xs">
                {rejectedFindings.map((r, idx) => (
                  <li key={idx} className="rounded-lg bg-rose-50/70 dark:bg-rose-950/30 p-2.5 space-y-1">
                    <p className="font-bold text-[#10152B] dark:text-white">{r.title}</p>
                    <p className="text-rose-700 dark:text-rose-300">{r.reason}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Quick Navigation Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {[
          { to: '/requirements', label: 'Explorer', icon: SearchCheck },
          { to: '/brief', label: 'Brief Editor', icon: FileText },
          { to: '/deliverables', label: 'Deliverables', icon: ListChecks },
          { to: '/questions', label: 'Questions', icon: MessageSquareMore },
          { to: '/roadmap', label: 'Roadmap', icon: Map },
        ].map((link) => {
          const Icon = link.icon;
          return (
            <button
              key={link.to}
              onClick={() => navigate(link.to)}
              className="br-card px-4 py-3 flex items-center justify-center gap-2 text-xs font-bold text-[#10152B] dark:text-white hover:border-[#6557F5]/50 hover:text-[#6557F5] dark:hover:text-[#A78BFA] transition-colors"
            >
              <Icon className="h-4 w-4" />
              {link.label}
            </button>
          );
        })}
      </div>

      {/* Three-column breakdown */}
      <div className="grid lg:grid-cols-3 gap-5">
        <div className="space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300 flex items-center gap-2 px-1">
            <span className="h-2.5 w-2.5 rounded-full bg-[#48D6AE]" />
            Confirmed &amp; Excluded ({confirmed.length})
          </h3>
          {confirmed.length === 0 ? (
            <div className="br-card p-6 text-center text-xs text-[#747B91]">No confirmed items.</div>
          ) : (
            confirmed.map((item) => <ReqCard key={item.id} item={item} />)
          )}
        </div>

        <div className="space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-[#6557F5] dark:text-[#A78BFA] flex items-center gap-2 px-1">
            <span className="h-2.5 w-2.5 rounded-full bg-[#6557F5]" />
            Unclear / Conditional ({unclear.length})
          </h3>
          {unclear.length === 0 ? (
            <div className="br-card p-6 text-center text-xs text-[#747B91]">No unclear items.</div>
          ) : (
            unclear.map((item) => <ReqCard key={item.id} item={item} />)
          )}
        </div>

        <div className="space-y-3">
          <h3 className="text-xs font-bold uppercase tracking-wider text-rose-700 dark:text-rose-300 flex items-center gap-2 px-1">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-500" />
            Missing / Pending ({missing.length})
          </h3>
          {missing.length === 0 ? (
            <div className="br-card p-6 text-center text-xs text-emerald-600">All core fields present.</div>
          ) : (
            missing.map((item) => <ReqCard key={item.id} item={item} />)
          )}
        </div>
      </div>
    </div>
  );
};
