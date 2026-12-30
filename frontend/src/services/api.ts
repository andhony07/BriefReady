import type {
  AnalysisMode,
  AnalyzeResponse,
  ClarificationResponse,
  DeliverableItem,
  HealthResponse,
  HistoryListItem,
  ProjectOverview,
  SampleExample,
  UploadExtractResponse,
} from '../types/brief';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function parseError(response: Response, fallback: string): Promise<string> {
  try {
    const errorBody = await response.json();
    if (typeof errorBody?.detail === 'string') {
      return errorBody.detail;
    }
    if (Array.isArray(errorBody?.detail) && errorBody.detail[0]?.msg) {
      return errorBody.detail[0].msg.replace(/^Value error,\s*/i, '');
    }
  } catch {
    // ignore JSON parse error
  }
  return fallback;
}

export async function analyzeProjectRequest(
  requestText: string,
  options?: {
    sourceFilename?: string | null;
    saveToHistory?: boolean;
    analysisMode?: AnalysisMode;
  }
): Promise<AnalyzeResponse> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        request_text: requestText,
        source_filename: options?.sourceFilename ?? null,
        save_to_history: options?.saveToHistory ?? true,
        analysis_mode: options?.analysisMode ?? 'rule_based',
      }),
    });
  } catch {
    throw new ApiError(
      'Unable to reach the BriefReady analysis backend. Ensure the FastAPI server is running on port 8000.',
      0
    );
  }

  if (!response.ok) {
    throw new ApiError(
      await parseError(response, `Analysis request failed (HTTP ${response.status}).`),
      response.status
    );
  }

  return (await response.json()) as AnalyzeResponse;
}

export async function uploadDocumentFile(file: File): Promise<UploadExtractResponse> {
  const formData = new FormData();
  formData.append('file', file);

  let response: Response;
  try {
    response = await fetch(`${API_BASE}/upload`, {
      method: 'POST',
      body: formData,
    });
  } catch {
    throw new ApiError('Unable to reach the backend upload endpoint.', 0);
  }

  if (!response.ok) {
    throw new ApiError(
      await parseError(response, `Document upload failed (HTTP ${response.status}).`),
      response.status
    );
  }

  return (await response.json()) as UploadExtractResponse;
}

export async function fetchSampleExamples(): Promise<SampleExample[]> {
  try {
    const response = await fetch(`${API_BASE}/examples`);
    if (!response.ok) return [];
    return (await response.json()) as SampleExample[];
  } catch {
    return [];
  }
}

export async function fetchHealth(): Promise<HealthResponse | null> {
  try {
    const response = await fetch(`${API_BASE}/health`);
    if (!response.ok) return null;
    return (await response.json()) as HealthResponse;
  } catch {
    return null;
  }
}

export async function fetchHistory(search?: string): Promise<HistoryListItem[]> {
  const params = new URLSearchParams();
  if (search?.trim()) params.set('search', search.trim());
  const qs = params.toString() ? `?${params.toString()}` : '';
  const response = await fetch(`${API_BASE}/history${qs}`);
  if (!response.ok) {
    throw new ApiError(await parseError(response, 'Failed to load analysis history.'), response.status);
  }
  return (await response.json()) as HistoryListItem[];
}

export async function fetchHistoryItem(id: string): Promise<AnalyzeResponse> {
  const response = await fetch(`${API_BASE}/history/${encodeURIComponent(id)}`);
  if (!response.ok) {
    throw new ApiError(await parseError(response, 'Failed to load saved analysis.'), response.status);
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function updateHistoryItem(
  id: string,
  payload: { project_overview?: ProjectOverview; deliverables?: DeliverableItem[] }
): Promise<AnalyzeResponse> {
  const response = await fetch(`${API_BASE}/history/${encodeURIComponent(id)}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new ApiError(await parseError(response, 'Failed to save changes.'), response.status);
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function deleteHistoryItem(id: string): Promise<void> {
  const response = await fetch(`${API_BASE}/history/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    throw new ApiError(await parseError(response, 'Failed to delete history entry.'), response.status);
  }
}

export async function clearAllHistory(): Promise<void> {
  const response = await fetch(`${API_BASE}/history`, { method: 'DELETE' });
  if (!response.ok) {
    throw new ApiError(await parseError(response, 'Failed to clear history.'), response.status);
  }
}

export async function downloadServerExport(
  format: 'markdown' | 'docx',
  analysis: AnalyzeResponse
): Promise<void> {
  const response = await fetch(`${API_BASE}/export/${format}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ analysis }),
  });
  if (!response.ok) {
    throw new ApiError(
      await parseError(response, `Failed to export ${format.toUpperCase()}.`),
      response.status
    );
  }
  const blob = await response.blob();
  const slug =
    analysis.project_overview.title
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '') || 'briefready-brief';
  const ext = format === 'markdown' ? 'md' : 'docx';
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `${slug}.${ext}`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export async function fetchClarifications(analysisId: string): Promise<ClarificationResponse> {
  const response = await fetch(`${API_BASE}/analyses/${encodeURIComponent(analysisId)}/clarifications`);
  if (!response.ok) {
    throw new ApiError(
      await parseError(response, 'Failed to load clarifications.'),
      response.status
    );
  }
  return (await response.json()) as ClarificationResponse;
}

export async function saveClarifications(
  analysisId: string,
  answers: { question_id: string; answer_text: string | null }[]
): Promise<ClarificationResponse> {
  const response = await fetch(`${API_BASE}/analyses/${encodeURIComponent(analysisId)}/clarifications`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ answers }),
  });
  if (!response.ok) {
    throw new ApiError(
      await parseError(response, 'Failed to save clarification answers.'),
      response.status
    );
  }
  return (await response.json()) as ClarificationResponse;
}

export async function refineAnalysisById(
  analysisId: string,
  payload: {
    analysisMode: AnalysisMode;
    answers?: { question_id: string; answer_text: string | null }[];
  }
): Promise<AnalyzeResponse> {
  const response = await fetch(`${API_BASE}/analyses/${encodeURIComponent(analysisId)}/refine`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      analysis_mode: payload.analysisMode,
      answers: payload.answers,
    }),
  });
  if (!response.ok) {
    throw new ApiError(
      await parseError(response, 'Failed to refine analysis.'),
      response.status
    );
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function fetchProjectVersions(projectId: string): Promise<HistoryListItem[]> {
  const response = await fetch(`${API_BASE}/projects/${encodeURIComponent(projectId)}/versions`);
  if (!response.ok) {
    throw new ApiError(
      await parseError(response, 'Failed to load project versions.'),
      response.status
    );
  }
  return (await response.json()) as HistoryListItem[];
}
