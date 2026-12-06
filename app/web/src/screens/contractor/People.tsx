import { useState } from 'react';
import { Search, Sparkles } from 'lucide-react';
import type { FilterParseResponse, WorkerDirectoryItem } from '../../contracts/types';
import { fmtMoney, fmtShift, skillLabel } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useAction, useRemote } from '../../app/session';
import { BackButton, Button, Card, Checkbox, Chip, DataTable, Notice, PageHeader, SelectField, TextArea, TextField, type Tone } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';

const AVAIL: Record<string, { label: string; tone: Tone }> = {
  AVAILABLE: { label: 'Disponible', tone: 'ok' },
  PARTIAL: { label: 'Parcial', tone: 'warn' },
  UNAVAILABLE: { label: 'No disponible', tone: 'neutral' },
  UNKNOWN: { label: 'Sin datos', tone: 'neutral' },
};

/** C05 · Directorio de trabajadores: un directorio, un pasaporte por persona. */
export function People() {
  useTitle('Personas');
  const [q, setQ] = useState('');
  const data = useRemote(async (api) => {
    const [dir, catalog] = await Promise.all([api.listWorkers(), api.getSkillsCatalog().catch(() => null)]);
    const passports = await Promise.allSettled(dir.workers.map((w) => api.getContractorWorkerPassport(w.id)));
    const avail: Record<string, string> = {};
    passports.forEach((p, i) => {
      avail[dir.workers[i].id] = p.status === 'fulfilled' ? p.value.basic_info.availability_status : 'UNKNOWN';
    });
    return { workers: dir.workers, catalog: catalog?.catalog ?? [], avail };
  }, []);

  return (
    <>
      <PageHeader
        title="Personas"
        subtitle="Busca y consulta pasaportes laborales autorizados."
        actions={
          <Button onClick={() => navigate('/personas/buscar')}>
            <Sparkles className="h-4 w-4" aria-hidden="true" /> Buscar con IA
          </Button>
        }
      />
      <div className="relative mb-4 max-w-md">
        <TextField label="Buscar" placeholder="Nombre o actividad" value={q} onChange={(e) => setQ(e.target.value)} />
        <Search className="pointer-events-none absolute right-3 top-[38px] h-4 w-4 text-suave" aria-hidden="true" />
      </div>
      <Loadable state={data}>
        {({ workers, catalog, avail }) => {
          const needle = q.trim().toLowerCase();
          const rows = workers.filter(
            (w) => !needle || `${w.alias} ${w.skills_declared.map((s) => skillLabel(s, catalog)).join(' ')}`.toLowerCase().includes(needle),
          );
          return (
            <>
              <DataTable<WorkerDirectoryItem>
                caption="Directorio de trabajadores"
                rows={rows}
                rowKey={(w) => w.id}
                empty="No hay personas con ese criterio."
                columns={[
                  { key: 'p', header: 'Persona', render: (w) => w.alias },
                  { key: 'a', header: 'Actividad', render: (w) => w.skills_declared.map((s) => skillLabel(s, catalog)).join(' · ') || 'Sin declarar' },
                  {
                    key: 'd',
                    header: 'Disponibilidad',
                    render: (w) => {
                      const a = AVAIL[avail[w.id]] ?? AVAIL.UNKNOWN;
                      return <Chip tone={a.tone}>{a.label}</Chip>;
                    },
                  },
                  {
                    key: 'v',
                    header: 'Perfil',
                    render: (w) => (
                      <Button variant="link" onClick={() => navigate(`/personas/${encodeURIComponent(w.id)}`)}>
                        Ver perfil
                      </Button>
                    ),
                  },
                ]}
              />
              <p className="mt-2 text-sm text-suave">La información depende del permiso de consulta. El idioma no afecta el orden.</p>
            </>
          );
        }}
      </Loadable>
    </>
  );
}

function CheckChip({ ok, unknown }: { ok: boolean | null; unknown?: boolean }) {
  if (unknown || ok === null) return <Chip tone="neutral">Sin datos</Chip>;
  return ok ? <Chip tone="ok">Cumple</Chip> : <Chip tone="error">No cumple</Chip>;
}

