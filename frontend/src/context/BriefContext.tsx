import React, { createContext, useContext, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import type {
  AnalysisMode,
  AnalyzeResponse,
  DeliverableItem,
  ProjectOverview,
} from '../types/brief';
import {
  analyzeProjectRequest,
  fetchHistoryItem,
  refineAnalysisById,
  updateHistoryItem,
} from '../services/api';

interface BriefContextValue {
  currentAnalysis: AnalyzeResponse | null;
  editedBrief: ProjectOverview | null;
  deliverables: DeliverableItem[];
  draftRequest: string;
  draftFilename: string | null;
  analysisMode: AnalysisMode;
  isAnalyzing: boolean;
  analysisError: string | null;
  setDraftRequest: (text: string) => void;
  setDraftFilename: (name: string | null) => void;
  setAnalysisMode: (mode: AnalysisMode) => void;
  clearError: () => void;
  runAnalysis: (
    text: string,
    options?: {
      sourceFilename?: string | null;
      saveToHistory?: boolean;
      analysisMode?: AnalysisMode;
    }
  ) => Promise<AnalyzeResponse | null>;
  loadSavedAnalysis: (id: string) => Promise<AnalyzeResponse | null>;
  refineActiveAnalysis: (
    answers: { question_id: string; answer_text: string | null }[]
  ) => Promise<AnalyzeResponse | null>;
  updateBrief: (updated: ProjectOverview) => void;
  updateDeliverables: (updated: DeliverableItem[]) => void;
  persistCurrentEdits: () => Promise<void>;
  resetActiveAnalysis: () => void;
  buildExportSnapshot: () => AnalyzeResponse | null;
}

const BriefContext = createContext<BriefContextValue | undefined>(undefined);

export const BriefProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const queryClient = useQueryClient();
  const [currentAnalysis, setCurrentAnalysis] = useState<AnalyzeResponse | null>(null);
  const [editedBrief, setEditedBrief] = useState<ProjectOverview | null>(null);
  const [deliverables, setDeliverables] = useState<DeliverableItem[]>([]);
  const [draftRequest, setDraftRequest] = useState('');
  const [draftFilename, setDraftFilename] = useState<string | null>(null);
  const [analysisMode, setAnalysisMode] = useState<AnalysisMode>('rule_based');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);

  const runAnalysis = async (
    text: string,
    options?: {
      sourceFilename?: string | null;
      saveToHistory?: boolean;
      analysisMode?: AnalysisMode;
    }
  ): Promise<AnalyzeResponse | null> => {
    setDraftRequest(text);
    setDraftFilename(options?.sourceFilename ?? null);
    setIsAnalyzing(true);
    setAnalysisError(null);

    try {
      const effectiveRequested = options?.analysisMode ?? analysisMode;
      const result = await analyzeProjectRequest(text, {
        ...options,
        analysisMode: effectiveRequested,
      });
      setCurrentAnalysis(result);
      setEditedBrief(result.project_overview);
      setDeliverables(result.deliverables);
      queryClient.invalidateQueries({ queryKey: ['history'] });
      toast.success('Brief analysis complete');
      return result;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Analysis failed.';
      setAnalysisError(message);
      toast.error(message);
      return null;
    } finally {
      setIsAnalyzing(false);
    }
  };

  const loadSavedAnalysis = async (id: string): Promise<AnalyzeResponse | null> => {
    try {
      const record = await fetchHistoryItem(id);
      setCurrentAnalysis(record);
      setEditedBrief(record.project_overview);
      setDeliverables(record.deliverables);
      setDraftRequest(record.original_request);
      setDraftFilename(record.source_filename ?? null);
      return record;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Could not load analysis.';
      toast.error(message);
      return null;
    }
  };

  const refineActiveAnalysis = async (
    answers: { question_id: string; answer_text: string | null }[]
  ): Promise<AnalyzeResponse | null> => {
    if (!currentAnalysis?.history_id) {
      toast.error('Please run and save an analysis before refining.');
      return null;
    }
    setIsAnalyzing(true);
    try {
      const refined = await refineAnalysisById(currentAnalysis.history_id, {
        analysisMode,
        answers,
      });
      setCurrentAnalysis(refined);
      setEditedBrief(refined.project_overview);
      setDeliverables(refined.deliverables);
      queryClient.invalidateQueries({ queryKey: ['history'] });
      toast.success(`Refined brief saved as v${refined.analysis_version ?? 2}!`);
      return refined;
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Refinement failed.';
      toast.error(message);
      return null;
    } finally {
      setIsAnalyzing(false);
    }
  };

  const updateBrief = (updated: ProjectOverview) => {
    setEditedBrief(updated);
  };

  const updateDeliverables = (updated: DeliverableItem[]) => {
    setDeliverables(updated);
  };

  const persistCurrentEdits = async () => {
    if (!currentAnalysis?.history_id || !editedBrief) {
      toast.success('Changes kept in current session.');
      return;
    }
    try {
      const saved = await updateHistoryItem(currentAnalysis.history_id, {
        project_overview: editedBrief,
        deliverables,
      });
      setCurrentAnalysis(saved);
      queryClient.invalidateQueries({ queryKey: ['history'] });
      toast.success('Changes saved to history.');
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to save changes.';
      toast.error(message);
    }
  };

  const resetActiveAnalysis = () => {
    setCurrentAnalysis(null);
    setEditedBrief(null);
    setDeliverables([]);
  };

  const buildExportSnapshot = (): AnalyzeResponse | null => {
    if (!currentAnalysis || !editedBrief) return null;
    return {
      ...currentAnalysis,
      project_overview: editedBrief,
      deliverables,
    };
  };

  return (
    <BriefContext.Provider
      value={{
        currentAnalysis,
        editedBrief,
        deliverables,
        draftRequest,
        draftFilename,
        analysisMode,
        isAnalyzing,
        analysisError,
        setDraftRequest,
        setDraftFilename,
        setAnalysisMode,
        clearError: () => setAnalysisError(null),
        runAnalysis,
        loadSavedAnalysis,
        refineActiveAnalysis,
        updateBrief,
        updateDeliverables,
        persistCurrentEdits,
        resetActiveAnalysis,
        buildExportSnapshot,
      }}
    >
      {children}
    </BriefContext.Provider>
  );
};

export function useBrief(): BriefContextValue {
  const ctx = useContext(BriefContext);
  if (!ctx) throw new Error('useBrief must be used within BriefProvider');
  return ctx;
}
