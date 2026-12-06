import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Send } from 'lucide-react';
import type { WebChatMessage, WebChatThreadResponse } from '../../contracts/types';
import { fmtTime } from '../../app/format';
import { Button, cx } from '../../ui/primitives';

/** Burbujas de chat reutilizables (H01 contratista, H03–H05 trabajador). */
export function MessageList({
  thread,
  mine,
  onQuickReply,
  busy,
}: {
  thread: WebChatThreadResponse;
  mine: 'WORKER' | 'CONTRACTOR';
  onQuickReply?: (text: string) => void;
  busy?: boolean;
}) {
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ block: 'end' });
  }, [thread.messages.length]);
  const lastWithButtons = [...thread.messages].reverse().find((m) => m.buttons.length > 0 && m.direction === 'OUTBOUND');

  return (
    <div role="log" aria-live="polite" aria-label="Conversación" className="space-y-3">
      {thread.messages.length === 0 && <p className="py-6 text-center text-sm text-suave">Todavía no hay mensajes.</p>}
      {thread.messages.map((m: WebChatMessage) => {
        const own = m.sender_role === mine;
        return (
          <div key={m.id} className={cx('flex', own ? 'justify-end' : 'justify-start')}>
            <div className={cx('max-w-[85%] rounded-2xl px-4 py-2.5 text-[15px]', own ? 'rounded-br-md bg-accion text-white' : 'rounded-bl-md bg-menta text-tinta')}>
              {m.kind === 'AUDIO_TRANSCRIPT' && <p className={cx('mb-1 text-xs font-bold', own ? 'text-white/80' : 'text-suave')}>Nota de voz transcrita</p>}
              <p className="whitespace-pre-wrap">{m.text}</p>
              <p className={cx('mt-1 text-right text-xs', own ? 'text-white/75' : 'text-suave')}>
                <span className="sr-only">{own ? 'Enviado' : 'Recibido'} a las </span>
                {fmtTime(m.created_at)}
              </p>
            </div>
          </div>
        );
      })}
      {onQuickReply && lastWithButtons && lastWithButtons === thread.messages[thread.messages.length - 1] && (
        <div className="flex flex-wrap gap-2" aria-label="Respuestas rápidas">
          {lastWithButtons.buttons.map((b) => (
            <Button key={b.id} variant="secondary" disabled={busy} onClick={() => onQuickReply(b.id)}>
              {b.title}
            </Button>
          ))}
        </div>
      )}
      <div ref={end} />
    </div>
  );
}

export function Composer({ onSend, busy, disabled, placeholder = 'Escribir mensaje…' }: { onSend: (text: string) => Promise<boolean>; busy?: boolean; disabled?: boolean; placeholder?: string }) {
  const [text, setText] = useState('');
  async function submit(e: FormEvent) {
    e.preventDefault();
    const t = text.trim();
    if (!t) return;
    if (await onSend(t)) setText('');
  }
  return (
    <form onSubmit={submit} className="flex items-end gap-2">
      <label className="sr-only" htmlFor="chat-input">
        Mensaje
      </label>
      <input id="chat-input" className="y-input" placeholder={placeholder} value={text} onChange={(e) => setText(e.target.value)} disabled={disabled} maxLength={1000} autoComplete="off" />
      <Button type="submit" busy={busy} disabled={disabled || !text.trim()} aria-label="Enviar">
        <Send className="h-4 w-4" aria-hidden="true" />
        <span className="hidden sm:inline">Enviar</span>
      </Button>
    </form>
  );
}
