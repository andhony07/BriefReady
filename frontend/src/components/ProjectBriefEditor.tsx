import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { toast } from 'sonner';
import {
  Copy,
  Check,
  Download,
  CalendarClock,
  PencilLine,
  Eye,
  Save,
  FileType,
  FileSpreadsheet,
} from 'lucide-react';
import { useBrief } from '../context/BriefContext';
import { EmptyAnalysisState } from './EmptyAnalysisState';
import {
  buildMarkdownFromAnalysis,
  exportAnalysisToPdf,
} from '../services/exportPdf';
import { downloadServerExport } from '../services/api';
import type { ProjectOverview } from '../types/brief';

const listToText = (items: string[]) => items.join('\n');
const textToList = (value: string) =>
  value
    .split('\n')
    .map((line) => line.replace(/^[-•*]\s*/, '').trim())
    .filter(Boolean);

export const ProjectBriefEditor: React.FC = () => {
  const {
    currentAnalysis,
    editedBrief,
    updateBrief,
    persistCurrentEdits,
    buildExportSnapshot,
  } = useBrief();

  const [mode, setMode] = useState<'edit' | 'preview'>('edit');
  const [copied, setCopied] = useState(false);
  const [saving, setSaving] = useState(false);
  const [exportingDocx, setExportingDocx] = useState(false);

  if (!currentAnalysis || !editedBrief) {
    return <EmptyAnalysisState pageName="Project Brief Editor" />;
  }

  const snapshot = buildExportSnapshot()!;
  const markdownPreview = buildMarkdownFromAnalysis(snapshot);

  const updateField = <K extends keyof ProjectOverview>(key: K, value: ProjectOverview[K]) => {
    updateBrief({ ...editedBrief, [key]: value });
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await persistCurrentEdits();
    } finally {
      setSaving(false);
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(markdownPreview);
      setCopied(true);
      toast.success('Full project brief copied to clipboard.');
      setTimeout(() => setCopied(false), 2000);
    } catch {
      toast.error('Clipboard access was denied.');
    }
  };

  const handleExportMd = async () => {
    try {
      await downloadServerExport('markdown', snapshot);
      toast.success('Markdown report downloaded.');
    } catch {
      // Fallback to client-side blob download
      const blob = new Blob([markdownPreview], { type: 'text/markdown;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${editedBrief.title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.md`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success('Markdown report downloaded.');
    }
  };

  const handleExportPdf = () => {
    try {
      exportAnalysisToPdf(snapshot);
      toast.success('PDF report generated and downloaded.');
    } catch {
      toast.error('Failed to generate PDF export.');
    }
  };

  const handleExportDocx = async () => {
    setExportingDocx(true);
    try {
      await downloadServerExport('docx', snapshot);
      toast.success('DOCX report downloaded.');
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'DOCX export failed.');
    } finally {
      setExportingDocx(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
            Project Brief Editor
          </p>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
            Editable Project Blueprint
          </h1>
        </div>
        <button
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#10152B] dark:bg-[#29265F] px-4 py-2.5 text-sm font-semibold text-white hover:opacity-95 shrink-0"
        >
          <Save className="h-4 w-4 text-[#48D6AE]" />
          {saving ? 'Saving...' : 'Save Changes'}
        </button>
      </div>

      {/* Action Toolbar */}
      <div className="br-card px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-xl bg-[#F7F8FC] dark:bg-[#0D1124] p-1 border border-[#E7E9F1] dark:border-[#1E2542]">
          <button
            type="button"
            onClick={() => setMode('edit')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              mode === 'edit'
                ? 'bg-white dark:bg-[#29265F] text-[#10152B] dark:text-white shadow-sm'
                : 'text-[#747B91] dark:text-slate-400'
            }`}
          >
            <PencilLine className="h-3.5 w-3.5" />
            Edit Brief
          </button>
          <button
            type="button"
            onClick={() => setMode('preview')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              mode === 'preview'
                ? 'bg-white dark:bg-[#29265F] text-[#10152B] dark:text-white shadow-sm'
                : 'text-[#747B91] dark:text-slate-400'
            }`}
          >
            <Eye className="h-3.5 w-3.5" />
            Markdown Preview
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={handleExportMd}
            data-testid="export-md"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-3 py-2 text-xs font-semibold text-[#20243A] dark:text-slate-200 hover:border-[#6557F5]/50"
          >
            <Download className="h-3.5 w-3.5" />
            .MD
          </button>
          <button
            onClick={handleExportPdf}
            data-testid="export-pdf"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-3 py-2 text-xs font-semibold text-[#20243A] dark:text-slate-200 hover:border-[#6557F5]/50"
          >
            <FileType className="h-3.5 w-3.5" />
            .PDF
          </button>
          <button
            onClick={handleExportDocx}
            disabled={exportingDocx}
            data-testid="export-docx"
            className="inline-flex items-center gap-1.5 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-3 py-2 text-xs font-semibold text-[#20243A] dark:text-slate-200 hover:border-[#6557F5]/50 disabled:opacity-50"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" />
            {exportingDocx ? 'Exporting...' : '.DOCX'}
          </button>
          <button
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-xl gradient-accent px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:opacity-95"
          >
            {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
            {copied ? 'Copied' : 'Copy Brief'}
          </button>
        </div>
      </div>

      {mode === 'preview' ? (
        <div className="br-card p-6 sm:p-8 prose prose-sm sm:prose-base dark:prose-invert max-w-none prose-headings:text-[#10152B] dark:prose-headings:text-white prose-a:text-[#6557F5]">
          <ReactMarkdown>{markdownPreview}</ReactMarkdown>
        </div>
      ) : (
        <div className="br-card p-6 sm:p-8 space-y-6">
          <div className="grid md:grid-cols-3 gap-4 pb-5 border-b border-[#E7E9F1] dark:border-[#1E2542]">
            <div className="md:col-span-2">
              <label className="block text-[11px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400 mb-1.5">
                Brief Title
              </label>
              <input
                type="text"
                data-testid="brief-title-input"
                value={editedBrief.title}
                onChange={(e) => updateField('title', e.target.value)}
                className="br-input w-full px-3.5 py-2.5 text-base font-bold"
              />
            </div>
            <div>
              <label className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#747B91] dark:text-slate-400 mb-1.5">
                <CalendarClock className="h-3.5 w-3.5 text-[#6557F5]" />
                Delivery Date
              </label>
              <input
                type="text"
                value={editedBrief.delivery_date}
                onChange={(e) => updateField('delivery_date', e.target.value)}
                className="br-input w-full px-3.5 py-2.5 text-sm font-semibold"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-bold text-[#10152B] dark:text-white mb-2">
              1. Project Overview
            </label>
            <textarea
              rows={3}
              value={editedBrief.summary}
              onChange={(e) => updateField('summary', e.target.value)}
              className="br-input w-full px-4 py-3 text-sm leading-relaxed"
            />
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            {[
              { key: 'objectives' as const, label: '2. Project Objectives', hint: 'One per line' },
              { key: 'confirmed_requirements' as const, label: '3. Confirmed Requirements', hint: 'Evidenced facts only' },
              { key: 'unclear_requirements' as const, label: '4. Unclear Requirements', hint: 'Needs precision' },
              { key: 'missing_information' as const, label: '5. Missing Information', hint: 'To be confirmed' },
              { key: 'constraints_and_responsibilities' as const, label: '6. Constraints & Responsibilities', hint: 'Dates, exclusions, owners' },
              { key: 'open_decisions' as const, label: '7. Open Decisions', hint: 'Pending kickoff' },
            ].map((section) => (
              <div key={section.key}>
                <div className="flex items-baseline justify-between gap-2 mb-2">
                  <label className="text-sm font-bold text-[#10152B] dark:text-white">
                    {section.label}
                  </label>
                  <span className="text-[11px] text-[#747B91] dark:text-slate-400">
                    {section.hint}
                  </span>
                </div>
                <textarea
                  rows={4}
                  value={listToText(editedBrief[section.key])}
                  onChange={(e) => updateField(section.key, textToList(e.target.value))}
                  className="br-input w-full px-4 py-3 text-xs sm:text-sm leading-relaxed"
                />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
