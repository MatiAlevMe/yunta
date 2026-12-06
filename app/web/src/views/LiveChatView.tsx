import { type ChangeEvent, useCallback, useEffect, useRef, useState } from 'react';
import {
  Globe2,
  Mic,
  RefreshCw,
  Send,
  ShieldCheck,
  Square,
  Upload,
  Volume2,
} from 'lucide-react';
import type { YuntaApiClient } from '../api';
import { ErrorBanner } from '../components/ErrorBanner';
import {
  YuntaApiError,
  type ApiErrorDetail,
  type AuthUser,
  type WebChatMessage,
  type WebChatThreadResponse,
  type WebChatThreadSummary,
} from '../contracts/types';

interface LiveChatViewProps {
  api: YuntaApiClient;
  role: AuthUser['role'];
  actorId: string;
  selectedWorkerId: string;
  onSelectWorkerId: (workerId: string) => void;
  isOffline: boolean;
  onMutated: () => Promise<void>;
  readOnly: boolean;
}

const CHAT_I18N = {
  es: {
    title: 'Canal Operativo en Vivo (Core + Voz D23)',
    subtitle:
      'Conectado directo al motor de cupos, outbox FIFO, idioma es/ht y transcripción ElevenLabs con eco escrito obligatorio.',
    threadsTitle: 'Trabajadores del tenant',
    refresh: 'Actualizar',
    statusChip: 'ESTADO',
    helpChip: 'AYUDA',
    placeholderWorker: 'Escribe un comando (SI A, NO A, CANCELAR A, ESTADO) o mensaje...',
    placeholderContractor: 'Escribe un aviso o respuesta al trabajador (se traduce si usa Kreyòl)...',
    send: 'Enviar',
    recordStart: 'Nota de voz',
    recordStop: 'Detener y transcribir',
    uploadAudio: 'Subir audio',
    voiceDisabledTip: 'Voz ElevenLabs apagada en backend (solo texto y botones).',
    pendingEchoBanner:
      'Eco de voz pendiente: confirma con el botón "1 · Confirmar" o escribe "1" para ejecutar en el Core.',
    emptyThread:
      'No hay mensajes todavía. Envía una oferta desde Contratista o escribe ESTADO / AYUDA.',
    openOfferBadge: 'Oferta abierta',
    readOnlyNote: 'Modo solo lectura (Revisor): puedes auditar los hilos sin enviar mensajes.',
    micDenied: 'No se pudo acceder al micrófono del navegador.',
    offlineNote: 'Sin conexión: el chat en vivo pausa la sincronización hasta recuperar red.',
    senderWorker: 'Trabajador',
    senderContractor: 'Contratista',
    senderSystem: 'Sistema Yunta',
  },
  ht: {
    title: 'Chanèl Operasyonèl An Dirèk (Core + Vwa D23)',
    subtitle:
      'Konekte dirèk ak motè plas yo, outbox FIFO, lang es/ht ak transkripsyon ElevenLabs ak eko ekri obligatwa.',
    threadsTitle: 'Travayè nan tenant lan',
    refresh: 'Rafrechi',
    statusChip: 'ESTATI',
    helpChip: 'AYUDA',
    placeholderWorker: 'Ekri yon kòmand (WI A, NON A, ANILE A, ESTATI) oswa mesaj...',
    placeholderContractor: 'Ekri yon mesaj pou travayè a...',
    send: 'Voye',
    recordStart: 'Nòt vokal',
    recordStop: 'Kanpe epi transkri',
    uploadAudio: 'Chaje odyo',
    voiceDisabledTip: 'Vwa ElevenLabs dezaktive nan sèvè a (tèks ak bouton sèlman).',
    pendingEchoBanner:
      'Eko vwa ap tann konfimasyon: peze "1 · Konfime" oswa ekri "1" pou konfime nan sistèm lan.',
    emptyThread:
      'Pa gen mesaj ankò. Voye yon òf depi Kontratis la oswa ekri ESTATI / AYUDA.',
    openOfferBadge: 'Òf louvri',
    readOnlyNote: 'Mòd lekti sèlman (Revizè): ou ka gade mesaj yo san voye anyen.',
    micDenied: 'Nou pa t kapab ouvri mikwofòn navigatè a.',
    offlineNote: 'San entènèt: chat la pran poz jiskaske koneksyon an retounen.',
    senderWorker: 'Travayè',
    senderContractor: 'Kontratis',
    senderSystem: 'Sistèm Yunta',
  },
} as const;

