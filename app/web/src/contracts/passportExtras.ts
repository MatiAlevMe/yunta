/** Contratos complementarios verificados contra el backend de `develop` (passport, agentes y faenas). */

export interface PassportRevision {
  id: string;
  profile_version: number;
  action: string;
  source: string;
  actor_type: string;
  actor_id: string;
  changes: Record<string, unknown>;
  llm_trace_ids: string[];
  interview_session_id: string | null;
  enrichment_plan_id: string | null;
  reason: string;
  created_at: string;
}

export interface PassportOpportunity {
  faena_id: string;
  title: string;
  location_label: string;
  start_at: string;
  end_at: string;
  pay_minor: number | null;
  pay_unit: string;
  required_skills: string[];
  reasons?: string[];
}

export interface PassportOpportunities {
  worker_id: string;
  snapshot_version: number;
  compatible: PassportOpportunity[];
  excluded: PassportOpportunity[];
  reserves_slot: false;
  note: string;
}

export interface PassportShareItem {
  id: string;
  scope: { sections?: string[] };
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
  status: string;
  access_count: number;
  last_accessed_at: string | null;
  token?: string;
  share_path?: string;
  share_page_path?: string;
}

export interface SharedPassport {
  disclaimer: string;
  shared_scope: string[];
  expires_at: string;
  read_only: true;
  basic_info?: { alias?: string; zone_label?: string; language?: string; availability_status?: string };
  competencies?: Array<{
    id: string;
    label_es: string;
    seasons_declared: number | null;
    years_declared: number | null;
    backing_status: string;
  }>;
  labor_history?: {
    items?: Array<{ assignment_id: string; faena_title: string; start_at: string; proof_status: string }>;
    indicators?: Record<string, number | Record<string, number>>;
  };
  [section: string]: unknown;
}

export interface EvaluationQuestion {
  key: string;
  es: string;
  ht: string;
}

export interface EvaluationCatalog {
  answers: string[];
  counted_answers: string[];
  directions: Record<'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER', EvaluationQuestion[]>;
}

export interface EvaluationProposal {
  contract_version: 'evaluation_proposal.v1';
  assignment_id: string;
  direction: 'WORKER_TO_CONTRACTOR' | 'CONTRACTOR_TO_WORKER';
  proposed_answers: Array<{ question: string; answer: string }>;
  unanswered_questions: string[];
  observed_competencies: string[];
  action_hint: 'SUBMIT' | 'RECTIFY';
  existing_evaluation_id: string | null;
  shift_closed: boolean;
  proof_status: string | null;
  submit_body: Record<string, unknown>;
  requires_confirmation: true;
  mutates_state: false;
  prompt_version: string;
}

export interface FaenaUpdatePayload {
  expected_version: number;
  title?: string;
  location_label?: string;
  start_at?: string;
  end_at?: string;
  capacity?: number;
  declared_pay_minor?: number;
}

export const EVALUATION_ANSWER_LABEL: Record<string, string> = {
  SI: 'Sí',
  NO: 'No',
  NO_APLICA: 'No aplica',
  NO_SE: 'No sé',
  PREFIERO_NO_RESPONDER: 'Prefiero no responder',
};

export const SHARE_SECTION_LABEL: Record<string, string> = {
  basic_info: 'Datos básicos',
  competencies: 'Competencias',
  experience: 'Experiencia',
  availability: 'Disponibilidad',
  preferences: 'Preferencias',
  labor_history: 'Historial laboral',
  attendance: 'Asistencia',
  trust: 'Evidencias',
};
