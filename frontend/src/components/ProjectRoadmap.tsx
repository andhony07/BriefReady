import React from 'react';
import { CalendarClock, CheckCircle2, Layers, Cpu, CircleSlash, GitBranch } from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';

const TASK_CLASS_BADGE: Record<string, string> = {
  explicit:
    'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800',
  inferred:
    'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-950/50 dark:text-sky-300 dark:border-sky-800',
  pending:
    'bg-violet-50 text-[#6557F5] border-violet-200 dark:bg-violet-950/50 dark:text-[#A78BFA] dark:border-violet-800',
};

export const ProjectRoadmap: React.FC = () => {
  const { currentAnalysis } = useBrief();

  if (!currentAnalysis) {
    return <EmptyAnalysisState pageName="Project Roadmap" />;
  }

  const { roadmap, development_tasks, tech_recommendations } = currentAnalysis;

  return (
    <div className="space-y-7">
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
          Project Roadmap
        </p>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
          Phased Execution Blueprint
        </h1>
        <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
          Four-stage delivery roadmap with explicit task provenance and dependencies. Timelines
          stay &ldquo;To be confirmed&rdquo; unless stated by the client.
        </p>
      </div>

      {/* 4-Stage Roadmap */}
      <div className="grid md:grid-cols-2 gap-5">
        {roadmap.map((phase, idx) => (
          <div key={phase.id} className="br-card p-6 space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <span className="text-[11px] font-bold uppercase tracking-wider text-[#6557F5] dark:text-[#A78BFA]">
                  Stage 0{idx + 1} · {phase.task_count ?? phase.deliverables.length} task(s)
                </span>
                <h2 className="text-lg font-bold text-[#10152B] dark:text-white mt-0.5">
                  {phase.name.replace(/^Phase \d+:\s*/, '')}
                </h2>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-[#F7F8FC] dark:bg-[#192040] border border-[#E7E9F1] dark:border-[#262F54] px-2.5 py-1 text-[11px] font-semibold text-[#747B91] dark:text-slate-300 shrink-0">
                <CalendarClock className="h-3 w-3 text-[#6557F5]" />
                {phase.timing_label}
              </span>
            </div>

            <p className="text-xs text-[#747B91] dark:text-slate-400 leading-relaxed">
              {phase.goal}
            </p>

            {phase.dependencies && phase.dependencies.length > 0 && (
              <div className="flex items-center gap-1.5 text-[11px] font-medium text-[#6557F5] dark:text-[#A78BFA]">
                <GitBranch className="h-3.5 w-3.5 shrink-0" />
                <span>Depends on: {phase.dependencies.join(', ')}</span>
              </div>
            )}

            <ul className="space-y-2">
              {phase.deliverables.map((item, i) => (
                <li
                  key={i}
                  className="flex items-start gap-2 text-xs sm:text-sm text-[#20243A] dark:text-slate-200"
                >
                  <CheckCircle2 className="h-4 w-4 text-[#48D6AE] shrink-0 mt-0.5" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {/* Engineering Tasks Table */}
      <div className="br-card overflow-hidden">
        <div className="px-6 py-4 border-b border-[#E7E9F1] dark:border-[#1E2542] flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-[#6557F5]" />
            <h2 className="text-base font-bold text-[#10152B] dark:text-white">
              Generated Development Tasks ({development_tasks.length})
            </h2>
          </div>
          <span className="text-[11px] text-[#747B91] dark:text-slate-400">
            Inferred tasks are never marked as confirmed client requirements
          </span>
        </div>
        {/* Mobile task card list */}
        <div className="md:hidden divide-y divide-[#E7E9F1] dark:divide-[#1E2542]">
          {development_tasks.map((t) => {
            const cls = t.classification || (t.status === 'confirmed' ? 'explicit' : 'inferred');
            return (
              <div key={t.id} className="p-4 space-y-2">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-semibold text-[#10152B] dark:text-white leading-snug">
                    {t.title}
                  </p>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase whitespace-nowrap shrink-0 ${
                      TASK_CLASS_BADGE[cls] || TASK_CLASS_BADGE.inferred
                    }`}
                  >
                    {cls}
                  </span>
                </div>
                {t.reason && (
                  <p className="text-xs text-[#747B91] dark:text-slate-400 leading-relaxed">
                    {t.reason}
                  </p>
                )}
                <div className="flex flex-wrap items-center gap-2 text-[11px]">
                  <span className="text-[#747B91] dark:text-slate-400">{t.phase}</span>
                  <span className="font-bold uppercase text-[#6557F5] dark:text-[#A78BFA]">
                    {t.priority}
                  </span>
                  {t.status === 'confirmed' ? (
                    <span className="text-emerald-700 dark:text-emerald-300 font-semibold">
                      Confirmed
                    </span>
                  ) : (
                    <span className="text-amber-600 dark:text-amber-300 font-semibold">
                      To be confirmed
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        {/* Desktop table */}
        <div className="hidden md:block overflow-x-auto">
          <table className="w-full text-left border-collapse min-w-[780px]">
            <thead>
              <tr className="border-b border-[#E7E9F1] dark:border-[#1E2542] text-[11px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400">
                <th className="py-3 px-6">Task &amp; Reason</th>
                <th className="py-3 px-4">Phase</th>
                <th className="py-3 px-4">Classification</th>
                <th className="py-3 px-4">Priority</th>
                <th className="py-3 px-6">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7E9F1] dark:divide-[#1E2542] text-sm">
              {development_tasks.map((t) => {
                const cls = t.classification || (t.status === 'confirmed' ? 'explicit' : 'inferred');
                return (
                  <tr key={t.id} className="hover:bg-[#F7F8FC]/60 dark:hover:bg-white/5">
                    <td className="py-3.5 px-6 max-w-sm">
                      <p className="font-semibold text-[#10152B] dark:text-white">{t.title}</p>
                      {t.reason && (
                        <p className="text-xs text-[#747B91] dark:text-slate-400 mt-0.5 leading-relaxed">
                          {t.reason}
                        </p>
                      )}
                    </td>
                    <td className="py-3.5 px-4 text-xs text-[#747B91] dark:text-slate-400 align-top">
                      {t.phase}
                    </td>
                    <td className="py-3.5 px-4 align-top">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase whitespace-nowrap ${
                          TASK_CLASS_BADGE[cls] || TASK_CLASS_BADGE.inferred
                        }`}
                      >
                        {cls}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 align-top">
                      <span className="text-[11px] font-bold uppercase text-[#6557F5] dark:text-[#A78BFA]">
                        {t.priority}
                      </span>
                    </td>
                    <td className="py-3.5 px-6 align-top whitespace-nowrap">
                      {t.status === 'confirmed' ? (
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-emerald-700 dark:text-emerald-300">
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#48D6AE]" /> Confirmed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-xs font-semibold text-amber-600 dark:text-amber-300">
                          <CircleSlash className="h-3.5 w-3.5" /> To be confirmed
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Tech Recommendations */}
      <div className="space-y-3">
        <div className="flex items-center gap-2">
          <Cpu className="h-4 w-4 text-[#6557F5]" />
          <h2 className="text-base font-bold text-[#10152B] dark:text-white">
            Recommended Technology Stack
          </h2>
          <span className="text-[11px] text-[#747B91] dark:text-slate-400">
            (Advisory suggestions — not client requirements)
          </span>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {tech_recommendations.map((rec) => (
            <div key={rec.layer} className="br-card p-5 space-y-1.5">
              <p className="text-[10px] font-bold uppercase tracking-wider text-[#6557F5] dark:text-[#A78BFA]">
                {rec.layer}
              </p>
              <p className="text-sm font-bold text-[#10152B] dark:text-white">{rec.technology}</p>
              <p className="text-xs text-[#747B91] dark:text-slate-400 leading-relaxed">
                {rec.rationale}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
