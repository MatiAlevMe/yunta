import { Plus } from 'lucide-react';
import type { FaenaDetail } from '../../contracts/types';
import { coverageChip, firstName, fmtLongDay, fmtShift, greeting, todayLocal } from '../../app/format';
import { navigate, useTitle } from '../../app/router';
import { useRemote, useUser } from '../../app/session';
import { Button, Card, Chip, ChevronLink, Metric, Notice, Progress, SectionTitle } from '../../ui/primitives';
import { EmptyState, Loadable } from '../../ui/states';

export function FaenaCoverageRow({ faena, readOnly }: { faena: FaenaDetail; readOnly?: boolean }) {
  const chip = coverageChip(faena.confirmed_count, faena.capacity);
  return (
    <Card as="li" className="flex flex-col gap-3 sm:flex-row sm:items-center">
      <div className="min-w-0 flex-1">
        <h3 className="text-[17px] font-bold">{faena.title}</h3>
        <p className="text-sm text-suave">
          {faena.confirmed_count} de {faena.capacity} confirmados · {fmtShift(faena.start_at, faena.end_at)}
        </p>
      </div>
      <div className="w-full sm:w-52">
        <Progress value={faena.confirmed_count} max={faena.capacity} label={`Cobertura de ${faena.title}`} />
      </div>
      <div className="flex items-center justify-between gap-3 sm:w-36 sm:flex-col sm:items-end">
        <Chip tone={chip.tone}>{chip.label}</Chip>
        {!readOnly && <ChevronLink onClick={() => navigate(`/faenas/${encodeURIComponent(faena.id)}`)}>Ver faena</ChevronLink>}
      </div>
    </Card>
  );
}

/** C01 · Inicio: cobertura y prioridades. R01 reutiliza la vista en modo lectura. */
export function ContractorHome({ readOnly = false }: { readOnly?: boolean }) {
  useTitle('Inicio');
  const user = useUser();
  const dash = useRemote((api) => api.getDashboard(todayLocal()), []);

  return (
    <Loadable state={dash}>
      {(d) => {
        const s = d.summary;
        const pct = s.published_total > 0 ? Math.round((s.confirmed_total / s.published_total) * 100) : null;
        const faenas = [...d.faenas].sort((a, b) => a.start_at.localeCompare(b.start_at));
        const needing = faenas.find((f) => f.status === 'PUBLISHED' && f.available_count > 0);
        return (
          <>
            <header className="mb-5 border-b border-linea pb-4">
              <h1 className="text-2xl font-black sm:text-[28px]">
                {readOnly ? 'Revisión de operación' : `${greeting()}${firstName(user.displayName) ? `, ${firstName(user.displayName)}` : ''}`}
              </h1>
              <p className="mt-1 text-[15px] text-suave">
                {readOnly ? 'Sesión de revisor · lectura operacional' : fmtLongDay(new Date().toISOString())}
              </p>
            </header>

            <div className="grid gap-3 sm:grid-cols-3">
              <Metric label="Cupos confirmados" value={`${s.confirmed_total} / ${s.published_total}`} hint={pct === null ? 'Sin cupos publicados' : `${pct}% de cobertura`} />
              <Metric label={readOnly ? 'Vacantes' : 'Vacantes abiertas'} value={s.available_total} hint="Requieren atención" />
              <Metric label="En espera" value={s.waitlist_total} hint="Sin cupo confirmado" />
            </div>

            <SectionTitle
              actions={
                !readOnly && (
                  <Button onClick={() => navigate('/faenas/nueva')}>
                    <Plus className="h-4 w-4" aria-hidden="true" /> Nueva faena
                  </Button>
                )
              }
            >
              Próximas faenas
            </SectionTitle>
            {faenas.length === 0 ? (
              <EmptyState title="No hay faenas publicadas">Crea una faena para convocar personas.</EmptyState>
            ) : (
              <ul className="space-y-3">
                {faenas.map((f) => (
                  <FaenaCoverageRow key={f.id} faena={f} readOnly={readOnly} />
                ))}
              </ul>
            )}

            {needing && (
              <Notice
                className="mt-4"
                title={`${needing.title} necesita ${needing.available_count} ${needing.available_count === 1 ? 'persona' : 'personas'}`}
                action={
                  !readOnly && (
                    <Button variant="secondary" onClick={() => navigate(`/faenas/${encodeURIComponent(needing.id)}/convocar`)}>
                      Revisar candidatos
                    </Button>
                  )
                }
              >
                Revisa candidatos y vacantes antes de iniciar el turno.
              </Notice>
            )}
            {readOnly && <p className="mt-4 text-sm text-suave">Consulta operacional de solo lectura. La revisión de evidencia tiene permisos propios.</p>}
          </>
        );
      }}
    </Loadable>
  );
}
