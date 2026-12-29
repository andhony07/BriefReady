import React, { useState } from 'react';
import {
  Plus,
  Trash2,
  CheckCircle2,
  Circle,
  Quote,
  AlertCircle,
  Save,
} from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import type { DeliverableItem } from '../types/brief';

export const DeliverablesChecklist: React.FC = () => {
  const { currentAnalysis, deliverables, updateDeliverables, persistCurrentEdits } = useBrief();
  const [newTitle, setNewTitle] = useState('');
  const [newDescription, setNewDescription] = useState('');

  if (!currentAnalysis) {
    return <EmptyAnalysisState pageName="Deliverables Checklist" />;
  }

  const completedCount = deliverables.filter((i) => i.completed).length;
  const totalCount = deliverables.length;
  const progress = totalCount === 0 ? 0 : Math.round((completedCount / totalCount) * 100);

  const toggleItem = (id: string) => {
    updateDeliverables(
      deliverables.map((item) => (item.id === id ? { ...item, completed: !item.completed } : item))
    );
  };

  const removeItem = (id: string) => {
    updateDeliverables(deliverables.filter((item) => item.id !== id));
  };

  const handleAdd = (e: React.FormEvent) => {
    e.preventDefault();
    const cleanedTitle = newTitle.trim();
    if (!cleanedTitle) return;

    const customItem: DeliverableItem = {
      id: `custom-${Date.now()}`,
      title: cleanedTitle,
      description: newDescription.trim() || 'Custom deliverable added during brief review.',
      status: 'to_be_confirmed',
      completed: false,
      source_category: 'custom',
    };

    updateDeliverables([...deliverables, customItem]);
    setNewTitle('');
    setNewDescription('');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
            Deliverables Checklist
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            Track Confirmed Scope
          </h1>
        </div>
        <button
          onClick={persistCurrentEdits}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-4 py-2.5 text-sm font-semibold text-white hover:opacity-95 shrink-0"
        >
          <Save className="h-4 w-4 text-[#48D6AE]" />
          Save Checklist
        </button>
      </div>

      <div className="br-card p-5">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-base font-bold text-[#10152B] dark:text-white">
              Completion Progress
            </h3>
            <p className="text-xs text-[#747B91] dark:text-slate-400">
              Excluded features are never added as deliverables.
            </p>
          </div>
          <span className="text-sm font-extrabold text-[#6557F5] dark:text-[#A78BFA]">
            {completedCount} of {totalCount} completed ({progress}%)
          </span>
        </div>
        <div className="h-2.5 w-full rounded-full bg-[#E7E9F1] dark:bg-[#1E2542] overflow-hidden">
          <div
            className="h-full rounded-full gradient-accent transition-all duration-300"
            style={{ width: `${progress}%` }}
          />
        </div>
      </div>

      <div className="br-card divide-y divide-[#E7E9F1] dark:divide-[#1E2542] overflow-hidden">
        {deliverables.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#747B91]">
            No deliverables yet. Add a custom item below.
          </div>
        ) : (
          deliverables.map((item) => (
            <div
              key={item.id}
              className={`flex items-start gap-3.5 px-5 py-4 transition-colors ${
                item.completed
                  ? 'bg-[#F7F8FC]/70 dark:bg-white/5'
                  : 'hover:bg-[#F7F8FC]/40 dark:hover:bg-white/5'
              }`}
            >
              <button
                type="button"
                onClick={() => toggleItem(item.id)}
                className="mt-0.5 shrink-0 rounded-full focus:outline-none focus-visible:ring-2 focus-visible:ring-[#6557F5]"
                aria-label={`Toggle "${item.title}"`}
              >
                {item.completed ? (
                  <CheckCircle2 className="h-5 w-5 text-[#48D6AE]" />
                ) : (
                  <Circle className="h-5 w-5 text-[#747B91]/60 hover:text-[#6557F5]" />
                )}
              </button>

              <div className="flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`text-sm font-bold ${
                      item.completed
                        ? 'line-through text-[#747B91]'
                        : 'text-[#10152B] dark:text-white'
                    }`}
                  >
                    {item.title}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                      item.status === 'confirmed'
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800'
                        : 'bg-amber-50 text-amber-700 border border-amber-200 dark:bg-amber-950/40 dark:text-amber-300 dark:border-amber-800'
                    }`}
                  >
                    {item.status === 'confirmed' ? 'Confirmed' : 'To be confirmed'}
                  </span>
                </div>
                <p className="text-xs text-[#747B91] dark:text-slate-400 mt-1">
                  {item.description}
                </p>
                {item.evidence && (
                  <p className="inline-flex items-center gap-1 text-[11px] text-[#6557F5] dark:text-[#A78BFA] mt-1.5">
                    <Quote className="h-3 w-3" />
                    Evidence: &ldquo;{item.evidence}&rdquo;
                  </p>
                )}
              </div>

              <button
                type="button"
                onClick={() => removeItem(item.id)}
                className="p-1.5 rounded-lg text-[#747B91] hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors shrink-0"
                aria-label={`Remove "${item.title}"`}
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))
        )}
      </div>

      <form onSubmit={handleAdd} className="br-card p-5 space-y-3">
        <div className="flex items-center gap-2 text-sm font-bold text-[#10152B] dark:text-white">
          <Plus className="h-4 w-4 text-[#6557F5]" />
          Add Custom Deliverable
        </div>
        <div className="grid sm:grid-cols-2 gap-3">
          <input
            type="text"
            value={newTitle}
            onChange={(e) => setNewTitle(e.target.value)}
            placeholder="Deliverable title (e.g., SEO metadata setup)"
            className="br-input px-3.5 py-2.5 text-sm"
          />
          <input
            type="text"
            value={newDescription}
            onChange={(e) => setNewDescription(e.target.value)}
            placeholder="Short description (optional)"
            className="br-input px-3.5 py-2.5 text-sm"
          />
        </div>
        <div className="flex items-center justify-between gap-3">
          <span className="inline-flex items-center gap-1.5 text-[11px] text-[#747B91] dark:text-slate-400">
            <AlertCircle className="h-3.5 w-3.5" />
            Custom items start as &ldquo;To be confirmed&rdquo;.
          </span>
          <button
            type="submit"
            disabled={!newTitle.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#10152B] dark:bg-[#6557F5] px-4 py-2 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-40"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Item
          </button>
        </div>
      </form>
    </div>
  );
};
