import { useState } from 'react';
import { RefreshCw, Users } from 'lucide-react';
import type { AssignmentRecord, FaenaDetail as Faena } from '../../contracts/types';
import { DELIVERY_LABEL, assignmentLabel, coverageChip, fmtPay, fmtRange, fmtShift, fmtTime, isoToLocalInput, localInputToIso, newKey } from '../../app/format';
import { navigate, useQuery, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import {
  BackButton,
  Button,
  Card,
  Chip,
  ChevronLink,
  DataTable,
  KeyValues,
  Modal,
  Notice,
  PageHeader,
  Progress,
  SectionTitle,
  Tabs,
  TextField,
} from '../../ui/primitives';
import { EmptyState, ErrorState, Loadable } from '../../ui/states';

type Tab = 'resumen' | 'convocatorias' | 'nomina' | 'condiciones';
const TABS: Array<{ id: Tab; label: string }> = [
  { id: 'resumen', label: 'Resumen' },
  { id: 'convocatorias', label: 'Convocatorias' },
  { id: 'nomina', label: 'Nómina' },
  { id: 'condiciones', label: 'Condiciones' },
];

/** C04 · Detalle de faena: centro de las acciones operacionales (C09–C12, C15 en pestañas). */
export function FaenaDetail({ id }: { id: string }) {
  const query = useQuery();
  const tab = (TABS.find((t) => t.id === query.get('tab'))?.id ?? 'resumen') as Tab;
  const faena = useRemote((api) => api.getFaena(id), [id]);
  const [updatedAt, setUpdatedAt] = useState(() => new Date().toISOString());
  useTitle(faena.data?.title ?? 'Faena');

  const reload = () => {
    faena.reload();
    setUpdatedAt(new Date().toISOString());
  };

  return (
    <Loadable state={faena}>
      {(f) => {
        const chip = coverageChip(f.confirmed_count, f.capacity);
        return (
          <>
            <PageHeader
              back={<BackButton label="Faenas" onClick={() => navigate('/faenas')} />}
              title={
                <span className="flex flex-wrap items-center gap-3">
                  {f.title} <Chip tone={chip.tone}>{chip.label}</Chip>
                </span>
              }
              subtitle={`${fmtShift(f.start_at, f.end_at)} · ${f.location_label}`}
              actions={
                f.status === 'PUBLISHED' && (
                  <Button onClick={() => navigate(`/faenas/${encodeURIComponent(f.id)}/convocar`)}>
                    <Users className="h-4 w-4" aria-hidden="true" /> Convocar personas
                  </Button>
                )
              }
            />
            <Tabs label="Secciones de la faena" tabs={TABS} value={tab} onChange={(t) => navigate(`/faenas/${encodeURIComponent(id)}?tab=${t}`, { replace: true })} />
            {tab === 'resumen' && <Summary f={f} />}
            {tab === 'convocatorias' && <Convocations f={f} onChanged={reload} updatedAt={updatedAt} />}
            {tab === 'nomina' && <Roster f={f} />}
            {tab === 'condiciones' && <Conditions f={f} onChanged={reload} />}
          </>
        );
      }}
    </Loadable>
  );
}

function confirmedOf(f: Faena): AssignmentRecord[] {
  return f.assignments.filter((a) => a.state === 'CONFIRMADA' || a.state === 'ASISTIO');
}

function Summary({ f }: { f: Faena }) {
  const confirmed = confirmedOf(f);
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_2fr]">
      <Card>
        <p className="text-sm font-bold">Cobertura de cupos</p>
        <p className="mt-1 text-3xl font-black tabular-nums">
          {f.confirmed_count} de {f.capacity}
        </p>
        <div className="mt-3">
          <Progress value={f.confirmed_count} max={f.capacity} label="Cobertura de cupos" />
        </div>
        <ul className="mt-4 space-y-1 text-sm text-suave">
          <li>{f.active_offers_count} ofertas activas</li>
          <li>{f.waitlist_count} en espera</li>
          <li>{f.cancellations_count} cancelaciones</li>
        </ul>
      </Card>
      <div>
        <h2 className="mb-3 text-lg font-bold">Personas confirmadas</h2>
        <DataTable<AssignmentRecord>
          caption="Personas confirmadas"
          rows={confirmed}
          rowKey={(a) => a.id}
          empty="Aún no hay cupos confirmados."
          columns={[
            { key: 'p', header: 'Trabajador', render: (a) => a.worker_alias },
            { key: 't', header: 'Transporte', render: (a) => a.transport_label },
            { key: 's', header: 'Estado', render: (a) => <Chip tone={assignmentLabel(a.state).tone}>{assignmentLabel(a.state).label}</Chip> },
          ]}
        />
        <div className="mt-2">
          <ChevronLink onClick={() => navigate(`/faenas/${encodeURIComponent(f.id)}?tab=convocatorias`, { replace: true })}>
            Ver lista de espera y convocatorias
          </ChevronLink>
        </div>
      </div>
    </div>
  );
}

