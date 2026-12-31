export type RequirementStatus = 'confirmed' | 'unclear' | 'missing';
export type RequirementClassification = 'explicit' | 'inferred' | 'pending' | 'excluded';
export type QuestionPriority = 'high' | 'medium' | 'low';
export type DeliverableStatus = 'confirmed' | 'to_be_confirmed';
export type ConflictSeverity = 'high' | 'medium' | 'low';
export type IssueType = 'contradiction' | 'scope_tension' | 'missing_clarification';
export type AnalysisMode = 'rule_based' | 'hybrid' | 'ai';
export type EnrichmentCategory =
  | 'ambiguity'
  | 'missing_information'
  | 'requirement_relationship'
  | 'scope_conflict'
  | 'clarification_question'
  | 'planning_suggestion'
  | 'disagreement';

export interface EnrichmentFinding {
  category: EnrichmentCategory;
  title: string;
  description: string;
  evidence: string;
  explanation: string;
  suggested_question?: string | null;
  confidence: number;
  related_baseline_title?: string | null;
}

export interface RejectedFinding {
  title: string;
  category: string;
  evidence?: string | null;
  reason: string;
}

export interface EngineMetadata {
  requested_mode: AnalysisMode;
  effective_mode: AnalysisMode;
  provider: string;
  model: string | null;
  fallback_used: boolean;
  provider_fallback_used?: boolean;
  fallback_reason: string | null;
  evidence_verified_count: number;
  evidence_rejected_count: number;
  latency_ms: number;
  enrichment_attempted?: boolean;
  enrichment_succeeded?: boolean;
  enrichment_accepted_count?: number;
  enrichment_rejected_count?: number;
  disagreements_count?: number;
  deadline_seconds?: number | null;
}

export interface RequirementItem {
  id: string;
  title: string;
  description: string;
  status: RequirementStatus;
  classification?: RequirementClassification;
  evidence: string | null;
  explanation: string;
  category: string;
  suggestion?: string | null;
  is_exclusion?: boolean;
  confidence?: number;
  confidence_reason?: string;
}

export interface ConflictItem {
  id: string;
  title: string;
  severity: ConflictSeverity;
  issue_type?: IssueType;
  description: string;
  reason?: string;
  evidence: string;
}

export interface DevelopmentTask {
  id: string;
  title: string;
  phase: string;
  category: string;
  priority: QuestionPriority;
  classification?: 'explicit' | 'inferred' | 'pending';
  reason?: string;
  depends_on?: string[];
  status: DeliverableStatus;
}

export interface TechRecommendation {
  layer: string;
  technology: string;
  rationale: string;
}

export interface RoadmapPhase {
  id: string;
  name: string;
  goal: string;
  timing_label: string;
  dependencies?: string[];
  deliverables: string[];
  task_count?: number;
}

export interface ProjectOverview {
  title: string;
  summary: string;
  project_type: string;
  objectives: string[];
  confirmed_requirements: string[];
  unclear_requirements: string[];
  missing_information: string[];
  constraints_and_responsibilities: string[];
  open_decisions: string[];
  delivery_date: string;
  exclusions: string[];
}

export interface DeliverableItem {
  id: string;
  title: string;
  description: string;
  status: DeliverableStatus;
  completed: boolean;
  evidence?: string | null;
  source_category: string;
}

export interface ClientQuestion {
  id: string;
  question: string;
  category: string;
  priority: QuestionPriority;
  rationale: string;
  related_item_id?: string | null;
}

export interface AnalysisSummary {
  confirmed_count: number;
  unclear_count: number;
  missing_count: number;
  exclusions_count: number;
  explicit_count?: number;
  inferred_count?: number;
  pending_count?: number;
  excluded_count?: number;
  conflicts_count?: number;
  contradictions_count?: number;
  scope_tensions_count?: number;
  duplicates_removed?: number;
  total_questions: number;
  high_priority_questions: number;
  clarity_score: number;
  clarity_label: string;
  word_count: number;
  character_count: number;
  analysis_mode?: string;
}

export interface AnalyzeResponse {
  original_request: string;
  confirmed: RequirementItem[];
  unclear: RequirementItem[];
  missing: RequirementItem[];
  project_overview: ProjectOverview;
  deliverables: DeliverableItem[];
  client_questions: ClientQuestion[];
  summary: AnalysisSummary;
  history_id?: string | null;
  source_filename?: string | null;
  conflicts: ConflictItem[];
  development_tasks: DevelopmentTask[];
  tech_recommendations: TechRecommendation[];
  roadmap: RoadmapPhase[];
  created_at?: string;
  updated_at?: string;
  engine_metadata?: EngineMetadata | null;
  ai_suggestions?: EnrichmentFinding[];
  ai_disagreements?: EnrichmentFinding[];
  rejected_ai_findings?: RejectedFinding[];
  project_id?: string | null;
  parent_analysis_id?: string | null;
  analysis_version?: number;
  refined_input?: string | null;
}

export interface SampleExample {
  id: string;
  label: string;
  category: string;
  request_text: string;
}

export interface UploadExtractResponse {
  filename: string;
  file_type: string;
  character_count: number;
  word_count: number;
  extracted_text: string;
}

export interface HistoryListItem {
  id: string;
  project_id?: string | null;
  parent_analysis_id?: string | null;
  analysis_version?: number;
  created_at: string;
  updated_at: string;
  title: string;
  project_type: string;
  request_preview: string;
  source_filename?: string | null;
  clarity_score: number;
  confirmed_count: number;
  unclear_count: number;
  missing_count: number;
  requested_mode?: string;
  effective_mode?: string;
  provider_name?: string;
  fallback_used?: boolean;
  enrichment_attempted?: boolean;
  enrichment_succeeded?: boolean;
}

export interface ClarificationItem {
  id: string;
  analysis_id: string;
  project_id: string;
  question_id: string;
  question_text: string;
  category: string;
  priority: string;
  rationale: string;
  answer_text: string | null;
  is_answered: boolean;
  created_at: string;
  updated_at: string;
}

export interface ClarificationResponse {
  analysis_id: string;
  total_count: number;
  answered_count: number;
  unanswered_count: number;
  clarifications: ClarificationItem[];
}

export interface HealthResponse {
  status: string;
  service: string;
  version?: string;
  database?: string;
  demo_mode?: boolean;
  persistence_enabled?: boolean;
  engine?: {
    enabled: boolean;
    provider: string;
    mode: string;
    configured?: boolean;
    default_mode?: AnalysisMode;
    available_modes?: AnalysisMode[];
  };
}
