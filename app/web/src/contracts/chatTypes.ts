export interface WebChatButton {
  id: string;
  title: string;
}

export interface WebChatMessage {
  id: string;
  tenant_id: string;
  worker_id: string;
  direction: 'INBOUND' | 'OUTBOUND';
  sender_role: 'WORKER' | 'CONTRACTOR' | 'SYSTEM';
  kind: 'TEXT' | 'AUDIO_TRANSCRIPT' | 'OFFER' | 'SYSTEM';
  text: string;
  language: string;
  buttons: WebChatButton[];
  created_at: string;
}

export interface WebChatThreadSummary {
  worker_id: string;
  alias: string;
  language: string;
  message_count: number;
  last_message_text: string | null;
  last_message_at: string | null;
  last_sender_role: string | null;
  has_open_offer: boolean;
}

export interface WebChatThreadResponse {
  worker_id: string;
  language: string;
  voice_enabled: boolean;
  has_pending_echo: boolean;
  messages: WebChatMessage[];
  mutated_core?: boolean;
  transcript?: string | null;
  detected_language?: string | null;
}
