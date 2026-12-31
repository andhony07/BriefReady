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

const NORMAL_TIMEOUT_MS = 20_000;
const ANALYSIS_TIMEOUT_MS = 75_000;

export class ApiError extends Error {
  status: number;
  kind: 'timeout' | 'network' | 'http' | 'rate_limit' | 'forbidden' | 'server';

  constructor(
    message: string,
    status: number,
    kind: 'timeout' | 'network' | 'http' | 'rate_limit' | 'forbidden' | 'server' = 'http'
  ) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.kind = kind;
  }
}

function classifyHttpError(status: number): ApiError['kind'] {
  if (status === 403) return 'forbidden';
  if (status === 429) return 'rate_limit';
  if (status >= 500) return 'server';
  return 'http';
}

async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs: number = NORMAL_TIMEOUT_MS,
  operationLabel: string = 'request'
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError(
        `The ${operationLabel} timed out. If the server is hosted on a free tier, it may be waking up from sleep (~1 minute) — please wait a moment and try again.`,
        408,
        'timeout'
      );
    }
    throw new ApiError(
      'Unable to reach the BriefReady server. It may be waking up or temporarily unavailable — please check your connection and try again.',
      0,
      'network'
    );
  } finally {
    clearTimeout(timer);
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
  if (response.status === 429) {
    return 'Too many requests right now. Please wait a minute before trying again.';
  }
  if (response.status >= 500) {
    return 'The BriefReady server encountered a temporary error. Please try again shortly.';
  }
  return fallback;
}

async function throwApiError(response: Response, fallback: string): Promise<never> {
  const message = await parseError(response, fallback);
  throw new ApiError(message, response.status, classifyHttpError(response.status));
}

export async function analyzeProjectRequest(
  requestText: string,
  options?: {
    sourceFilename?: string | null;
    saveToHistory?: boolean;
    analysisMode?: AnalysisMode;
  }
): Promise<AnalyzeResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE}/analyze`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        request_text: requestText,
        source_filename: options?.sourceFilename ?? null,
        save_to_history: options?.saveToHistory ?? true,
        analysis_mode: options?.analysisMode ?? 'rule_based',
      }),
    },
    ANALYSIS_TIMEOUT_MS,
    'analysis request'
  );

  if (!response.ok) {
    await throwApiError(response, `Analysis request failed (HTTP ${response.status}).`);
  }

  return (await response.json()) as AnalyzeResponse;
}

export async function uploadDocumentFile(file: File): Promise<UploadExtractResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetchWithTimeout(
    `${API_BASE}/upload`,
    {
      method: 'POST',
      body: formData,
    },
    NORMAL_TIMEOUT_MS,
    'document upload'
  );

  if (!response.ok) {
    await throwApiError(response, `Document upload failed (HTTP ${response.status}).`);
  }

  return (await response.json()) as UploadExtractResponse;
}

export async function fetchSampleExamples(): Promise<SampleExample[]> {
  try {
    const response = await fetchWithTimeout(`${API_BASE}/examples`, {}, NORMAL_TIMEOUT_MS, 'examples request');
    if (!response.ok) return [];
    return (await response.json()) as SampleExample[];
  } catch {
    return [];
  }
}

export async function fetchHealth(): Promise<HealthResponse | null> {
  try {
    const response = await fetchWithTimeout(`${API_BASE}/health`, {}, NORMAL_TIMEOUT_MS, 'health check');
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
  const response = await fetchWithTimeout(
    `${API_BASE}/history${qs}`,
    {},
    NORMAL_TIMEOUT_MS,
    'history request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to load analysis history.');
  }
  return (await response.json()) as HistoryListItem[];
}

export async function fetchHistoryItem(id: string): Promise<AnalyzeResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE}/history/${encodeURIComponent(id)}`,
    {},
    NORMAL_TIMEOUT_MS,
    'history item request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to load saved analysis.');
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function updateHistoryItem(
  id: string,
  payload: { project_overview?: ProjectOverview; deliverables?: DeliverableItem[] }
): Promise<AnalyzeResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE}/history/${encodeURIComponent(id)}`,
    {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
    NORMAL_TIMEOUT_MS,
    'save request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to save changes.');
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function deleteHistoryItem(id: string): Promise<void> {
  const response = await fetchWithTimeout(
    `${API_BASE}/history/${encodeURIComponent(id)}`,
    { method: 'DELETE' },
    NORMAL_TIMEOUT_MS,
    'delete request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to delete history entry.');
  }
}

export async function clearAllHistory(): Promise<void> {
  const response = await fetchWithTimeout(
    `${API_BASE}/history`,
    { method: 'DELETE' },
    NORMAL_TIMEOUT_MS,
    'clear history request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to clear history.');
  }
}

export async function downloadServerExport(
  format: 'markdown' | 'docx',
  analysis: AnalyzeResponse
): Promise<void> {
  const response = await fetchWithTimeout(
    `${API_BASE}/export/${format}`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ analysis }),
    },
    NORMAL_TIMEOUT_MS,
    `${format.toUpperCase()} export`
  );
  if (!response.ok) {
    await throwApiError(response, `Failed to export ${format.toUpperCase()}.`);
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
  const response = await fetchWithTimeout(
    `${API_BASE}/analyses/${encodeURIComponent(analysisId)}/clarifications`,
    {},
    NORMAL_TIMEOUT_MS,
    'clarifications request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to load clarifications.');
  }
  return (await response.json()) as ClarificationResponse;
}

export async function saveClarifications(
  analysisId: string,
  answers: { question_id: string; answer_text: string | null }[]
): Promise<ClarificationResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE}/analyses/${encodeURIComponent(analysisId)}/clarifications`,
    {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers }),
    },
    NORMAL_TIMEOUT_MS,
    'save clarifications request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to save clarification answers.');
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
  const response = await fetchWithTimeout(
    `${API_BASE}/analyses/${encodeURIComponent(analysisId)}/refine`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        analysis_mode: payload.analysisMode,
        answers: payload.answers,
      }),
    },
    ANALYSIS_TIMEOUT_MS,
    'brief refinement request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to refine analysis.');
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function fetchProjectVersions(projectId: string): Promise<HistoryListItem[]> {
  const response = await fetchWithTimeout(
    `${API_BASE}/projects/${encodeURIComponent(projectId)}/versions`,
    {},
    NORMAL_TIMEOUT_MS,
    'project versions request'
  );
  if (!response.ok) {
    await throwApiError(response, 'Failed to load project versions.');
  }
  return (await response.json()) as HistoryListItem[];
}
