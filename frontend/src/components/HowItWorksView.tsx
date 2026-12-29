import React from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, AlertTriangle, CircleSlash, Ban, ArrowRight, Cpu } from 'lucide-react';

export const HowItWorksView: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
          Methodology
        </p>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
          How BriefReady 2.0 Works
        </h1>
        <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
          Transparent rule-based NLP that preserves original wording and keeps assumptions out of
          confirmed scope.
        </p>
      </div>

      <div className="grid sm:grid-cols-2 gap-4">
        <div className="br-card p-5 space-y-2 border-emerald-200 dark:border-emerald-800/60">
          <div className="flex items-center gap-2 font-bold text-emerald-800 dark:text-emerald-300">
            <CheckCircle2 className="h-5 w-5 text-[#48D6AE]" />
            CONFIRMED
          </div>
          <p className="text-sm text-[#20243A] dark:text-slate-300 leading-relaxed">
            Explicitly stated facts quoted verbatim from the brief with confidence scores.
          </p>
        </div>

        <div className="br-card p-5 space-y-2 border-violet-200 dark:border-violet-800/60">
          <div className="flex items-center gap-2 font-bold text-[#29265F] dark:text-[#A78BFA]">
            <AlertTriangle className="h-5 w-5 text-amber-500" />
            UNCLEAR
          </div>
          <p className="text-sm text-[#20243A] dark:text-slate-300 leading-relaxed">
            Subjective, unmeasurable, or conditional phrasing flagged with concrete clarifications.
          </p>
        </div>

        <div className="br-card p-5 space-y-2 border-rose-200 dark:border-rose-800/60">
          <div className="flex items-center gap-2 font-bold text-rose-800 dark:text-rose-300">
            <CircleSlash className="h-5 w-5 text-rose-500" />
            MISSING
          </div>
          <p className="text-sm text-[#20243A] dark:text-slate-300 leading-relaxed">
            Critical scoping gaps marked &ldquo;To be confirmed&rdquo; so deadlines or features are
            never invented.
          </p>
        </div>

        <div className="br-card p-5 space-y-2">
          <div className="flex items-center gap-2 font-bold text-slate-700 dark:text-slate-200">
            <Ban className="h-5 w-5 text-slate-500" />
            NEGATION &amp; CONFLICTS
          </div>
          <p className="text-sm text-[#20243A] dark:text-slate-300 leading-relaxed">
            Exclusions like &ldquo;do not include online payment&rdquo; are kept out of deliverables
            and flagged if they create operational tensions.
          </p>
        </div>
      </div>

      <div className="br-card p-6 space-y-4">
        <div className="flex items-center gap-2 font-bold text-[#10152B] dark:text-white">
          <Cpu className="h-5 w-5 text-[#6557F5]" />
          Processing Pipeline
        </div>
        <ol className="space-y-2.5 text-sm text-[#20243A] dark:text-slate-300 list-decimal list-inside">
          <li><strong>Document Extraction:</strong> In-memory parsing for PDF, DOCX, and TXT uploads.</li>
          <li><strong>Clause &amp; Negation Analysis:</strong> Detects negated and conditional clauses cleanly.</li>
          <li><strong>Requirement &amp; Gap Classification:</strong> Extracts facts, vague terms, and missing essentials with deduplication.</li>
          <li><strong>Conflict, Roadmap &amp; Task Generation:</strong> Builds phased plans and advisory tech recommendations.</li>
          <li><strong>Persistence &amp; Export:</strong> Stores history in SQLite and exports to Markdown, PDF, and DOCX.</li>
        </ol>
        <button
          onClick={() => navigate('/analyze')}
          className="inline-flex items-center gap-2 rounded-xl gradient-accent px-5 py-2.5 text-sm font-semibold text-white shadow-glow hover:opacity-95"
        >
          Try Live Analysis
          <ArrowRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
};