const RECOVERY_REASON: Record<string, string> = {
  FIFO_COMPATIBLE: 'Primera persona compatible en orden de llegada',
  FIFO_COMPATIBLE_FALLBACK: 'Orden de llegada (respaldo)',
  STALE_SNAPSHOT: 'Datos desactualizados; actualiza estados',
  CUTOFF_PASSED: 'Pasó la hora límite para viajar',
  SHIFT_CLOSED: 'Turno cerrado',
  NO_RESIDUAL_CAPACITY: 'Sin cupo disponible',
  ACTIVE_OFFER: 'Ya hay una oferta activa',
  ATTEMPT_LIMIT: 'Se alcanzó el máximo de intentos',
  NO_ELIGIBLE_CANDIDATE: 'Sin persona elegible',
  NOT_FOUND: 'Vacante no encontrada',
};

/** C09 Seguimiento · C10 Cancelar · C11 Recuperación. */
function Convocations({ f, onChanged, updatedAt }: { f: Faena; onChanged: () => void; updatedAt: string }) {
  const [cancelling, setCancelling] = useState<AssignmentRecord | null>(null);
  const [reason, setReason] = useState('');
  const cancel = useAction();
  const rows = [...f.assignments].sort((a, b) => a.worker_alias.localeCompare(b.worker_alias));

  async function confirmCancel() {
    if (!cancelling || reason.trim().length < 3) return;
    const res = await cancel.run((api) =>
      api.cancelAssignment(cancelling.id, {
        expected_version: cancelling.version,
        actor_role: 'CONTRACTOR',
        reason: reason.trim(),
        idempotency_key: newKey(),
      }),
    );
    if (res) {
      setCancelling(null);
      setReason('');
      onChanged();
    }
  }

  return (
    <>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-suave">
          Entrega del mensaje y estado del cupo son dos cosas distintas. Última actualización {fmtTime(updatedAt)}.
        </p>
        <Button variant="secondary" onClick={onChanged}>
          <RefreshCw className="h-4 w-4" aria-hidden="true" /> Actualizar estados
        </Button>
      </div>
      <DataTable<AssignmentRecord>
        caption="Convocatorias"
        rows={rows}
        rowKey={(a) => a.id}
        empty="Todavía no se han enviado ofertas para esta faena."
        columns={[
          { key: 'p', header: 'Persona', render: (a) => a.worker_alias },
          { key: 'e', header: 'Envío', render: (a) => (a.offer ? DELIVERY_LABEL[a.offer.delivery_state] ?? a.offer.delivery_state : 'Sin oferta') },
          { key: 'c', header: 'Cupo', render: (a) => <Chip tone={assignmentLabel(a.state).tone}>{assignmentLabel(a.state).label}</Chip> },
          {
            key: 'a',
            header: 'Acción',
            render: (a) =>
              a.state === 'CONFIRMADA' || a.state === 'OFERTA_ENVIADA' || a.state === 'EN_ESPERA' ? (
                <span className="flex flex-wrap justify-end gap-2 md:justify-start">
                  <Button variant="secondary" onClick={() => setCancelling(a)}>
                    Cancelar
                  </Button>
                  <ChevronLink onClick={() => navigate(`/mensajes?w=${encodeURIComponent(a.worker_id)}`)}>Ver chat</ChevronLink>
                </span>
              ) : (
                <span className="text-sm text-suave">{a.reason_label ?? '—'}</span>
              ),
          },
        ]}
      />

      {f.waitlist.length > 0 && (
        <>
          <SectionTitle>Lista de espera</SectionTitle>
          <ol className="divide-y divide-linea rounded-xl border border-linea bg-white">
            {f.waitlist.map((w, i) => (
              <li key={w.id} className="flex items-center justify-between gap-3 px-4 py-3">
                <span>
                  <span className="mr-2 font-bold tabular-nums">{i + 1}</span>
                  {w.worker_alias}
                </span>
                <Chip tone="warn">{w.state === 'WAITING' ? 'En espera' : w.state}</Chip>
              </li>
            ))}
          </ol>
        </>
      )}

      <Recovery f={f} onChanged={onChanged} />

      <Modal
        open={!!cancelling}
        title={`Cancelar el cupo de ${cancelling?.worker_alias ?? ''}`}
        onClose={() => {
          setCancelling(null);
          cancel.clear();
        }}
        footer={
          <>
            <Button variant="secondary" onClick={() => setCancelling(null)}>
              Volver
            </Button>
            <Button variant="danger" busy={cancel.busy} disabled={reason.trim().length < 3} onClick={() => void confirmCancel()}>
              Confirmar cancelación
            </Button>
          </>
        }
      >
        <p>Se liberará 1 cupo de {f.title} y podrás buscar un reemplazo.</p>
        <TextField label="Motivo obligatorio" placeholder="Cambio de planificación" value={reason} onChange={(e) => setReason(e.target.value)} />
        {cancel.error && <ErrorState compact error={cancel.error} onRetry={cancel.error.kind === 'conflict' ? onChanged : undefined} />}
      </Modal>
    </>
  );
}

