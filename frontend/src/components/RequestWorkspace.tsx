import React, { useCallback, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { useQuery } from '@tanstack/react-query';
import { toast } from 'sonner';
import {
  Sparkles,
  Trash2,
  AlertCircle,
  Loader2,
  ShieldCheck,
  Lightbulb,
  UploadCloud,
  FileText,
  X,
} from 'lucide-react';
import { fetchSampleExamples, uploadDocumentFile } from '../services/api';
import { FALLBACK_EXAMPLES } from '../data/examples';
import { useBrief } from '../context/BriefContext';
import type { SampleExample } from '../types/brief';

const MAX_CHARS = 15000;
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;

export const RequestWorkspace: React.FC = () => {
  const navigate = useNavigate();
  const {
    draftRequest,
    draftFilename,
    analysisMode,
    isAnalyzing,
    analysisError,
    setDraftRequest,
    setDraftFilename,
    setAnalysisMode,
    clearError,
    runAnalysis,
  } = useBrief();

  const [localError, setLocalError] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const examplesQuery = useQuery({
    queryKey: ['examples'],
    queryFn: fetchSampleExamples,
  });

  const examples =
    examplesQuery.data && examplesQuery.data.length > 0 ? examplesQuery.data : FALLBACK_EXAMPLES;

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      const file = acceptedFiles[0];
      if (!file) return;

      const lower = file.name.toLowerCase();
      if (!lower.endsWith('.pdf') && !lower.endsWith('.docx') && !lower.endsWith('.txt')) {
        const msg = 'Unsupported file type. Please upload a PDF, DOCX, or TXT file.';
        setLocalError(msg);
        toast.error(msg);
        return;
      }

      if (file.size === 0) {
        const msg = 'The selected file is empty.';
        setLocalError(msg);
        toast.error(msg);
        return;
      }

      if (file.size > MAX_UPLOAD_BYTES) {
        const msg = 'File exceeds the 5 MB limit.';
        setLocalError(msg);
        toast.error(msg);
        return;
      }

      setIsUploading(true);
      setLocalError(null);
      clearError();

      try {
        const extracted = await uploadDocumentFile(file);
        setDraftRequest(extracted.extracted_text);
        setDraftFilename(extracted.filename);
        toast.success(`Extracted ${extracted.word_count} words from ${extracted.filename}`);
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Document extraction failed.';
        setLocalError(msg);
        toast.error(msg);
      } finally {
        setIsUploading(false);
      }
    },
    [clearError, setDraftFilename, setDraftRequest]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    noClick: false,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = draftRequest.trim();
    if (!cleaned) {
      setLocalError('Please enter a project request or upload a document before analysing.');
      return;
    }
    if (cleaned.length < 8 || cleaned.split(/\s+/).filter(Boolean).length < 2) {
      setLocalError(
        'This request is too short to analyse meaningfully. Include at least a short phrase describing what you want to build.'
      );
      return;
    }
    setLocalError(null);
    clearError();
    const res = await runAnalysis(cleaned, { sourceFilename: draftFilename, analysisMode });
    if (res) navigate('/results');
  };

  const handleClear = () => {
    setDraftRequest('');
    setDraftFilename(null);
    setLocalError(null);
    clearError();
  };

  const handleSelectExample = (sample: SampleExample) => {
    setDraftRequest(sample.request_text);
    setDraftFilename(null);
    setLocalError(null);
    clearError();
  };

  const activeError = localError || analysisError;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-widest text-[#6557F5] dark:text-[#A78BFA] mb-1">
          New Analysis Workspace
        </p>
        <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-[#10152B] dark:text-white">
          Let&apos;s clarify your project.
        </h1>
        <p className="text-sm text-[#747B91] dark:text-slate-400 mt-1">
          Paste a client request below or upload a PDF, DOCX, or TXT document to extract and
          analyse its requirements.
        </p>
      </div>

      {/* Document Dropzone */}
      <div
        {...getRootProps()}
        data-testid="document-dropzone"
        className={`rounded-2xl border-2 border-dashed p-5 text-center cursor-pointer transition-all ${
          isDragActive
            ? 'border-[#6557F5] bg-[#6557F5]/10'
            : 'border-[#D5D9E6] dark:border-[#2A3359] bg-white/70 dark:bg-[#11162C]/70 hover:border-[#6557F5]/60'
        }`}
      >
        <input {...getInputProps()} data-testid="file-upload-input" />
        <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
          {isUploading ? (
            <Loader2 className="h-6 w-6 text-[#6557F5] animate-spin" />
          ) : (
            <div className="h-10 w-10 rounded-xl bg-[#6557F5]/10 text-[#6557F5] dark:text-[#A78BFA] flex items-center justify-center shrink-0">
              <UploadCloud className="h-5 w-5" />
            </div>
          )}
          <div className="text-center sm:text-left">
            <p className="text-sm font-semibold text-[#10152B] dark:text-white">
              {isUploading
                ? 'Extracting document text...'
                : isDragActive
                ? 'Drop your document here'
                : 'Drag & drop a PDF, DOCX, or TXT brief — or click to browse'}
            </p>
            <p className="text-xs text-[#747B91] dark:text-slate-400">
              Max 5 MB · Extracted in memory only (uploads are never stored on disk)
            </p>
          </div>
        </div>
      </div>

      {/* Attached filename pill */}
      {draftFilename && (
        <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 px-3.5 py-1.5 text-xs font-semibold text-emerald-800 dark:text-emerald-200">
          <FileText className="h-3.5 w-3.5" />
          <span>Extracted from: {draftFilename}</span>
          <button
            type="button"
            onClick={() => setDraftFilename(null)}
            className="hover:text-rose-600"
            aria-label="Clear source filename tag"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Analysis Mode Selector */}
      <div className="br-card p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-[#10152B] dark:text-white">
            Analysis Mode
          </h2>
          <span className="text-[11px] text-[#747B91] dark:text-slate-400">
            Default: Rule-Based · AI fallback: NVIDIA → OpenRouter (free) → Rule-Based
          </span>
        </div>
        <div className="grid sm:grid-cols-3 gap-3" role="radiogroup" aria-label="Analysis mode">
          {(
            [
              {
                id: 'rule_based' as const,
                title: 'Rule-Based Analysis',
                desc: 'Fast, deterministic NLP baseline. Zero external API calls.',
              },
              {
                id: 'hybrid' as const,
                title: 'Hybrid Analysis',
                desc: 'Deterministic baseline first, enriched with validated AI findings.',
              },
              {
                id: 'ai' as const,
                title: 'AI Analysis',
                desc: 'Experimental on free-tier models. Full AI review with guardrails and automatic fallback to rule-based NLP.',
              },
            ]
          ).map((mode) => {
            const active = analysisMode === mode.id;
            return (
              <button
                key={mode.id}
                type="button"
                role="radio"
                aria-checked={active}
                data-testid={`mode-${mode.id}`}
                onClick={() => setAnalysisMode(mode.id)}
                className={`text-left rounded-xl border p-3.5 transition-all ${
                  active
                    ? 'border-[#6557F5] bg-[#6557F5]/10 ring-1 ring-[#6557F5]/40'
                    : 'border-[#E7E9F1] dark:border-[#262F54] bg-white dark:bg-[#0D1124] hover:border-[#6557F5]/45'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="text-xs font-bold text-[#10152B] dark:text-white">
                    {mode.title}
                  </span>
                  {active && (
                    <span className="h-2 w-2 rounded-full bg-[#48D6AE] shrink-0" />
                  )}
                </div>
                <p className="text-[11px] text-[#747B91] dark:text-slate-400 leading-relaxed">
                  {mode.desc}
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Request Form */}
      <form onSubmit={handleSubmit} className="br-card overflow-hidden">
        <div className="px-6 py-3.5 border-b border-[#E7E9F1] dark:border-[#1E2542] flex items-center justify-between bg-[#F7F8FC]/60 dark:bg-[#0D1124]/60">
          <label
            htmlFor="request-input"
            className="text-sm font-semibold text-[#10152B] dark:text-white"
          >
            Client Project Request
          </label>
          <span className="text-xs font-medium text-[#747B91] dark:text-slate-400">
            {draftRequest.length.toLocaleString()} / {MAX_CHARS.toLocaleString()} chars
          </span>
        </div>

        <div className="p-6 space-y-4">
          <textarea
            id="request-input"
            value={draftRequest}
            maxLength={MAX_CHARS}
            onChange={(e) => {
              setDraftRequest(e.target.value);
              if (localError) setLocalError(null);
              if (analysisError) clearError();
            }}
            rows={7}
            placeholder='Example: "Build a modern website quickly for my business with a contact form, but do not include online payment."'
            className="br-input w-full px-4 py-3.5 text-sm sm:text-base resize-y"
          />

          {activeError && (
            <div
              role="alert"
              data-testid="analysis-error"
              className="flex items-start gap-2.5 rounded-xl border border-rose-200 dark:border-rose-800/60 bg-rose-50 dark:bg-rose-950/40 px-4 py-3 text-sm text-rose-800 dark:text-rose-200"
            >
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-rose-600 dark:text-rose-400" />
              <span>{activeError}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <button
              type="button"
              onClick={handleClear}
              disabled={isAnalyzing || (!draftRequest && !draftFilename)}
              className="inline-flex items-center gap-2 rounded-xl border border-[#E7E9F1] dark:border-[#262F54] px-4 py-2.5 text-sm font-semibold text-[#747B91] dark:text-slate-300 hover:text-rose-600 hover:border-rose-200 disabled:opacity-40 transition-colors"
            >
              <Trash2 className="h-4 w-4" />
              Clear
            </button>

            <button
              type="submit"
              disabled={isAnalyzing || isUploading}
              data-testid="submit-analyze"
              className="inline-flex items-center gap-2 rounded-xl gradient-accent px-6 py-2.5 text-sm font-semibold text-white shadow-glow hover:opacity-95 disabled:opacity-70 transition-all"
            >
              {isAnalyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analysing...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Analyse Request
                </>
              )}
            </button>
          </div>
        </div>
      </form>

      {/* Examples */}
      <div className="br-card p-6">
        <div className="flex items-center gap-2 mb-4">
          <Lightbulb className="h-4 w-4 text-[#6557F5]" />
          <h2 className="text-sm font-bold text-[#10152B] dark:text-white">Example Requests</h2>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {examples.map((sample) => (
            <button
              key={sample.id}
              type="button"
              onClick={() => handleSelectExample(sample)}
              className="text-left rounded-xl border border-[#E7E9F1] dark:border-[#262F54] p-3.5 hover:border-[#6557F5]/50 hover:bg-[#F7F8FC] dark:hover:bg-white/5 transition-all"
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="text-xs font-bold text-[#10152B] dark:text-white">
                  {sample.label}
                </span>
                <span className="text-[10px] font-semibold uppercase text-[#6557F5] dark:text-[#A78BFA] bg-[#6557F5]/10 px-1.5 py-0.5 rounded whitespace-nowrap shrink-0">
                  {sample.category}
                </span>
              </div>
              <p className="text-xs text-[#747B91] dark:text-slate-400 line-clamp-2">
                &ldquo;{sample.request_text}&rdquo;
              </p>
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-start gap-3 rounded-2xl border border-[#6557F5]/15 bg-[#6557F5]/5 px-5 py-3.5 text-xs text-[#29265F] dark:text-indigo-200">
        <ShieldCheck className="h-4 w-4 text-[#6557F5] dark:text-[#A78BFA] shrink-0 mt-0.5" />
        <p>
          <strong>Deterministic rule-based NLP:</strong> BriefReady preserves original wording,
          never invents deadlines or budgets, and flags explicit negations as out-of-scope
          exclusions.
        </p>
      </div>
    </div>
  );
};
