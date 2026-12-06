import { useEffect, useState } from 'react';
import type { PassportShareItem, SharedPassport } from '../../contracts/passportExtras';
import { SHARE_SECTION_LABEL } from '../../contracts/passportExtras';
import { createYuntaApiClient } from '../../api';
import { fmtDateTime, fmtDay } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { Avatar, Button, Card, Checkbox, Chip, Modal, Notice, PageHeader, SectionTitle, SelectField, Spinner } from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable, toUiError, type UiError } from '../../ui/states';
import { BackingChip, experienceText } from '../shared/passportParts';
import { PassportBack } from './Passport';

const PRIMARY = ['basic_info', 'competencies', 'labor_history', 'trust'];
const MORE = ['experience', 'availability', 'attendance', 'preferences'];
const TTL = [24, 72, 168, 720];
const SHARE_STATUS: Record<string, { label: string; tone: 'ok' | 'neutral' | 'warn' }> = {
  ACTIVE: { label: 'Activo', tone: 'ok' },
  REVOKED: { label: 'Revocado', tone: 'neutral' },
  EXPIRED: { label: 'Vencido', tone: 'neutral' },
};

const shareUrl = (s: PassportShareItem) => (s.share_page_path ? `${window.location.origin}${s.share_page_path}` : null);
const scopeText = (s: PassportShareItem) => (s.scope.sections ?? []).map((k) => SHARE_SECTION_LABEL[k] ?? k).join(', ');

/** W17 · Compartir pasaporte: selección conservadora y duración explícita. */
export function PassportShareNew() {
  useTitle('Compartir pasaporte');
  const [sections, setSections] = useState<string[]>(['basic_info', 'competencies']);
  const [more, setMore] = useState(false);
  const [ttl, setTtl] = useState(72);
  const act = useAction();
  const toggle = (k: string, on: boolean) => setSections((s) => (on ? [...s, k] : s.filter((x) => x !== k)));

  async function create() {
    const r = await act.run((api) => api.createPassportShareFull(sections, ttl));
    if (r) navigate('/pasaporte/enlaces', { replace: true });
  }

  return (
    <>
      <PageHeader back={<PassportBack />} title="Compartir pasaporte" subtitle="Elige qué información podrá ver quien tenga el enlace." />
      <fieldset>
        <legend className="mb-1 font-bold">Secciones</legend>
        {[...PRIMARY, ...(more ? MORE : [])].map((k) => (
          <Checkbox key={k} checked={sections.includes(k)} onChange={(v) => toggle(k, v)}>
            {SHARE_SECTION_LABEL[k]}
          </Checkbox>
        ))}
      </fieldset>
      {!more && (
        <Button variant="link" onClick={() => setMore(true)}>
          Más secciones disponibles
        </Button>
      )}
      <div className="mt-3">
        <SelectField label="Vigencia" value={String(ttl)} onChange={(e) => setTtl(Number(e.target.value))}>
          {TTL.map((h) => (
            <option key={h} value={h}>
              {h < 168 ? `${h} horas` : h === 168 ? '7 días' : '30 días'}
            </option>
          ))}
        </SelectField>
      </div>
      {act.error && <div className="mt-3"><ErrorState compact error={act.error} /></div>}
      <Button block className="mt-5" busy={act.busy} disabled={sections.length === 0} onClick={() => void create()}>
        Crear enlace
      </Button>
      <Button block variant="ghost" className="mt-2" onClick={() => navigate('/pasaporte/enlaces')}>
        Ver mis enlaces
      </Button>
    </>
  );
}

