import { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { fmtTime } from '../../app/format';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { Avatar, BackButton, Button, Chip, ChevronLink, PageHeader, TextField, cx } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';
import { Composer, MessageList } from '../shared/ChatThread';

/** H01 · Chat del contratista: lista + detalle; en móvil el detalle sustituye la lista. */
export function Messages() {
  useTitle('Mensajes');
  const query = useQuery();
  const selected = query.get('w');
  const [q, setQ] = useState('');
  const threads = useRemote((api) => api.listChatThreads(), []);
  const thread = useRemote((api) => (selected ? api.getChatMessages(selected) : Promise.resolve(null)), [selected]);
  const send = useAction();

  useEffect(() => {
    const t = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        threads.reload();
        if (selected) thread.reload();
      }
    }, 15000);
    return () => window.clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selected]);

  const select = (wid: string | null) => navigate(wid ? `/mensajes?w=${encodeURIComponent(wid)}` : '/mensajes', { replace: true });

  async function onSend(text: string) {
    if (!selected) return false;
    const res = await send.run((api) => api.sendChatMessage({ text, worker_id: selected }));
    if (res) {
      thread.setData(res);
      threads.reload();
      return true;
    }
    return false;
  }

  return (
    <>
      <PageHeader
        title="Mensajes"
        subtitle="Conversaciones web · ofertas y respuestas. WhatsApp es otro canal."
        actions={
          <Button variant="secondary" onClick={() => { threads.reload(); thread.reload(); }}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" /> Actualizar
          </Button>
        }
      />
      <div className="grid gap-4 md:grid-cols-[300px_1fr]">
        <section aria-label="Conversaciones" className={cx('min-w-0', selected && 'hidden md:block')}>
          <TextField label="Buscar persona" value={q} onChange={(e) => setQ(e.target.value)} />
          <Loadable state={threads}>
            {(t) => {
              const list = t.threads.filter((x) => !q.trim() || x.alias.toLowerCase().includes(q.trim().toLowerCase()));
              if (list.length === 0) return <div className="mt-3"><EmptyState title="Sin conversaciones">Las ofertas enviadas abren una conversación.</EmptyState></div>;
              return (
                <ul className="mt-3 divide-y divide-linea rounded-xl border border-linea bg-white">
                  {list.map((x) => (
                    <li key={x.worker_id}>
                      <button
                        type="button"
                        aria-current={selected === x.worker_id ? 'true' : undefined}
                        onClick={() => select(x.worker_id)}
                        className={cx('flex w-full items-start gap-3 px-3 py-3 text-left', selected === x.worker_id ? 'bg-menta' : 'hover:bg-panel')}
                      >
                        <Avatar name={x.alias} size="sm" />
                        <span className="min-w-0 flex-1">
                          <span className="flex items-center justify-between gap-2">
                            <span className="truncate font-bold">{x.alias}</span>
                            <span className="text-xs text-suave">{fmtTime(x.last_message_at)}</span>
                          </span>
                          <span className="block truncate text-sm text-suave">{x.last_message_text ?? 'Sin mensajes'}</span>
                          {x.has_open_offer && <Chip tone="warn" className="mt-1">Oferta enviada</Chip>}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              );
            }}
          </Loadable>
        </section>

        <section aria-label="Conversación activa" className={cx('flex min-h-[420px] min-w-0 flex-col rounded-xl border border-linea bg-white', !selected && 'hidden md:flex')}>
          {!selected ? (
            <div className="m-auto p-6 text-center text-suave">Elige una conversación.</div>
          ) : (
            <>
              <header className="flex flex-wrap items-center justify-between gap-2 border-b border-linea px-4 py-3">
                <div className="flex items-center gap-2">
                  <span className="md:hidden">
                    <BackButton label="" onClick={() => select(null)} />
                  </span>
                  <h2 className="font-bold">{threads.data?.threads.find((x) => x.worker_id === selected)?.alias ?? selected}</h2>
                  {threads.data?.threads.find((x) => x.worker_id === selected)?.has_open_offer && <Chip tone="warn">Oferta enviada</Chip>}
                </div>
                <ChevronLink onClick={() => navigate(`/personas/${encodeURIComponent(selected)}`)}>Ver perfil</ChevronLink>
              </header>
              <div className="max-h-[60vh] flex-1 overflow-y-auto px-4 py-4">
                <Loadable state={thread}>{(t) => (t ? <MessageList thread={t} mine="CONTRACTOR" /> : null)}</Loadable>
              </div>
              <div className="border-t border-linea p-3">
                {send.error && <div className="mb-2"><ErrorState compact error={send.error} /></div>}
                <Composer onSend={onSend} busy={send.busy} />
              </div>
            </>
          )}
        </section>
      </div>
    </>
  );
}
