import { useMemo, useState } from 'react';
import { Plus, Search } from 'lucide-react';
import type { FaenaDetail } from '../../contracts/types';
import { FAENA_STATUS, coverageChip, fmtDay, fmtRange } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useRemote } from '../../app/session';
import { Button, Chip, DataTable, PageHeader, SelectField, TextField } from '../../ui/primitives';
import { Loadable } from '../../ui/states';

function dayKey(iso: string) {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Santiago' }).format(new Date(iso));
}

/** C02 · Listado de faenas: buscar por nombre, fecha o estado sin recordar identificadores. */
export function FaenasList() {
  useTitle('Faenas');
  const faenas = useRemote((api) => api.getFaenas(), []);
  const [q, setQ] = useState('');
  const [date, setDate] = useState('');
  const [status, setStatus] = useState('');

  const statuses = useMemo(() => Array.from(new Set((faenas.data ?? []).map((f) => f.status))), [faenas.data]);

  return (
    <>
      <PageHeader
        title="Faenas"
        subtitle="Gestiona los turnos de tu operación."
        actions={
          <Button onClick={() => navigate('/faenas/nueva')}>
            <Plus className="h-4 w-4" aria-hidden="true" /> Nueva faena
          </Button>
        }
      />
      <div className="mb-4 grid gap-3 sm:grid-cols-[2fr_1fr_1fr]">
        <div className="relative">
          <TextField label="Buscar faena" placeholder="Buscar por nombre o sector" value={q} onChange={(e) => setQ(e.target.value)} />
          <Search className="pointer-events-none absolute right-3 top-[38px] h-4 w-4 text-suave" aria-hidden="true" />
        </div>
        <TextField label="Fecha" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        <SelectField label="Estado" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Todas</option>
          {statuses.map((s) => (
            <option key={s} value={s}>
              {FAENA_STATUS[s]?.label ?? s}
            </option>
          ))}
        </SelectField>
      </div>
      <Loadable state={faenas}>
        {(list) => {
          const needle = q.trim().toLowerCase();
          const rows = list
            .filter((f) => !needle || `${f.title} ${f.location_label} ${f.task_label}`.toLowerCase().includes(needle))
            .filter((f) => !date || dayKey(f.start_at) === date)
            .filter((f) => !status || f.status === status)
            .sort((a, b) => a.start_at.localeCompare(b.start_at));
          return (
            <>
              <DataTable<FaenaDetail>
                caption="Faenas"
                rows={rows}
                rowKey={(f) => f.id}
                empty="No hay faenas con esos filtros."
                columns={[
                  {
                    key: 'faena',
                    header: 'Faena',
                    render: (f) => (
                      <button type="button" className="min-h-11 text-left font-bold text-accion hover:underline" onClick={() => navigate(`/faenas/${encodeURIComponent(f.id)}`)}>
                        {f.title}
                        <span className="block text-sm font-normal text-suave">{f.location_label}</span>
                      </button>
                    ),
                  },
                  { key: 'horario', header: 'Horario', render: (f) => `${fmtDay(f.start_at)} · ${fmtRange(f.start_at, f.end_at)}` },
                  { key: 'cob', header: 'Cobertura', render: (f) => `${f.confirmed_count} / ${f.capacity}` },
                  {
                    key: 'estado',
                    header: 'Estado',
                    render: (f) => {
                      const c = f.status === 'PUBLISHED' ? coverageChip(f.confirmed_count, f.capacity) : FAENA_STATUS[f.status] ?? { label: f.status, tone: 'neutral' as const };
                      return <Chip tone={c.tone}>{c.label}</Chip>;
                    },
                  },
                ]}
              />
              <p className="mt-2 text-sm text-suave">
                {rows.length} {rows.length === 1 ? 'faena' : 'faenas'}
              </p>
            </>
          );
        }}
      </Loadable>
    </>
  );
}
