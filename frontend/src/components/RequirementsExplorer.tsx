import React, { useMemo, useState } from 'react';
import { Search, Quote, Ban, CheckCircle2, AlertTriangle, CircleSlash } from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import type { RequirementClassification, RequirementItem } from '../types/brief';

/**
 * Resolve a single authoritative classification for both Phase 5 records and
 * legacy saved analyses that predate the `classification` field.
 */
function resolveClassification(item: RequirementItem): RequirementClassification {
  if (item.is_exclusion || item.classification === 'excluded') return 'excluded';
  if (item.classification === 'inferred') return 'inferred';
  if (item.classification === 'explicit') return 'explicit';
  if (item.classification === 'pending') return 'pending';
  // Legacy fallback (no `classification` field present)
  if (item.status === 'confirmed') return 'explicit';
  return 'pending';
}

export const RequirementsExplorer: React.FC = () => {
  const { currentAnalysis } = useBrief();
  const [query, setQuery] = useState('');
  const [classFilter, setClassFilter] = useState<'all' | RequirementClassification>('all');

  const classifiedItems = useMemo(() => {
    if (!currentAnalysis) return [];
    const combined = [
      ...currentAnalysis.confirmed,
      ...currentAnalysis.unclear,
      ...currentAnalysis.missing,
    ];
    return combined.map((item) => ({
      item,
      resolved: resolveClassification(item),
    }));
  }, [currentAnalysis]);

  const counts = useMemo(() => {
    const c = { all: classifiedItems.length, explicit: 0, inferred: 0, pending: 0, excluded: 0 };
    for (const entry of classifiedItems) {
      c[entry.resolved] += 1;
    }
    return c;
  }, [classifiedItems]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return classifiedItems.filter(({ item, resolved }) => {
      if (classFilter !== 'all' && resolved !== classFilter) return false;
      if (!q) return true;
      return (
        item.title.toLowerCase().includes(q) ||
        item.explanation.toLowerCase().includes(q) ||
        (item.evidence || '').toLowerCase().includes(q) ||
        item.category.toLowerCase().includes(q)
      );
    });
  }, [classifiedItems, query, classFilter]);

  if (!currentAnalysis) {
    return <EmptyAnalysisState pageName="Requirements Explorer" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
          Requirements Explorer
        </p>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
          Audit Every Extracted Item
        </h1>
        <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
          Search, filter by classification, and inspect confidence scores and original evidence.
        </p>
      </div>

      {/* Filter Bar */}
      <div className="br-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="relative flex-1 max-w-md">
          <Search className="h-4 w-4 text-[#747B91] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search title, evidence, or category..."
            className="br-input w-full pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          {(
            [
              { id: 'all', label: `All (${counts.all})` },
              { id: 'explicit', label: `Explicit (${counts.explicit})` },
              { id: 'inferred', label: `Inferred (${counts.inferred})` },
              { id: 'pending', label: `Pending (${counts.pending})` },
              { id: 'excluded', label: `Excluded (${counts.excluded})` },
            ] as const
          ).map((f) => (
            <button
              key={f.id}
              onClick={() => setClassFilter(f.id)}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold whitespace-nowrap transition-colors ${
                classFilter === f.id
                  ? 'bg-[#10152B] dark:bg-[#6557F5] text-white'
                  : 'bg-[#F7F8FC] dark:bg-[#192040] text-[#747B91] dark:text-slate-300 hover:text-[#20243A] dark:hover:text-white'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </div>

      {/* Results Table */}
      <div className="br-card overflow-x-auto">
        <table className="w-full text-left border-collapse min-w-[700px]">
          <thead>
            <tr className="border-b border-[#E7E9F1] dark:border-[#1E2542] text-[11px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400">
              <th className="py-3.5 px-5">Classification</th>
              <th className="py-3.5 px-5">Requirement</th>
              <th className="py-3.5 px-5">Evidence</th>
              <th className="py-3.5 px-5">Category</th>
              <th className="py-3.5 px-5">Confidence</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E7E9F1] dark:divide-[#1E2542] text-sm">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={5} className="py-10 text-center text-xs text-[#747B91]">
                  No requirements match your search or filter.
                </td>
              </tr>
            ) : (
              filtered.map(({ item, resolved }) => {
                const conf = item.confidence ?? 85;
                return (
                  <tr key={item.id} className="hover:bg-[#F7F8FC]/60 dark:hover:bg-white/5">
                    <td className="py-3.5 px-5 align-top whitespace-nowrap">
                      {resolved === 'excluded' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-600 dark:text-slate-300">
                          <Ban className="h-3.5 w-3.5" /> Excluded
                        </span>
                      ) : resolved === 'inferred' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-sky-700 dark:text-sky-300">
                          <AlertTriangle className="h-3.5 w-3.5 text-sky-500" /> Inferred
                        </span>
                      ) : resolved === 'explicit' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700 dark:text-emerald-300">
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#48D6AE]" /> Explicit
                        </span>
                      ) : item.status === 'unclear' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-[#6557F5] dark:text-[#A78BFA]">
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-500" /> Pending (Unclear)
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-rose-600 dark:text-rose-400">
                          <CircleSlash className="h-3.5 w-3.5" /> Pending (Missing)
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-5 align-top max-w-xs">
                      <p className="font-bold text-[#10152B] dark:text-white">{item.title}</p>
                      <p className="text-xs text-[#747B91] dark:text-slate-400 mt-0.5 leading-relaxed">
                        {item.explanation}
                      </p>
                    </td>
                    <td className="py-3.5 px-5 align-top max-w-xs">
                      {item.evidence ? (
                        <span className="inline-flex items-start gap-1 text-xs text-[#20243A] dark:text-slate-200">
                          <Quote className="h-3 w-3 text-[#6557F5] shrink-0 mt-0.5" />
                          &ldquo;{item.evidence}&rdquo;
                        </span>
                      ) : (
                        <span className="text-xs font-semibold text-rose-500">To be confirmed</span>
                      )}
                    </td>
                    <td className="py-3.5 px-5 align-top whitespace-nowrap">
                      <span className="rounded-md bg-[#F7F8FC] dark:bg-[#192040] px-2 py-0.5 text-[11px] font-semibold capitalize text-[#747B91] dark:text-slate-300">
                        {item.category.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="py-3.5 px-5 align-top whitespace-nowrap w-40">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 flex-1 rounded-full bg-[#E7E9F1] dark:bg-[#1E2542] overflow-hidden">
                          <div
                            className="h-full rounded-full gradient-accent"
                            style={{ width: `${conf}%` }}
                          />
                        </div>
                        <span className="text-xs font-bold text-[#20243A] dark:text-slate-200">
                          {conf}%
                        </span>
                      </div>
                      {item.confidence_reason && (
                        <p className="text-[10px] text-[#747B91] dark:text-slate-400 mt-1 whitespace-normal leading-tight">
                          {item.confidence_reason}
                        </p>
                      )}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};
