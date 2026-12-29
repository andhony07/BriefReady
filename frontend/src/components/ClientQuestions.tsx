import React, { useState } from 'react';
import { toast } from 'sonner';
import { Copy, Check, MessageSquareMore, Filter } from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import type { ClientQuestion, QuestionPriority } from '../types/brief';

const PRIORITY_BADGE: Record<QuestionPriority, string> = {
  high: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800',
  medium:
    'bg-violet-50 text-[#6557F5] border-violet-200 dark:bg-violet-950/50 dark:text-[#A78BFA] dark:border-violet-800',
  low: 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700',
};

export const ClientQuestions: React.FC = () => {
  const { currentAnalysis } = useBrief();
  const [filterPriority, setFilterPriority] = useState<'all' | QuestionPriority>('all');
  const [copiedAll, setCopiedAll] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  if (!currentAnalysis) {
    return <EmptyAnalysisState pageName="Client Questions" />;
  }

  const questions = currentAnalysis.client_questions;
  const visible =
    filterPriority === 'all' ? questions : questions.filter((q) => q.priority === filterPriority);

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
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
          Client Questions
        </p>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
          Prioritised Clarification Checklist
        </h1>
        <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
          Ranked by impact on scope, functionality, delivery, responsibilities, and approval.
        </p>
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
        </div>

        <button
          onClick={handleCopyAll}
          disabled={visible.length === 0}
          data-testid="copy-all-questions"
          className="inline-flex items-center gap-1.5 rounded-xl gradient-accent px-4 py-2 text-xs font-semibold text-white shadow-sm hover:opacity-95 disabled:opacity-50"
        >
          {copiedAll ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
          {copiedAll ? 'Copied All Questions' : 'Copy Questions'}
        </button>
      </div>

      {visible.length === 0 ? (
        <div className="br-card p-10 text-center space-y-2">
          <MessageSquareMore className="h-7 w-7 text-[#747B91] mx-auto" />
          <p className="text-sm font-semibold text-[#10152B] dark:text-white">
            No questions match this filter
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {visible.map((q, index) => (
            <div
              key={q.id}
              className="br-card p-5 flex items-start gap-4 hover:border-[#6557F5]/35 transition-colors"
            >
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
          ))}
        </div>
      )}
    </div>
  );
};
