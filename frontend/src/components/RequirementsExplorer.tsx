import React, { useMemo, useState } from 'react';
import { Search, Quote, Ban, CheckCircle2, AlertTriangle, CircleSlash } from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import type { RequirementStatus } from '../types/brief';

export const RequirementsExplorer: React.FC = () => {
  const { currentAnalysis } = useBrief();
  const [query, setQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | RequirementStatus | 'excluded'>('all');

  const allItems = useMemo(() => {
    if (!currentAnalysis) return [];
    return [
      ...currentAnalysis.confirmed,
      ...currentAnalysis.unclear,
      ...currentAnalysis.missing,
    ];
  }, [currentAnalysis]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return allItems.filter((item) => {
      if (statusFilter === 'excluded' && !item.is_exclusion) return false;
      if (
        statusFilter !== 'all' &&
        statusFilter !== 'excluded' &&
        (item.status !== statusFilter || item.is_exclusion)
      ) {
        return false;
      }
      if (!q) return true;
      return (
        item.title.toLowerCase().includes(q) ||
        item.explanation.toLowerCase().includes(q) ||
        (item.evidence || '').toLowerCase().includes(q) ||
        item.category.toLowerCase().includes(q)
      );
    });
  }, [allItems, query, statusFilter]);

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
              { id: 'all', label: `All (${allItems.length})` },
              { id: 'confirmed', label: 'Explicit' },
              { id: 'unclear', label: 'Unclear / Conditional' },
              { id: 'missing', label: 'Pending / Missing' },
              { id: 'excluded', label: 'Excluded' },
            ] as const
          ).map((f) => (
            <button
              key={f.id}
              onClick={() => setStatusFilter(f.id)}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${
                statusFilter === f.id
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
              <th className="py-3.5 px-5">Status</th>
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
              filtered.map((item) => {
                const conf = item.confidence ?? 85;
                return (
                  <tr key={item.id} className="hover:bg-[#F7F8FC]/60 dark:hover:bg-white/5">
                    <td className="py-3.5 px-5 align-top whitespace-nowrap">
                      {item.is_exclusion ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-slate-600 dark:text-slate-300">
                          <Ban className="h-3.5 w-3.5" /> Excluded
                        </span>
                      ) : item.status === 'confirmed' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-emerald-700 dark:text-emerald-300">
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#48D6AE]" /> Confirmed
                        </span>
                      ) : item.status === 'unclear' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-[#6557F5] dark:text-[#A78BFA]">
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-500" /> Unclear
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-bold text-rose-600 dark:text-rose-400">
                          <CircleSlash className="h-3.5 w-3.5" /> Missing
                        </span>
                      )}
                    </td>
                    <td className="py-3.5 px-5 align-top max-w-xs">
                      <p className="font-bold text-[#10152B] dark:text-white">{item.title}</p>
                      <p className="text-xs text-[#747B91] dark:text-slate-400 mt-0.5">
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
