import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Copy, Check, MessageSquareMore, Filter, Save, Sparkles, Loader2, RefreshCw, AlertCircle } from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import { fetchClarifications, saveClarifications } from '../services/api';
import type { ClientQuestion, QuestionPriority } from '../types/brief';

const PRIORITY_BADGE: Record<QuestionPriority, string> = {
  high: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800',
  medium:
    'bg-violet-50 text-[#6557F5] border-violet-200 dark:bg-violet-950/50 dark:text-[#A78BFA] dark:border-violet-800',
  low: 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
};

export const ClientQuestions: React.FC = () => {
  const navigate = useNavigate();
  const { currentAnalysis, refineActiveAnalysis, isAnalyzing } = useBrief();
  const [filterPriority, setFilterPriority] = useState<'all' | QuestionPriority>('all');
  const [copiedAll, setCopiedAll] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [draftAnswers, setDraftAnswers] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);
  const [loadingClarifications, setLoadingClarifications] = useState(false);
  const [clarificationsLoaded, setClarificationsLoaded] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const activeRequestIdRef = useRef(0);

  const analysisId = currentAnalysis?.history_id ?? null;

  const loadClarifications = useCallback(async (targetId: string | null) => {
    const reqId = ++activeRequestIdRef.current;
    if (!targetId) {
      setDraftAnswers({});
      setLoadError(null);
      setClarificationsLoaded(false);
      setLoadingClarifications(false);
      return;
    }
    setLoadingClarifications(true);
    setClarificationsLoaded(false);
    setLoadError(null);
    setDraftAnswers({});

    try {
      const res = await fetchClarifications(targetId);
      if (reqId !== activeRequestIdRef.current) return;
      const map: Record<string, string> = {};
      for (const item of res.clarifications) {
        map[item.question_id] = item.answer_text ?? '';
      }
      setDraftAnswers(map);
      setClarificationsLoaded(true);
    } catch (err) {
      if (reqId !== activeRequestIdRef.current) return;
      setLoadError(
        err instanceof Error ? err.message : 'Could not load saved clarification answers.'
      );
      setClarificationsLoaded(false);
    } finally {
      if (reqId === activeRequestIdRef.current) {
        setLoadingClarifications(false);
      }
    }
  }, []);

  useEffect(() => {
    loadClarifications(analysisId);
    return () => {
      // Invalidate any in-flight request when analysisId changes or component unmounts
      activeRequestIdRef.current += 1;
    };
  }, [analysisId, loadClarifications]);

  if (!currentAnalysis) {
    return <EmptyAnalysisState pageName="Client Questions" />;
  }

  const questions = currentAnalysis.client_questions;
  const visible =
    filterPriority === 'all' ? questions : questions.filter((q) => q.priority === filterPriority);

  const answeredCount = questions.filter((q) => (draftAnswers[q.id] ?? '').trim().length > 0).length;
  const unansweredCount = questions.length - answeredCount;

  const buildAnswerPayload = () =>
    questions.map((q) => ({
      question_id: q.id,
      answer_text: (draftAnswers[q.id] ?? '').trim() || null,
    }));

  const canMutate = Boolean(analysisId) && clarificationsLoaded && !loadingClarifications && !loadError;

  const handleSaveAnswers = async () => {
    if (!canMutate || !analysisId) {
      toast.error('Clarification answers must finish loading before saving.');
      return;
    }
    setSaving(true);
    try {
      const res = await saveClarifications(analysisId, buildAnswerPayload());
      toast.success(`Saved ${res.answered_count} answered / ${res.unanswered_count} unanswered.`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Failed to save answers.');
    } finally {
      setSaving(false);
    }
  };

  const handleRefine = async () => {
    if (!canMutate) {
      toast.error('Clarification answers must finish loading before refining.');
      return;
    }
    if (answeredCount === 0) {
      toast.error('Answer at least one clarification question before refining.');
      return;
    }
    const refined = await refineActiveAnalysis(buildAnswerPayload());
    if (refined) navigate('/results');
  };

  const handleCopyAll = async () => {
    const formatted = visible
      .map((q, idx) => `${idx + 1}. [${q.category} · ${q.priority.toUpperCase()}] ${q.question}`)
      .join('\n');
    try {
      await navigator.clipboard.writeText(formatted);
      setCopiedAll(true);
      toast.success(`Copied ${visible.length} client question(s).`);
      setTimeout(() => setCopiedAll(false), 2000);
    } catch {
      toast.error('Clipboard permission denied.');
    }
  };

  const handleCopyOne = async (q: ClientQuestion) => {
    try {
      await navigator.clipboard.writeText(q.question);
      setCopiedId(q.id);
      toast.success('Question copied.');
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      toast.error('Clipboard permission denied.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
            Client Questions &amp; Clarifications · v{currentAnalysis.analysis_version ?? 1}
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            Prioritised Clarification Checklist
          </h1>
          <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
            Answer questions below and create a refined analysis version. Original brief is never
            overwritten.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={handleSaveAnswers}
            disabled={saving || !canMutate}
            data-testid="save-clarifications"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] bg-white dark:bg-[#11162C] px-4 py-2 text-xs font-semibold text-[#10152B] dark:text-white hover:border-[#6557F5]/50 disabled:opacity-50"
          >
            {saving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5 text-[#48D6AE]" />}
            Save Answers
          </button>
          <button
            type="button"
            onClick={handleRefine}
            disabled={isAnalyzing || !canMutate || answeredCount === 0}
            data-testid="refine-brief-btn"
            className="inline-flex items-center gap-1.5 rounded-xl gradient-accent px-4 py-2 text-xs font-semibold text-white shadow-glow hover:opacity-95 disabled:opacity-50"
          >
            {isAnalyzing ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5" />}
            Refine Brief (New Version)
          </button>
        </div>
      </div>

      <div className="br-card px-5 py-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <Filter className="h-4 w-4 text-[#747B91]" />
          {(['all', 'high', 'medium', 'low'] as const).map((level) => (
            <button
              key={level}
              onClick={() => setFilterPriority(level)}
              className={`rounded-full px-3 py-1 text-xs font-semibold capitalize transition-colors ${
                filterPriority === level
                  ? 'bg-[#10152B] dark:bg-[#6557F5] text-white'
                  : 'bg-[#F7F8FC] dark:bg-[#192040] text-[#747B91] dark:text-slate-300'
              }`}
            >
              {level === 'all' ? `All (${questions.length})` : level}
            </button>
          ))}
          <span className="ml-2 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
            {answeredCount} answered
          </span>
          <span className="text-xs text-[#747B91] dark:text-slate-400">
            · {unansweredCount} unanswered
          </span>
        </div>

        <button
          onClick={handleCopyAll}
          disabled={visible.length === 0}
          data-testid="copy-all-questions"
          className="inline-flex items-center gap-1.5 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-3.5 py-2 text-xs font-semibold text-[#10152B] dark:text-white hover:border-[#6557F5]/50 disabled:opacity-50"
        >
          {copiedAll ? <Check className="h-3.5 w-3.5 text-[#48D6AE]" /> : <Copy className="h-3.5 w-3.5" />}
          {copiedAll ? 'Copied All Questions' : 'Copy Questions'}
        </button>
      </div>

      {loadError && (
        <div
          role="alert"
          data-testid="clarifications-error"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200 dark:border-rose-800/60 bg-rose-50 dark:bg-rose-950/40 px-4 py-3 text-xs text-rose-800 dark:text-rose-200"
        >
          <span className="inline-flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {loadError} Editing and saving are disabled to prevent overwriting saved answers.
          </span>
          <button
            type="button"
            onClick={() => loadClarifications(analysisId)}
            className="inline-flex items-center gap-1 rounded-lg border border-rose-300 dark:border-rose-700 px-2.5 py-1 font-semibold hover:bg-rose-100 dark:hover:bg-rose-900/40"
          >
            <RefreshCw className="h-3 w-3" />
            Retry
          </button>
        </div>
      )}

      {loadingClarifications && (
        <p className="text-xs text-[#747B91] dark:text-slate-400">
          Loading saved clarification answers...
        </p>
      )}

      {visible.length === 0 ? (
        <div className="br-card p-10 text-center space-y-2">
          <MessageSquareMore className="h-7 w-7 text-[#747B91] mx-auto" />
          <p className="text-sm font-semibold text-[#10152B] dark:text-white">
            No questions match this filter
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {visible.map((q, index) => {
            const val = draftAnswers[q.id] ?? '';
            const isAnswered = val.trim().length > 0;
            return (
              <div
                key={q.id}
                className="br-card p-5 space-y-3 hover:border-[#6557F5]/35 transition-colors"
              >
                <div className="flex items-start gap-4">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#6557F5]/10 text-xs font-extrabold text-[#6557F5] dark:text-[#A78BFA] shrink-0">
                    {index + 1}
                  </div>
                  <div className="flex-1 min-w-0 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-[#F7F8FC] dark:bg-[#192040] border border-[#E7E9F1] dark:border-[#262F54] px-2.5 py-0.5 text-[11px] font-semibold text-[#29265F] dark:text-slate-200">
                        {q.category}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${PRIORITY_BADGE[q.priority]}`}
                      >
                        {q.priority} priority
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                          isAnswered
                            ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300'
                            : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400'
                        }`}
                      >
                        {isAnswered ? 'Answered' : 'Unanswered'}
                      </span>
                    </div>
                    <p className="text-sm sm:text-base font-semibold text-[#10152B] dark:text-white">
                      {q.question}
                    </p>
                    <p className="text-xs text-[#747B91] dark:text-slate-400">
                      Why it matters: {q.rationale}
                    </p>
                  </div>
                  <button
                    onClick={() => handleCopyOne(q)}
                    className="p-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] text-[#747B91] hover:text-[#6557F5] shrink-0"
                    aria-label={`Copy question ${index + 1}`}
                  >
                    {copiedId === q.id ? (
                      <Check className="h-4 w-4 text-[#48D6AE]" />
                    ) : (
                      <Copy className="h-4 w-4" />
                    )}
                  </button>
                </div>

                {analysisId && (
                  <div className="pl-12">
                    <textarea
                      rows={2}
                      disabled={!canMutate}
                      data-testid={`answer-input-${q.id}`}
                      value={val}
                      onChange={(e) =>
                        setDraftAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                      }
                      placeholder={
                        loadingClarifications
                          ? 'Loading saved clarification answers...'
                          : loadError
                          ? 'Editing disabled until saved answers load successfully.'
                          : "Optional: enter the client's explicit clarification answer..."
                      }
                      className="br-input w-full px-3 py-2 text-xs sm:text-sm disabled:opacity-60 disabled:cursor-not-allowed"
                    />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