/** W17b · Administrar enlaces: copiar URL navegable o revocar con confirmación. */
export function PassportShares() {
  useTitle('Mis enlaces');
  const list = useRemote((api) => api.listPassportShares(), []);
  const [copied, setCopied] = useState<string | null>(null);
  const [revoke, setRevoke] = useState<PassportShareItem | null>(null);
  const act = useAction();

  async function copy(s: PassportShareItem) {
    const url = shareUrl(s);
    if (!url) return;
    try {
      await navigator.clipboard.writeText(url);
      setCopied(s.id);
    } catch {
      window.prompt('Copia el enlace', url);
    }
  }

  return (
    <>
      <PageHeader back={<PassportBack to="/pasaporte/compartir" />} title="Mis enlaces" />
      <Loadable state={list}>
        {(d) =>
          d.shares.length === 0 ? (
            <EmptyState title="Aún no compartes tu pasaporte" />
          ) : (
            <ul className="space-y-3">
              {d.shares.map((s) => {
                const st = SHARE_STATUS[s.status] ?? { label: s.status, tone: 'neutral' as const };
                const active = s.status === 'ACTIVE';
                const url = shareUrl(s);
                return (
                  <Card as="li" key={s.id} tone={active ? 'white' : 'panel'}>
                    <Chip tone={st.tone}>{st.label}</Chip>
                    <p className="mt-2 font-bold">{scopeText(s)}</p>
                    <p className="text-sm text-suave">
                      {active ? `Vence el ${fmtDateTime(s.expires_at)}` : s.revoked_at ? `Revocado el ${fmtDateTime(s.revoked_at)}` : `Venció el ${fmtDateTime(s.expires_at)}`} · {s.access_count} {s.access_count === 1 ? 'visita' : 'visitas'}
                    </p>
                    {active && url && <p className="mt-1 truncate text-sm text-suave">{url.replace(/^https?:\/\//, '').replace(/s\/.+$/, 's/…')}</p>}
                    {active && (
                      <div className="mt-3 flex flex-wrap gap-2">
                        <Button onClick={() => void copy(s)} disabled={!url}>
                          {copied === s.id ? 'Enlace copiado' : 'Copiar enlace'}
                        </Button>
                        <Button variant="secondary" onClick={() => setRevoke(s)}>
                          Revocar enlace
                        </Button>
                      </div>
                    )}
                  </Card>
                );
              })}
            </ul>
          )
        }
      </Loadable>
      <p className="mt-4 text-sm text-suave">Quien tenga el enlace solo podrá ver las secciones que elegiste.</p>
      <Button block variant="secondary" className="mt-4" onClick={() => navigate('/pasaporte/compartir')}>
        + Crear otro enlace
      </Button>
      <Modal
        open={revoke !== null}
        title="Revocar enlace"
        onClose={() => setRevoke(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setRevoke(null)}>
              Mantener enlace
            </Button>
            <Button
              variant="danger"
              busy={act.busy}
              onClick={async () => {
                if (revoke && (await act.run((api) => api.revokePassportShare(revoke.id)))) {
                  setRevoke(null);
                  list.reload();
                }
              }}
            >
              Revocar enlace
            </Button>
          </>
        }
      >
        <p>Quien tenga este enlace dejará de ver tu pasaporte. Esta acción no se puede deshacer.</p>
        {act.error && <ErrorState compact error={act.error} />}
      </Modal>
    </>
  );
}

const publicApi = createYuntaApiClient();

/** P01 · Pasaporte público compartido · P02 · Enlace revocado o vencido. Sin sesión. */
export function PublicPassport({ token }: { token: string }) {
  useTitle('Pasaporte compartido');
  const [data, setData] = useState<SharedPassport | null>(null);
  const [error, setError] = useState<UiError | null>(null);
  useEffect(() => {
    const meta = document.createElement('meta');
    meta.name = 'robots';
    meta.content = 'noindex, nofollow';
    document.head.appendChild(meta);
    publicApi.getSharedPassport(token).then(setData, (e) => setError(toUiError(e)));
    return () => meta.remove();
  }, [token]);

  if (error) {
    const gone = error.kind === 'notfound' || error.kind === 'forbidden';
    return gone ? (
      <div className="py-10 text-center">
        <h1 className="text-2xl font-black">Enlace no disponible</h1>
        <p className="mt-2 text-suave">Este enlace venció o fue revocado por su titular. Pídele uno nuevo si lo necesitas.</p>
      </div>
    ) : (
      <ErrorState error={error} />
    );
  }
  if (!data) return <Spinner />;
  const b = data.basic_info;
  const ind = data.labor_history?.indicators;
  return (
    <>
      <h1 className="text-2xl font-black">Pasaporte compartido</h1>
      <p className="text-sm text-suave">Información autorizada por su titular · vence el {fmtDateTime(data.expires_at)}</p>
      {b && (
        <Card className="mt-4 flex items-center gap-3">
          <Avatar name={b.alias ?? '—'} size="lg" />
          <div>
            <p className="text-[17px] font-bold">{b.alias}</p>
            {b.zone_label && <p className="text-sm text-suave">{b.zone_label}</p>}
          </div>
        </Card>
      )}
      {data.competencies && (
        <>
          <SectionTitle>Competencias</SectionTitle>
          {data.competencies.length === 0 ? (
            <p className="text-sm text-suave">Sin competencias declaradas.</p>
          ) : (
            <ul className="space-y-2">
              {data.competencies.map((c) => (
                <Card as="li" key={c.id}>
                  <p className="font-bold">{c.label_es.split(' / ')[0]}</p>
                  <p className="text-sm text-suave">{experienceText(c)}</p>
                  <div className="mt-1">
                    <BackingChip status={c.backing_status} />
                  </div>
                </Card>
              ))}
            </ul>
          )}
        </>
      )}
      {data.labor_history && (
        <>
          <SectionTitle>Historial laboral</SectionTitle>
          {ind && typeof ind.faenas_participated === 'number' && (
            <p className="mb-2 text-sm">
              {ind.faenas_participated} faenas · {String(ind.bilaterally_verified_shifts ?? 0)} jornadas verificadas por ambas partes
            </p>
          )}
          <ul className="divide-y divide-linea rounded-xl border border-linea">
            {(data.labor_history.items ?? []).map((h) => (
              <li key={h.assignment_id} className="px-4 py-3">
                <p className="font-bold">{h.faena_title}</p>
                <p className="text-sm text-suave">{fmtDay(h.start_at)}</p>
              </li>
            ))}
          </ul>
        </>
      )}
      {data.shared_scope.filter((k) => !['basic_info', 'competencies', 'labor_history'].includes(k)).length > 0 && (
        <p className="mt-4 text-sm text-suave">
          También compartido: {data.shared_scope.filter((k) => !['basic_info', 'competencies', 'labor_history'].includes(k)).map((k) => SHARE_SECTION_LABEL[k] ?? k).join(', ')}.
        </p>
      )}
      <Notice tone="neutral" title="Registro operacional" className="mt-6">
        {data.disclaimer || 'No es un certificado oficial.'}
      </Notice>
    </>
  );
}