/** C06 · Búsqueda inteligente y C07 · Resultados del filtro (criterios visibles, sin score opaco). */
export function SmartSearch() {
  useTitle('Buscar una cuadrilla');
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<FilterParseResponse | null>(null);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [faenaId, setFaenaId] = useState('');
  const parse = useAction();
  const faenas = useRemote((api) => api.getFaenas(), []);

  async function analyze() {
    if (!query.trim()) return;
    const res = await parse.run((api) => api.parseFilterQuery(query.trim(), 'es'));
    if (res) {
      setResult(res);
      setSelected(new Set(res.ranked_workers.filter((w) => w.eligible).map((w) => w.worker_id)));
    }
  }

  if (result) {
    const x = result.extracted;
    const unknownSchedule = result.warnings.some((w) => /horario|schedule|disponib/i.test(w));
    return (
      <>
        <PageHeader
          back={<BackButton label="Editar búsqueda" onClick={() => setResult(null)} />}
          title="Personas compatibles"
          subtitle={`Resultado de la búsqueda${x.capacity ? ` · ${x.capacity} cupos solicitados` : ''}`}
        />
        <Card tone="panel" className="mb-4">
          <p className="text-sm font-bold">Criterios identificados</p>
          <p className="text-[15px]">
            {[x.required_skills.map((s) => skillLabel(s)).join(', ') || 'Sin actividad', fmtShift(x.suggested_start_at, x.suggested_end_at), x.transport_provided ? 'con bus' : 'sin transporte', x.wage_clp !== null ? `${fmtMoney(x.wage_clp)}/jornada` : 'pago sin indicar']
              .filter(Boolean)
              .join(' · ')}
          </p>
          <p className="mt-1 text-xs text-suave">Modo de extracción: {result.extraction_mode === 'llm' ? 'IA' : 'reglas locales'}.</p>
        </Card>
        {result.warnings.length > 0 && (
          <Notice className="mb-4" title="Revisa antes de convocar">
            {result.warnings.join(' ')}
          </Notice>
        )}
        <ul className="divide-y divide-linea rounded-xl border border-linea bg-white px-4">
          {result.ranked_workers.map((w) => (
            <li key={w.worker_id} className="flex flex-wrap items-center justify-between gap-3 py-2">
              <Checkbox checked={selected.has(w.worker_id)} disabled={!w.eligible} onChange={(v) => setSelected((s) => { const n = new Set(s); if (v) n.add(w.worker_id); else n.delete(w.worker_id); return n; })}>
                <span className="font-bold">{w.worker_alias}</span>
                {!w.eligible && <span className="block text-sm text-suave">No elegible: {w.missing_skills.length ? `falta ${w.missing_skills.map((s) => skillLabel(s)).join(', ')}` : w.compatibility_status}</span>}
              </Checkbox>
              <span className="flex flex-wrap gap-2 text-sm">
                <span className="flex items-center gap-1">Actividad <CheckChip ok={w.missing_skills.length === 0} /></span>
                <span className="flex items-center gap-1">Horario <CheckChip ok={null} unknown={unknownSchedule || w.compatibility_status === 'UNKNOWN'} /></span>
                <span className="flex items-center gap-1">Transporte <CheckChip ok={x.transport_provided ? w.transport_compatible : null} unknown={!x.transport_provided} /></span>
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-sm text-suave">No tratamos datos desconocidos como disponibles. El orden no reserva cupos.</p>
        <Card className="mt-4">
          <div className="grid items-end gap-3 sm:grid-cols-[1fr_auto]">
            <SelectField label="Faena para la convocatoria" value={faenaId} onChange={(e) => setFaenaId(e.target.value)} error={faenas.error?.message}>
              <option value="">Elegir faena…</option>
              {(faenas.data ?? []).filter((f) => f.status === 'PUBLISHED').map((f) => (
                <option key={f.id} value={f.id}>
                  {f.title} · {fmtShift(f.start_at, f.end_at)}
                </option>
              ))}
            </SelectField>
            <Button disabled={!faenaId || selected.size === 0} onClick={() => navigate(`/faenas/${encodeURIComponent(faenaId)}/convocar?w=${[...selected].join(',')}`)}>
              Revisar convocatoria
            </Button>
          </div>
        </Card>
      </>
    );
  }

  return (
    <>
      <PageHeader back={<BackButton label="Personas" onClick={() => navigate('/personas')} />} title="Buscar una cuadrilla" subtitle="Describe lo que necesitas. La IA identifica los criterios." />
      <Card className="max-w-3xl">
        <TextArea
          label="¿Qué necesitas para tu faena?"
          rows={4}
          placeholder="Necesito 3 personas para poda de cerezos mañana, con bus y pago de $25.000 por jornada."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          maxLength={1000}
        />
        {parse.error && (
          <div className="mt-3">
            <ErrorState compact error={parse.error.kind === 'ai' ? { ...parse.error, message: 'La IA no está disponible. Puedes buscar manualmente en el directorio.' } : parse.error} />
          </div>
        )}
        <div className="mt-4 flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={() => navigate('/personas')}>
            Buscar manualmente
          </Button>
          <Button busy={parse.busy} disabled={!query.trim()} onClick={() => void analyze()}>
            Analizar necesidad
          </Button>
        </div>
      </Card>
      <Notice tone="neutral" className="mt-4 max-w-3xl" title="La IA ayuda a encontrar personas">
        El análisis no reserva cupos ni envía mensajes. Podrás revisar los criterios antes de convocar.
      </Notice>
    </>
  );
}