function Recovery({ f, onChanged }: { f: Faena; onChanged: () => void }) {
  const open = f.vacancies.filter((v) => v.state === 'OPEN' || v.state === 'OFFERED');
  const needs = open.length > 0 || (f.available_count > 0 && f.waitlist.length > 0);
  const plan = useRemote((api) => (needs ? api.getRecoveryPlan(f.id) : Promise.resolve(null)), [f.id, f.version, needs]);
  const recover = useAction();
  const [done, setDone] = useState(false);
  const aliasOf = (id: string) => f.assignments.find((a) => a.worker_id === id)?.worker_alias ?? f.waitlist.find((w) => w.worker_id === id)?.worker_alias ?? id;
  if (!needs) return null;

  async function run() {
    const res = await recover.run((api) => api.recoverFaena(f.id, { expected_faena_version: f.version, idempotency_key: newKey() }));
    if (res) {
      setDone(true);
      onChanged();
    }
  }

  return (
    <>
      <SectionTitle>Recuperar vacante</SectionTitle>
      <Card>
        <p className="font-bold">
          {f.title} · {f.available_count} {f.available_count === 1 ? 'vacante' : 'vacantes'}
        </p>
        <p className="text-sm text-suave">Se conserva el orden de llegada cuando corresponde.</p>
        {plan.error && <ErrorState compact error={plan.error} onRetry={plan.reload} />}
        {plan.data && (
          <ol className="mt-3 divide-y divide-linea">
            {plan.data.vacancies.map((v, i) => (
              <li key={v.vacancy_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-[15px]">
                <span>
                  <span className="mr-2 font-bold tabular-nums">{i + 1}</span>
                  {v.recommended_worker_id ? `Recomendado: ${aliasOf(v.recommended_worker_id)}` : 'Sin persona elegible'}
                </span>
                <span className="flex items-center gap-2">
                  <Chip tone={v.recommended_worker_id ? 'ok' : 'neutral'}>{v.recommended_worker_id ? 'Elegible' : 'No elegible'}</Chip>
                  <span className="text-sm text-suave">{RECOVERY_REASON[v.reason] ?? v.reason}</span>
                </span>
              </li>
            ))}
            {plan.data.vacancies.length === 0 && plan.data.ranked_candidates.length > 0 && (
              <li className="py-2.5 text-sm text-suave">
                Candidatos en orden: {plan.data.ranked_candidates.map((c) => aliasOf(c.worker_id)).join(', ')}
              </li>
            )}
          </ol>
        )}
        <Notice tone="neutral" className="mt-3">
          La recuperación envía una nueva propuesta. El cupo se confirma solo si la persona acepta.
        </Notice>
        {recover.error && <ErrorState compact error={recover.error} onRetry={onChanged} />}
        {done && !recover.error && <Notice tone="ok" className="mt-3">Propuesta de recuperación enviada. Revisa el estado en la tabla.</Notice>}
        <div className="mt-3 flex justify-end">
          <Button busy={recover.busy} onClick={() => void run()}>
            Recuperar vacantes
          </Button>
        </div>
      </Card>
    </>
  );
}

/** C12 · Exportar nómina. */
function Roster({ f }: { f: Faena }) {
  const confirmed = confirmedOf(f);
  const dl = useAction();
  return (
    <>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-suave">
          {confirmed.length} {confirmed.length === 1 ? 'persona confirmada' : 'personas confirmadas'}
        </p>
        <Button busy={dl.busy} disabled={confirmed.length === 0} onClick={() => void dl.run((api) => api.downloadRosterCsv(f.id))}>
          Descargar CSV
        </Button>
      </div>
      {dl.error && <ErrorState compact error={dl.error} />}
      <DataTable<AssignmentRecord>
        caption="Nómina"
        rows={confirmed}
        rowKey={(a) => a.id}
        empty="La nómina se prepara con los cupos confirmados."
        columns={[
          { key: 'p', header: 'Persona', render: (a) => a.worker_alias },
          { key: 'j', header: 'Jornada', render: () => fmtShift(f.start_at, f.end_at) },
          { key: 'm', header: 'Pago acordado', render: () => fmtPay(f.declared_pay_minor, f.currency, f.pay_unit) },
          { key: 's', header: 'Estado', render: (a) => <Chip tone={assignmentLabel(a.state).tone}>{assignmentLabel(a.state).label}</Chip> },
        ]}
      />
      <Notice tone="neutral" className="mt-3" title="Nómina preparada para revisión">
        No es un contrato firmado ni un comprobante de pago.
      </Notice>
    </>
  );
}

/** C15 · Editar o cerrar faena. */
function Conditions({ f, onChanged }: { f: Faena; onChanged: () => void }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({
    title: f.title,
    location: f.location_label,
    start: isoToLocalInput(f.start_at),
    end: isoToLocalInput(f.end_at),
    capacity: String(f.capacity),
    pay: String(f.declared_pay_minor),
  });
  const save = useAction();

  async function submit() {
    const res = await save.run((api) =>
      api.updateFaena(f.id, {
        expected_version: f.version,
        title: form.title.trim(),
        location_label: form.location.trim(),
        start_at: localInputToIso(form.start),
        end_at: localInputToIso(form.end),
        capacity: Number(form.capacity),
        declared_pay_minor: Number(form.pay),
      }),
    );
    if (res !== undefined) {
      setEditing(false);
      onChanged();
    }
  }

  if (editing) {
    const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm((s) => ({ ...s, [k]: e.target.value }));
    return (
      <Card className="max-w-3xl">
        <h2 className="mb-3 text-lg font-bold">Editar condiciones</h2>
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="Nombre de la faena" value={form.title} onChange={set('title')} />
          <TextField label="Sector" value={form.location} onChange={set('location')} />
          <TextField label="Inicio" type="datetime-local" value={form.start} onChange={set('start')} />
          <TextField label="Término" type="datetime-local" value={form.end} onChange={set('end')} />
          <TextField label="Cupos" inputMode="numeric" value={form.capacity} onChange={set('capacity')} />
          <TextField label={`Pago (${f.currency})`} inputMode="numeric" value={form.pay} onChange={set('pay')} />
        </div>
        {save.error && <div className="mt-3"><ErrorState compact error={save.error} onRetry={save.error.kind === 'conflict' ? onChanged : undefined} /></div>}
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setEditing(false)}>
            Cancelar
          </Button>
          <Button busy={save.busy} onClick={() => void submit()}>
            Guardar condiciones
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <div className="max-w-3xl space-y-4">
      <Card>
        <div className="mb-1 flex items-center justify-between">
          <h2 className="text-lg font-bold">Condiciones publicadas</h2>
          <Button variant="secondary" onClick={() => setEditing(true)} disabled={f.status !== 'PUBLISHED' && f.status !== 'DRAFT'}>
            Editar
          </Button>
        </div>
        <KeyValues
          items={[
            ['Horario', fmtRange(f.start_at, f.end_at)],
            ['Pago', fmtPay(f.declared_pay_minor, f.currency, f.pay_unit)],
            ['Cupos', String(f.capacity)],
            ['Actividad', f.task_label],
            ['Punto de encuentro', f.meeting_point_label],
            ['Versión de términos', String(f.terms_version)],
          ]}
        />
      </Card>
      <Card tone="panel">
        <h2 className="text-lg font-bold">Gestionar faena</h2>
        <p className="mt-1 text-sm text-suave">Cerrar o cancelar requiere revisar las consecuencias y confirmar.</p>
        <EmptyState title="Cerrar o cancelar aún no está disponible">
          El backend actual no expone una operación de cierre o cancelación de faena. Para liberar cupos, cancela cada cupo desde Convocatorias.
        </EmptyState>
      </Card>
    </div>
  );
}
