export interface User {
  id: string;
  email: string;
  full_name: string;
  institution?: string | null;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface Project {
  id: string;
  title: string;
  description?: string | null;
  domain?: string | null;
  status: string;
  year_from?: number | null;
  year_to?: number | null;
  keywords: string[];
  inclusion_criteria?: string | null;
  human_approved: boolean;
  paper_count: number;
  gap_count: number;
  run_count: number;
  created_at: string;
  updated_at: string;
}

export interface ActivityItem {
  id: string;
  project_id?: string | null;
  action: string;
  entity_type: string;
  entity_id?: string | null;
  message: string;
  created_at: string;
}

export interface DashboardData {
  total_projects: number;
  total_papers: number;
  total_sessions: number;
  total_gaps: number;
  active_runs: number;
  llm_configured: boolean;
  active_llm_provider?: string | null;
  recent_projects: Project[];
  recent_activity: ActivityItem[];
  recent_runs: Array<{
    id: string;
    project_id: string;
    status: string;
    current_stage?: string | null;
    error_message?: string | null;
    created_at: string;
  }>;
}

export interface PaperAuthor {
  name: string;
  affiliation?: string | null;
  orcid?: string | null;
  position: number;
}

export interface PaperSummary {
  id: string;
  objective?: string | null;
  methodology?: string | null;
  datasets: string[];
  models_used: string[];
  key_findings: string[];
  limitations: string[];
  contributions: string[];
  future_work: string[];
  evidence_basis: string;
  generated_by?: string | null;
  updated_at: string;
}

export interface Paper {
  id: string;
  title: string;
  abstract?: string | null;
  publication_year?: number | null;
  doi?: string | null;
  arxiv_id?: string | null;
  venue?: string | null;
  source: string;
  source_url?: string | null;
  pdf_url?: string | null;
  is_open_access?: boolean | null;
  has_full_text: boolean;
  record_type: string;
  citation_count?: number | null;
  keywords: string[];
  authors: PaperAuthor[];
  reading_status?: string | null;
  screening_status?: string | null;
  screening_reason?: string | null;
  tags: string[];
  notes?: string | null;
  relevance_score?: number | null;
  project_ids: string[];
  latest_summary?: PaperSummary | null;
  created_at: string;
}

export interface ExtractedSection {
  id: string;
  section_title: string;
  content: string;
  page_start?: number | null;
  page_end?: number | null;
  order_index: number;
}

export interface DocumentBrief {
  id: string;
  original_filename: string;
  file_size_bytes: number;
  page_count: number;
  word_count: number;
  extraction_status: string;
  extraction_error?: string | null;
  detected_tables_count: number;
  needs_ocr: boolean;
  created_at: string;
}

export interface PaperDetail extends Paper {
  sections: ExtractedSection[];
  documents: DocumentBrief[];
  chunk_count: number;
  citation_ieee?: string | null;
  citation_apa?: string | null;
  citation_bibtex?: string | null;
  citation_ris?: string | null;
  related_papers: Paper[];
}

export interface AgentStep {
  id: string;
  agent_name: string;
  step_order: number;
  status: string;
  summary?: string | null;
  output_json: Record<string, unknown>;
  tokens_used: number;
  duration_ms: number;
  retry_count?: number;
  model_provider?: string | null;
  model_identifier?: string | null;
  human_approval_status?: string;
  started_at?: string | null;
  ended_at?: string | null;
  error_message?: string | null;
}

export interface WorkflowRun {
  id: string;
  project_id: string;
  status: string;
  current_stage?: string | null;
  llm_provider_used?: string | null;
  llm_model_used?: string | null;
  total_tokens_used: number;
  output_summary: Record<string, unknown>;
  error_message?: string | null;
  human_approved: boolean;
  approved_at?: string | null;
  started_at?: string | null;
  completed_at?: string | null;
  steps: AgentStep[];
  created_at: string;
}

export interface Comparison {
  id: string;
  project_id: string;
  title: string;
  paper_ids: string[];
  criteria: string[];
  matrix_rows: Array<Record<string, unknown>>;
  synthesis_notes?: string | null;
  generated_by?: string | null;
  created_at: string;
}

export interface EvidenceRecord {
  id: string;
  paper_id: string;
  chunk_id?: string | null;
  claim_text: string;
  excerpt: string;
  page_number?: number | null;
  section_title?: string | null;
  source_url?: string | null;
  support_label: string;
  similarity_score?: number | null;
}

export interface ResearchGap {
  id: string;
  project_id: string;
  title: string;
  category: string;
  explanation: string;
  existing_methods?: string | null;
  literature_limitations?: string | null;
  contradicting_evidence?: string | null;
  proposed_direction?: string | null;
  supporting_paper_ids: string[];
  confidence_level: string;
  evidence_coverage_score: number;
  coverage_caveat: string;
  review_status: string;
  user_notes?: string | null;
  generated_by?: string | null;
  evidence_records: EvidenceRecord[];
  created_at: string;
}

export interface CitationItem {
  id: string;
  project_id: string;
  paper_id: string;
  claim_text?: string | null;
  evidence_excerpt?: string | null;
  page_number?: number | null;
  section_title?: string | null;
  ieee_formatted?: string | null;
  apa_formatted?: string | null;
  bibtex_formatted?: string | null;
  ris_formatted?: string | null;
  verification_status: string;
  metadata_verified?: boolean;
  source_accessible?: boolean | null;
  http_status_code?: number | null;
  last_checked_at?: string | null;
  verification_notes?: string | null;
  overlap_score?: number | null;
  created_at: string;
}

export interface KnowledgeGraphNode {
  id: string;
  label: string;
  type: "paper" | "author" | "keyword" | "gap";
  meta?: Record<string, unknown>;
}

export interface KnowledgeGraphData {
  nodes: KnowledgeGraphNode[];
  edges: Array<{ source: string; target: string; relation: string }>;
  summary: {
    paper_nodes: number;
    author_nodes: number;
    keyword_nodes: number;
    gap_nodes: number;
    edge_count: number;
  };
}

export interface AuthorAnalytics {
  top_authors: Array<{ name: string; papers: number }>;
  top_institutions: Array<{ name: string; papers: number }>;
  total_unique_authors: number;
}

export interface SourceCoverageReport {
  project_id: string;
  total_papers: number;
  with_doi: number;
  with_abstract: number;
  with_full_text: number;
  open_access: number;
  year_range_actual: { min: number | null; max: number | null };
  source_breakdown: Array<{ source: string; count: number }>;
  reproducible_searches: Array<{
    id: string;
    query: string;
    sources: string[];
    year_from?: number | null;
    year_to?: number | null;
    results_count: number;
    source_errors: Record<string, string>;
    executed_at: string;
  }>;
  coverage_notice: string;
}

export interface UsageSummary {
  monthly_estimated_cost_usd: number;
  monthly_budget_cap_usd: number;
  recent_calls: number;
  recent_total_tokens: number;
  by_provider: Record<string, number>;
  credentials_configured: Record<string, boolean>;
}

export interface ReviewSection {
  id: string;
  heading: string;
  content: string;
  cited_paper_ids: string[];
}

export interface LiteratureReview {
  id: string;
  project_id: string;
  title: string;
  sections: ReviewSection[];
  research_questions: string[];
  research_objectives: string[];
  quality_notes: string[];
  citation_style: string;
  version_number: number;
  human_approved: boolean;
  versions: Array<{
    id: string;
    version_number: number;
    note?: string | null;
    sections_snapshot: ReviewSection[];
    created_at: string;
  }>;
  updated_at: string;
}

export interface ReportItem {
  id: string;
  project_id: string;
  report_type: string;
  export_format: string;
  title: string;
  file_size_bytes: number;
  human_approved: boolean;
  created_at: string;
}

export interface AnalyticsData {
  project_id?: string | null;
  total_papers: number;
  full_text_papers: number;
  metadata_only_papers: number;
  open_access_papers: number;
  papers_by_year: Array<{ year: string; count: number }>;
  source_distribution: Array<{ name: string; value: number }>;
  reading_status_distribution: Array<{ name: string; value: number }>;
  screening_status_distribution: Array<{ name: string; value: number }>;
  top_keywords: Array<{ keyword: string; count: number }>;
  gap_category_distribution: Array<{ name: string; value: number }>;
  methods_distribution: Array<{ name: string; value: number }>;
  trend_timeline: Array<{ year: string; total: number; open_access: number; full_text: number }>;
}

export interface EvidenceChunk {
  chunk_id: string;
  chunk_identifier: string;
  paper_id: string;
  paper_title: string;
  document_id?: string | null;
  page_number?: number | null;
  section_title?: string | null;
  source_url?: string | null;
  content: string;
  vector_score: number;
  keyword_score: number;
  combined_score: number;
  embedding_provider: string;
}

export interface SearchHistoryItem {
  id: string;
  project_id: string;
  query: string;
  sources: string[];
  year_from?: number | null;
  year_to?: number | null;
  results_count: number;
  source_errors: Record<string, string>;
  created_at: string;
}
