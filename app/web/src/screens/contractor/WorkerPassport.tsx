import { navigate, useQuery, useTitle } from '../../app/router';
import { useRemote } from '../../app/session';
import { Avatar, BackButton, Card, Chip, ChevronLink, Metric, Notice, PageHeader, SectionTitle, Tabs } from '../../ui/primitives';
import { Loadable } from '../../ui/states';
import { AVAILABILITY, CommitmentList, CompetencyList, HistoryTable } from '../shared/passportParts';

type Tab = 'perfil' | 'historial';

/** C13 · Pasaporte del trabajador y C14 · Historial y respaldo autorizado (consulta autorizada). */
export function WorkerPassport({ id }: { id: string }) {
  const tab: Tab = useQuery().get('tab') === 'historial' ? 'historial' : 'perfil';
  const pass = useRemote((api) => api.getContractorWorkerPassport(id), [id]);
  useTitle(pass.data?.basic_info.alias ?? 'Pasaporte');

  return (
    <Loadable state={pass}>
      {(p) => {
        const b = p.basic_info;
        const av = AVAILABILITY[b.availability_status] ?? AVAILABILITY.UNKNOWN;
        const ind = p.labor_history.indicators;
        return (
          <>
            <PageHeader
              back={<BackButton label="Personas" onClick={() => navigate('/personas')} />}
              title={b.alias}
              subtitle="Pasaporte laboral · consulta autorizada"
            />
            <Tabs
              label="Secciones del pasaporte"
              tabs={[
                { id: 'perfil', label: 'Perfil' },
                { id: 'historial', label: 'Historial y respaldo' },
              ]}
              value={tab}
              onChange={(t) => navigate(`/personas/${encodeURIComponent(id)}?tab=${t}`, { replace: true })}
            />
            {tab === 'perfil' ? (
              <div className="grid gap-4 lg:grid-cols-[1fr_1fr]">
                <Card>
                  <div className="flex items-center gap-3">
                    <Avatar name={b.alias} size="lg" />
                    <div>
                      <p className="text-lg font-bold">{b.alias}</p>
                      <p className="text-sm text-suave">{b.zone_label}</p>
                    </div>
                    <Chip tone={av.tone} className="ml-auto">
                      {av.label}
                    </Chip>
                  </div>
                  <SectionTitle>Lo que sabe hacer</SectionTitle>
                  <CompetencyList items={p.competencies} />
                </Card>
                <Card>
                  <h2 className="text-lg font-bold">Disponibilidad y traslado</h2>
                  <p className="mt-1 text-sm text-suave">
                    Transporte preferido: {p.preferences.transport_preferences.join(', ') || 'sin preferencia declarada'}
                  </p>
                  <SectionTitle>Compromisos</SectionTitle>
                  <CommitmentList items={p.availability.commitments} />
                  <div className="mt-3">
                    <ChevronLink onClick={() => navigate(`/personas/${encodeURIComponent(id)}?tab=historial`, { replace: true })}>Ver historial y respaldo</ChevronLink>
                  </div>
                </Card>
              </div>
            ) : (
              <>
                <div className="grid gap-3 sm:grid-cols-3">
                  <Metric label="Jornadas verificadas" value={ind.bilaterally_verified_shifts} hint="Confirmadas por ambas partes" />
                  <Metric label="Faenas" value={ind.faenas_participated} hint="Con participación registrada" />
                  <Metric label="Reconvocaciones" value={ind.positive_reinvite_count} hint="Antecedente positivo" />
                </div>
                <SectionTitle>Historial de jornadas</SectionTitle>
                <HistoryTable items={p.labor_history.items} />
                <Notice tone="neutral" className="mt-4">
                  Registro operacional; no certificación oficial. No se exponen datos privados ni evaluaciones individuales.
                </Notice>
              </>
            )}
            <p className="mt-4 text-xs text-suave">{p.disclaimer}</p>
          </>
        );
      }}
    </Loadable>
  );
}
