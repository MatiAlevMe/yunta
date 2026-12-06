import { useEffect, useRef, useState } from 'react';
import { Mic, Square } from 'lucide-react';
import type { WebChatThreadResponse } from '../../contracts/types';
import { useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { Button, Notice } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';
import { Composer, MessageList } from '../shared/ChatThread';

/** H03 Chat web · H04 Interpretación de audio · H05 Voz o conexión no disponible. */
export function WorkerChat() {
  useTitle('Chat');
  const thread = useRemote((api) => api.getChatMessages(), []);
  const send = useAction();
  const [online, setOnline] = useState(typeof navigator === 'undefined' ? true : navigator.onLine);

  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener('online', on);
    window.addEventListener('offline', off);
    const t = window.setInterval(() => navigator.onLine && thread.reload(), 15000);
    return () => {
      window.removeEventListener('online', on);
      window.removeEventListener('offline', off);
      window.clearInterval(t);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function sendText(text: string): Promise<boolean> {
    const r = await send.run((api) => api.sendChatMessage({ text }));
    if (r) thread.setData(r);
    return Boolean(r);
  }

  return (
    <>
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-2xl font-black">Chat web</h1>
        <span className="text-xs text-suave">Canal web · no es WhatsApp</span>
      </div>
      <Loadable state={thread}>
        {(t) => (
          <>
            <MessageList thread={t} mine="WORKER" busy={send.busy} onQuickReply={(id) => void sendText(id)} />
            <div className="sticky bottom-20 mt-4 space-y-2 bg-white pt-2">
              {!online && (
                <Notice tone="warn" title="Sin conexión">
                  Tus mensajes no se envían sin conexión. No se enviará una acción automáticamente.
                </Notice>
              )}
              {send.error && <ErrorState compact error={send.error} />}
              {t.voice_enabled ? (
                <Recorder disabled={!online || send.busy} onSent={(r) => thread.setData(r)} />
              ) : (
                <Notice tone="neutral" title="Voz no disponible">
                  Usa texto. No se enviará una acción automáticamente.
                </Notice>
              )}
              <Composer onSend={sendText} busy={send.busy} disabled={!online} />
            </div>
          </>
        )}
      </Loadable>
    </>
  );
}

function Recorder({ disabled, onSent }: { disabled: boolean; onSent: (r: WebChatThreadResponse) => void }) {
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);
  const [recording, setRecording] = useState(false);
  const [micError, setMicError] = useState<string | null>(null);
  const upload = useAction();

  async function start() {
    setMicError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const r = new MediaRecorder(stream);
      chunks.current = [];
      r.ondataavailable = (e) => e.data.size > 0 && chunks.current.push(e.data);
      r.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunks.current, { type: r.mimeType || 'audio/webm' });
        const res = await upload.run((api) => api.sendChatAudio(blob));
        if (res) onSent(res);
      };
      r.start();
      rec.current = r;
      setRecording(true);
    } catch {
      setMicError('No pude usar el micrófono. Puedes escribir lo que necesitas.');
    }
  }

  function stop() {
    rec.current?.stop();
    setRecording(false);
  }

  return (
    <div>
      {micError && <Notice tone="warn" title="Voz no disponible">{micError}</Notice>}
      {upload.error && (
        <Notice tone="warn" title="No pude procesar tu nota de voz">
          Tu cupo no ha cambiado. Puedes escribir lo que necesitas o volver a intentarlo.
        </Notice>
      )}
      <Button variant="secondary" disabled={disabled} busy={upload.busy} onClick={() => (recording ? stop() : void start())} aria-pressed={recording}>
        {recording ? <Square className="h-4 w-4" aria-hidden="true" /> : <Mic className="h-4 w-4" aria-hidden="true" />}
        {recording ? 'Detener y enviar nota de voz' : 'Grabar nota de voz'}
      </Button>
    </div>
  );
}