function inferAudioMimeType(file: File): string {
  const rawType = (file.type || '').split(';')[0].trim().toLowerCase();
  if (rawType && rawType !== 'application/octet-stream') {
    return rawType;
  }
  const lowerName = file.name.toLowerCase();
  const extMap: Record<string, string> = {
    '.ogg': 'audio/ogg',
    '.opus': 'audio/opus',
    '.mp3': 'audio/mpeg',
    '.wav': 'audio/wav',
    '.m4a': 'audio/mp4',
    '.webm': 'audio/webm',
  };
  for (const [ext, mime] of Object.entries(extMap)) {
    if (lowerName.endsWith(ext)) return mime;
  }
  return 'audio/webm';
}

function formatTime(isoStr: string): string {
  try {
    const dt = new Date(isoStr);
    if (Number.isNaN(dt.getTime())) return isoStr;
    return dt.toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit' });
  } catch {
    return isoStr;
  }
}

export function LiveChatView({
  api,
  role,
  actorId,
  selectedWorkerId,
  onSelectWorkerId,
  isOffline,
  onMutated,
  readOnly,
}: LiveChatViewProps) {
  const isWorker = role === 'WORKER';
  const activeWorkerId = isWorker ? actorId : selectedWorkerId || 'W01';

  const [threads, setThreads] = useState<WebChatThreadSummary[]>([]);
  const [threadData, setThreadData] = useState<WebChatThreadResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const [recordSeconds, setRecordSeconds] = useState(0);
  const [draft, setDraft] = useState('');
  const [error, setError] = useState<ApiErrorDetail | string | null>(null);

  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const lang: 'es' | 'ht' = threadData?.language === 'ht' ? 'ht' : 'es';
  const t = CHAT_I18N[isWorker ? lang : 'es'];

  const loadChat = useCallback(
    async (silent = false) => {
      if (isOffline) {
        if (!silent) setLoading(false);
        return;
      }
      if (!silent) setLoading(true);
      try {
        if (isWorker) {
          const msgRes = await api.getChatMessages();
          setThreadData(msgRes);
        } else {
          const [threadsRes, msgRes] = await Promise.all([
            api.listChatThreads(),
            api.getChatMessages(activeWorkerId),
          ]);
          setThreads(threadsRes.threads);
          setThreadData(msgRes);
        }
        if (!silent) setError(null);
      } catch (err) {
        if (!silent) {
          setError(
            err instanceof YuntaApiError ? err.detail : 'No se pudo cargar el chat en vivo.',
          );
        }
      } finally {
        if (!silent) setLoading(false);
      }
    },
    [api, activeWorkerId, isOffline, isWorker],
  );

  useEffect(() => {
    void loadChat(false);
  }, [loadChat]);

  useEffect(() => {
    if (isOffline) return;
    const timer = window.setInterval(() => {
      void loadChat(true);
    }, 2500);
    return () => window.clearInterval(timer);
  }, [isOffline, loadChat]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [threadData?.messages.length]);

  useEffect(() => {
    if (!recording) {
      setRecordSeconds(0);
      return;
    }
    const timer = window.setInterval(() => {
      setRecordSeconds((prev) => prev + 1);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [recording]);

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((tr) => tr.stop());
    };
  }, []);

  const handleSendText = async (overrideText?: string, overrideLang?: 'es' | 'ht') => {
    const clean = (overrideText ?? draft).trim();
    if (!clean || busy || readOnly || isOffline) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.sendChatMessage({
        text: clean,
        worker_id: isWorker ? undefined : activeWorkerId,
        language: overrideLang,
      });
      setThreadData(res);
      if (overrideText === undefined) setDraft('');
      if (!isWorker) {
        const listRes = await api.listChatThreads();
        setThreads(listRes.threads);
      }
      if (res.mutated_core) {
        await onMutated();
      }
    } catch (err) {
      setError(err instanceof YuntaApiError ? err.detail : 'No se pudo enviar el mensaje.');
    } finally {
      setBusy(false);
    }
  };

  const handleToggleLanguage = async (nextLang: 'es' | 'ht') => {
    if (busy || readOnly || isOffline || !isWorker || lang === nextLang) return;
    await handleSendText(nextLang === 'ht' ? 'IDIOMA HT' : 'IDIOMA ES', nextLang);
  };

  const sendAudioBlob = async (audioBlob: Blob, targetWorkerId?: string) => {
    if (audioBlob.size <= 0 || readOnly || isOffline) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.sendChatAudio(audioBlob, targetWorkerId);
      setThreadData(res);
      if (!isWorker) {
        const listRes = await api.listChatThreads();
        setThreads(listRes.threads);
      }
    } catch (err) {
      setError(
        err instanceof YuntaApiError
          ? err.detail
          : 'No se pudo transcribir el audio.',
      );
    } finally {
      setBusy(false);
    }
  };

  const handleAudioFileChange = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (!file || busy || readOnly || isOffline) return;
    const mimeType = inferAudioMimeType(file);
    const typedBlob =
      file.type && file.type.split(';')[0].trim().toLowerCase() === mimeType
        ? file
        : new Blob([file], { type: mimeType });
    await sendAudioBlob(typedBlob, isWorker ? undefined : activeWorkerId);
  };

  const handleToggleRecording = async () => {
    if (busy || readOnly || isOffline) return;
    if (recording && recorderRef.current) {
      recorderRef.current.stop();
      setRecording(false);
      return;
    }

    if (
      typeof navigator === 'undefined' ||
      !navigator.mediaDevices?.getUserMedia ||
      typeof MediaRecorder === 'undefined'
    ) {
      setError(t.micDenied);
      return;
    }

    setError(null);
    const targetWorkerForRecording = isWorker ? undefined : activeWorkerId;
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '';
      const recorder = mimeType
        ? new MediaRecorder(stream, { mimeType })
        : new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (ev: BlobEvent) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((tr) => tr.stop());
        streamRef.current = null;
        const blob = new Blob(chunksRef.current, {
          type: recorder.mimeType || 'audio/webm',
        });
        chunksRef.current = [];
        void sendAudioBlob(blob, targetWorkerForRecording);
      };
      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);
    } catch {
      setError(t.micDenied);
    }
  };

  const messages: WebChatMessage[] = threadData?.messages ?? [];
  const voiceEnabled = Boolean(threadData?.voice_enabled);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-lg font-extrabold text-slate-900">{t.title}</h2>
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-bold text-emerald-900">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Core en vivo
            </span>
            {voiceEnabled && (
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 px-2.5 py-0.5 text-xs font-bold text-indigo-900">
                <Volume2 className="h-3.5 w-3.5" aria-hidden="true" />
                ElevenLabs STT + Eco D23
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-slate-600">{t.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {isWorker && (
            <div className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-slate-50 p-1">
              <Globe2 className="ml-1.5 h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
              <button
                type="button"
                onClick={() => void handleToggleLanguage('es')}
                disabled={busy || readOnly || isOffline}
                className={`rounded-md px-2.5 py-1 text-xs font-bold transition ${
                  lang === 'es'
                    ? 'bg-slate-900 text-white'
                    : 'text-slate-700 hover:bg-slate-200'
                }`}
              >
                Español (es)
              </button>
              <button
                type="button"
                onClick={() => void handleToggleLanguage('ht')}
                disabled={busy || readOnly || isOffline}
                className={`rounded-md px-2.5 py-1 text-xs font-bold transition ${
                  lang === 'ht'
                    ? 'bg-slate-900 text-white'
                    : 'text-slate-700 hover:bg-slate-200'
                }`}
              >
                Kreyòl Ayisyen (ht)
              </button>
            </div>
          )}

          <button
            type="button"
            onClick={() => void loadChat(false)}
            disabled={loading || busy || isOffline}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            {t.refresh}
          </button>
        </div>
      </div>

      {isOffline && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-xs font-semibold text-amber-900">
          {t.offlineNote}
        </div>
      )}

      {readOnly && (
        <div className="rounded-lg border border-slate-300 bg-slate-100 px-4 py-2 text-xs font-semibold text-slate-800">
          {t.readOnlyNote}
        </div>
      )}

      <ErrorBanner
        error={error}
        onRetry={() => void loadChat(false)}
        onDismiss={() => setError(null)}
      />

      <div className={`grid gap-4 ${isWorker ? 'grid-cols-1' : 'lg:grid-cols-[290px,1fr]'}`}>
        {!isWorker && (
          <aside className="rounded-xl border border-slate-200 bg-white p-3 shadow-sm">
            <h3 className="mb-2 px-1 text-xs font-extrabold uppercase tracking-wide text-slate-600">
              {t.threadsTitle}
            </h3>
            <div className="space-y-1.5">
              {threads.map((th) => {
                const active = th.worker_id === activeWorkerId;
                return (
                  <button
                    key={th.worker_id}
                    type="button"
                    onClick={() => onSelectWorkerId(th.worker_id)}
                    className={`w-full rounded-lg border p-2.5 text-left transition ${
                      active
                        ? 'border-emerald-700 bg-emerald-50'
                        : 'border-slate-200 bg-white hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-extrabold text-slate-900">
                        {th.worker_id} · {th.alias}
                      </span>
                      <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-bold uppercase text-slate-800">
                        {th.language}
                      </span>
                    </div>
                    {th.has_open_offer && (
                      <span className="mt-1 inline-block rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                        {t.openOfferBadge}
                      </span>
                    )}
                    <p className="mt-1 truncate text-[11px] text-slate-600">
                      {th.last_message_text || 'Sin mensajes'}
                    </p>
                  </button>
                );
              })}
            </div>
          </aside>
        )}

        <div className="flex min-h-[520px] flex-col rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-4 py-3">
            <div>
              <span className="text-sm font-extrabold text-slate-900">
                Hilo {activeWorkerId}
              </span>
              <span className="ml-2 rounded bg-slate-200 px-2 py-0.5 text-[11px] font-bold uppercase text-slate-800">
                {lang === 'ht' ? 'Kreyòl (ht)' : 'Español (es)'}
              </span>
            </div>
            {isWorker && !readOnly && (
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => void handleSendText(t.statusChip)}
                  disabled={busy || isOffline}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-800 hover:bg-slate-100 disabled:opacity-50"
                >
                  {t.statusChip}
                </button>
                <button
                  type="button"
                  onClick={() => void handleSendText(t.helpChip)}
                  disabled={busy || isOffline}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-800 hover:bg-slate-100 disabled:opacity-50"
                >
                  {t.helpChip}
                </button>
              </div>
            )}
          </div>

          {threadData?.has_pending_echo && (
            <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-xs font-bold text-amber-950">
              {t.pendingEchoBanner}
            </div>
          )}

          <div className="flex-1 space-y-3 overflow-y-auto bg-slate-100/70 p-4">
            {messages.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-300 bg-white p-6 text-center text-xs font-medium text-slate-600">
                {t.emptyThread}
              </div>
            ) : (
              messages.map((msg) => {
                const isOwnBubble = isWorker
                  ? msg.sender_role === 'WORKER'
                  : msg.sender_role === 'CONTRACTOR';
                const senderLabel =
                  msg.sender_role === 'WORKER'
                    ? `${t.senderWorker} (${msg.worker_id})`
                    : msg.sender_role === 'CONTRACTOR'
                      ? t.senderContractor
                      : t.senderSystem;

                return (
                  <div
                    key={msg.id}
                    className={`flex flex-col ${isOwnBubble ? 'items-end' : 'items-start'}`}
                  >
                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-2.5 shadow-sm ${
                        isOwnBubble
                          ? 'bg-emerald-800 text-white'
                          : msg.sender_role === 'CONTRACTOR'
                            ? 'border border-blue-200 bg-blue-50 text-slate-900'
                            : 'border border-slate-200 bg-white text-slate-900'
                      }`}
                    >
                      <div className="mb-1 flex items-center justify-between gap-3 text-[10px] font-bold uppercase opacity-75">
                        <span>{senderLabel}</span>
                        <span>{formatTime(msg.created_at)}</span>
                      </div>
                      <p className="whitespace-pre-wrap text-sm leading-relaxed">{msg.text}</p>

                      {isWorker && !readOnly && msg.buttons.length > 0 && (
                        <div className="mt-2.5 flex flex-wrap gap-2">
                          {msg.buttons.map((btn) => (
                            <button
                              key={`${msg.id}-${btn.id}`}
                              type="button"
                              disabled={busy || isOffline}
                              onClick={() => void handleSendText(btn.id)}
                              className="rounded-lg border border-emerald-700 bg-emerald-50 px-3 py-1.5 text-xs font-extrabold text-emerald-950 transition hover:bg-emerald-100 disabled:opacity-50"
                            >
                              {btn.title} ({btn.id})
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })
            )}
            <div ref={bottomRef} />
          </div>

          {!readOnly && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void handleSendText();
              }}
              className="space-y-2 border-t border-slate-200 bg-white p-3"
            >
              {!voiceEnabled && (
                <p className="text-[11px] font-medium text-slate-500">{t.voiceDisabledTip}</p>
              )}
              <div className="flex flex-wrap items-center gap-2">
                {voiceEnabled && (
                  <>
                    <button
                      type="button"
                      disabled={busy || isOffline}
                      onClick={() => void handleToggleRecording()}
                      className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-bold transition ${
                        recording
                          ? 'bg-rose-700 text-white hover:bg-rose-800'
                          : 'border border-slate-300 bg-slate-50 text-slate-900 hover:bg-slate-100'
                      } disabled:opacity-50`}
                    >
                      {recording ? (
                        <>
                          <Square className="h-3.5 w-3.5" aria-hidden="true" />
                          {t.recordStop} ({recordSeconds}s)
                        </>
                      ) : (
                        <>
                          <Mic className="h-3.5 w-3.5" aria-hidden="true" />
                          {t.recordStart}
                        </>
                      )}
                    </button>

                    <input
                      ref={fileInputRef}
                      type="file"
                      accept="audio/*,.ogg,.opus,.mp3,.wav,.m4a,.webm"
                      onChange={(e) => void handleAudioFileChange(e)}
                      className="hidden"
                    />
                    <button
                      type="button"
                      disabled={busy || isOffline || recording}
                      onClick={() => fileInputRef.current?.click()}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-900 transition hover:bg-slate-100 disabled:opacity-50"
                    >
                      <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                      {t.uploadAudio}
                    </button>
                  </>
                )}

                <input
                  type="text"
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  placeholder={isWorker ? t.placeholderWorker : t.placeholderContractor}
                  disabled={busy || isOffline}
                  className="min-w-[200px] flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-emerald-700 focus:outline-none"
                />

                <button
                  type="submit"
                  disabled={busy || isOffline || !draft.trim()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-800 px-4 py-2 text-xs font-extrabold text-white transition hover:bg-emerald-900 disabled:opacity-50"
                >
                  <Send className="h-3.5 w-3.5" aria-hidden="true" />
                  {t.send}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </section>
  );
}
