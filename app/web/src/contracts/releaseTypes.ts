import type { AssignmentState, LaborPassport } from './types';

export type OfflineEventType = 'CHECKIN' | 'CHECKOUT';

export interface OfflineNamespace {
  tenant_id: string;
  user_id: string;
  actor_id: string;
  demo_run_id: string;
}

export interface LocalOfflineEvent {
  local_id: string;
  event_type: OfflineEventType;
  tenant_id: string;
  user_id: string;
  actor_id: string;
  namespace_key: string;
  user_key: string;
  assignment_id: string;
  faena_id: string;
  faena_code: string;
  worker_id: string;
  worker_alias: string;
  occurred_at_device: string;
  device_timezone: string;
  expected_assignment_version: number;
  demo_run_id: string;
  created_local_at: string;
  retry_count: number;
  last_error: string | null;
  state: 'PENDING' | 'SENDING' | 'SYNCED' | 'CONFLICT' | 'FAILED';
  server_recorded_at: string | null;
  conflict_server_state: AssignmentState | null;
  proof_code?: string | null;
}

export interface FaenaUpdatePayload {
  expected_version: number;
  title?: string;
  location_label?: string;
  capacity?: number;
  declared_pay_minor?: number;
  pay_unit?: 'JORNADA' | 'HORA' | 'TRATO';
  required_skills?: string[];
}

export interface WorkerCreatePayload {
  alias: string;
  language: 'es' | 'ht';
  skills: string[];
  transport_preferences: string[];
  opt_in: boolean;
}

export interface PassportShareCreated {
  id: string;
  token: string;
  sections: string[];
  expires_at: string;
  disclaimer: string;
  share_path?: string;
  share_page_path?: string;
}

export interface SharedPassportViewDTO {
  disclaimer: string;
  shared_scope: string[];
  expires_at: string;
  read_only: true;
  basic_info?: LaborPassport['basic_info'];
  competencies?: LaborPassport['competencies'];
  experience?: Array<Record<string, unknown>>;
  availability?: LaborPassport['availability'];
  preferences?: LaborPassport['preferences'];
  labor_history?: LaborPassport['labor_history'];
  attendance?: Record<string, unknown>;
  trust?: LaborPassport['trust'];
}

export interface PassportRevisionItem {
  id: string;
  profile_version: number;
  source: string;
  actor_type: string;
  actor_id: string;
  created_at: string;
  summary?: string;
  changes?: Record<string, unknown>;
  llm_trace_ids?: string[];
}

export interface PassportRevisionsResponse {
  worker_id: string;
  revisions: PassportRevisionItem[];
}

export interface PassportOpportunityItem {
  faena_id: string;
  title?: string;
  location_label?: string;
  start_at?: string;
  end_at?: string;
  declared_pay_minor?: number;
  currency?: string;
  pay_unit?: string;
  reasons?: string[];
  eligible?: boolean;
}

export interface PassportOpportunitiesResponse {
  worker_id: string;
  reserves_slot: false;
  compatible: PassportOpportunityItem[];
  excluded: PassportOpportunityItem[];
}

export interface EvaluationQuestionItem {
  key: string;
  label_es: string;
  label_ht: string;
}

export interface EvaluationQuestionCatalogResponse {
  valid_answers: string[];
  directions: {
    WORKER_TO_CONTRACTOR: EvaluationQuestionItem[];
    CONTRACTOR_TO_WORKER: EvaluationQuestionItem[];
  };
}
