import { useState } from 'react';
import type { EconomicsResult, FaenaDetail, ScenarioResultItem } from '../../contracts/types';
import { fmtMoney, newKey } from '../../app/format';
import { useAction, useRemote } from '../../app/session';
import { BackButton, Button, Card, Checkbox, KeyValues, Notice, SelectField, TextField } from '../../ui/primitives';
import { ErrorState, Loadable } from '../../ui/states';

export const DIAGNOSTIC_LABEL: Record<string, string> = {
  ELIGIBLE_NOT_SELECTED: 'Elegibles no seleccionados',
  KNOWN_INCOMPATIBLE: 'Incompatibilidad conocida',
  MISSING_DATA: 'Datos faltantes',
  NO_ELIGIBLE_CANDIDATE: 'Sin candidato elegible',
  NO_RESIDUAL_CAPACITY: 'Sin cupo residual',
  SKILL_REQUIREMENT: 'Competencia requerida',
  TRANSPORT_CAPACITY: 'Transporte sin asientos',
  TRANSPORT_UNAVAILABLE: 'Transporte no disponible',
  UNKNOWN_AVAILABILITY: 'Horario sin confirmar',
  UNKNOWN_TRANSPORT: 'Transporte sin confirmar',
  TIMEOUT: 'Tiempo de cálculo agotado',
};

type Step = 'diagnose' | 'config' | 'compare' | 'apply';
interface Alt {
  seats: number;
  cost: number;
  scenario: ScenarioResultItem;
  economics: EconomicsResult | null;
  econError?: string;
}

/** I03 Diagnóstico · I04 Configurar · I05 Comparar · I06 Aplicar (autorización humana separada). */
const jornadas = (n: number) => `${n} ${Math.abs(n) === 1 ? 'jornada' : 'jornadas'}`;

export function WhatIfPanel({ faenas, snapshotVersion }: { faenas: FaenaDetail[]; snapshotVersion: number }) {
  const [step, setStep] = useState<Step>('diagnose');
  const withTransport = faenas.filter((f) => f.transport_options.some((t) => t.resource_id));
  const [form, setForm] = useState({
    faena: withTransport[0]?.id ?? '',
    seatsA: '2',
    costA: '15000',
    seatsB: '4',
    costB: '28000',
    contribution: '24000',
    rate: '80',
  });
  const [alts, setAlts] = useState<Alt[]>([]);
  const [picked, setPicked] = useState<Alt | null>(null);
  const sim = useAction();
  const diag = useRemote((api) => api.diagnoseWhatIf(), []);

  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm((s) => ({ ...s, [k]: e.target.value }));

  async function simulate() {
    const faena = faenas.find((f) => f.id === form.faena);
    const resource = faena?.transport_options.find((t) => t.resource_id)?.resource_id;
    if (!resource) return;
    const variants = [
      { seats: Number(form.seatsA), cost: Number(form.costA) },
      { seats: Number(form.seatsB), cost: Number(form.costB) },
    ].filter((v) => v.seats > 0);
    const out = await sim.run(async (api) => {
      const res: Alt[] = [];
      for (const v of variants) {
        const scenario = await api.simulateScenario({
          interventions: [{ kind: 'ADD_PICKUP', extra_capacity: [[resource, v.seats]], cost_minor: v.cost, assumptions: [`+${v.seats} asientos en ${faena?.title}`] }],
        });
        let economics: EconomicsResult | null = null;
        let econError: string | undefined;
        try {
          economics = await api.evaluateEconomics(scenario.scenario_id, {
            currency: 'CLP',
            contribution_per_journey_minor: Number(form.contribution),
            incremental_action_cost_minor: v.cost,
            realization_rate_bps: Math.round(Number(form.rate) * 100),
            assumptions_source: 'DECLARED',
            note: 'Supuestos ingresados por el contratista en la UI What-if',
          });
        } catch (e) {
          econError = e instanceof Error ? e.message : 'No se pudo estimar';
        }
        res.push({ ...v, scenario, economics, econError });
      }
      return res;
    });
    if (out) {
      setAlts(out);
      setStep('compare');
    }
  }

  if (step === 'diagnose') {
    return (
      <Loadable state={diag} loadingLabel="Diagnosticando barreras…">
        {(d) => {
          const items = [...d.diagnostics].sort((a, b) => b.count - a.count);
          const max = Math.max(1, ...items.map((i) => i.count));
          return (
            <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
              <Card>
                <h2 className="text-lg font-bold">¿Qué limita la cobertura?</h2>
                <p className="mb-3 text-sm text-suave">Barreras detectadas en la planificación actual.</p>
                <ul className="space-y-3">
                  {items.map((i) => (
                    <li key={i.code}>
                      <div className="flex justify-between text-[15px]">
                        <span>{DIAGNOSTIC_LABEL[i.code] ?? i.code}</span>
                        <span className="font-bold tabular-nums">{i.count}</span>
                      </div>
                      <div className="mt-1 h-2.5 rounded-full bg-linea" aria-hidden="true">
                        <div className="h-full rounded-full bg-accion" style={{ width: `${(i.count / max) * 100}%` }} />
                      </div>
                    </li>
                  ))}
                  {items.length === 0 && <li className="text-sm text-suave">El motor no reportó barreras.</li>}
                </ul>
                <p className="mt-3 text-sm text-suave">Los conteos no son aditivos: una persona puede tener más de una barrera.</p>
              </Card>
              <Card tone="ambar">
                <h2 className="font-bold">Probar un cambio de transporte</h2>
                <p className="mt-1 text-sm">Simula agregar asientos antes de decidir.</p>
                <Button className="mt-3" onClick={() => setStep('config')} disabled={withTransport.length === 0}>
                  Configurar What-if
                </Button>
                {withTransport.length === 0 && <p className="mt-2 text-sm">Ninguna faena tiene transporte con recurso asignado.</p>}
              </Card>
            </div>
          );
        }}
      </Loadable>
    );
  }

  if (step === 'config') {
    return (
      <div className="max-w-3xl">
        <BackButton label="Volver al diagnóstico" onClick={() => setStep('diagnose')} />
        <h2 className="mt-2 text-lg font-bold">Simular alternativa</h2>
        <p className="mb-4 text-sm text-suave">What-if · sin cambios en las faenas. Intervención: aumentar transporte.</p>
        <Card>
          <div className="grid gap-4 sm:grid-cols-3">
            <SelectField label="Faena" value={form.faena} onChange={set('faena')}>
              {withTransport.map((f) => (
                <option key={f.id} value={f.id}>
                  {f.title}
                </option>
              ))}
            </SelectField>
            <TextField label="Asientos adicionales" inputMode="numeric" value={form.seatsA} onChange={set('seatsA')} />
            <TextField label="Costo adicional (CLP)" inputMode="numeric" value={form.costA} onChange={set('costA')} />
            <div className="hidden sm:block" />
            <TextField label="Alternativa: asientos" inputMode="numeric" value={form.seatsB} onChange={set('seatsB')} hint="Deja 0 para no comparar" />
            <TextField label="Alternativa: costo (CLP)" inputMode="numeric" value={form.costB} onChange={set('costB')} />
          </div>
          <h3 className="mb-3 mt-5 font-bold">Supuestos económicos</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField label="Contribución por jornada (CLP)" inputMode="numeric" value={form.contribution} onChange={set('contribution')} />
            <TextField label="Tasa de concreción (%)" inputMode="numeric" value={form.rate} onChange={set('rate')} />
          </div>
          <p className="mt-3 text-sm text-suave">Supuestos ilustrativos. Edita según tu operación.</p>
        </Card>
        {sim.error && <div className="mt-3"><ErrorState compact error={sim.error} /></div>}
        <div className="mt-4 flex justify-end">
          <Button busy={sim.busy} onClick={() => void simulate()}>
            Simular escenario
          </Button>
        </div>
      </div>
    );
  }

  if (step === 'compare') {
    return (
      <div>
        <BackButton label="Editar supuestos" onClick={() => setStep('config')} />
        <h2 className="mt-2 text-lg font-bold">Comparar alternativas</h2>
        <p className="mb-4 text-sm text-suave">What-if · estimaciones bajo los supuestos ingresados.</p>
        <div className="grid gap-4 md:grid-cols-2">
          {alts.map((a) => (
            <Card key={a.scenario.scenario_id}>
              <div className="flex items-baseline justify-between">
                <h3 className="text-lg font-bold">+{a.seats} asientos</h3>
                <span className="font-bold">{fmtMoney(a.cost)}</span>
              </div>
              <KeyValues
                items={[
                  ['Cobertura potencial', a.scenario.coverage_delta === null ? 'N/D' : `${a.scenario.coverage_delta >= 0 ? '+' : ''}${jornadas(a.scenario.coverage_delta)}`],
                  ['Costo adicional', fmtMoney(a.economics?.total_cost_minor ?? a.cost)],
                  ['Beneficio neto esperado', fmtMoney(a.economics?.net_benefit_minor ?? null)],
                  ['Punto de equilibrio', a.economics?.break_even_completed_journeys === null || !a.economics ? 'N/D' : jornadas(a.economics.break_even_completed_journeys)],
                ]}
              />
              {a.econError && <p className="mt-2 text-sm text-rojo-texto">{a.econError}</p>}
              <Button variant="secondary" className="mt-3" block onClick={() => { setPicked(a); setStep('apply'); }}>
                Revisar opción +{a.seats}
              </Button>
            </Card>
          ))}
        </div>
        <Notice tone="warn" className="mt-4" title="La cobertura potencial no es asistencia real">
          Tasa supuesta {form.rate}% · contribución {fmtMoney(Number(form.contribution))} por jornada.
        </Notice>
      </div>
    );
  }

  return picked ? <ApplyScenario alt={picked} snapshotVersion={snapshotVersion} onBack={() => setStep('compare')} /> : null;
}

function ApplyScenario({ alt, snapshotVersion, onBack }: { alt: Alt; snapshotVersion: number; onBack: () => void }) {
  const [authorized, setAuthorized] = useState(false);
  const [dispatch, setDispatch] = useState(false);
  const [key] = useState(newKey);
  const apply = useAction();
  const [done, setDone] = useState<string | null>(null);

  async function run() {
    const res = await apply.run((api) =>
      api.applyScenario(alt.scenario.scenario_id, {
        approve: true,
        expected_version: snapshotVersion,
        expected_snapshot_hash: alt.scenario.base_snapshot_hash,
        idempotency_key: key,
        dispatch_offers: dispatch,
      }),
    );
    if (res) setDone(`Escenario aplicado. ${res.dispatched_offer_ids.length} ofertas enviadas tras reoptimizar.`);
  }

  return (
    <div className="max-w-2xl">
      <BackButton label="Volver a comparación" onClick={onBack} />
      <h2 className="mt-2 text-lg font-bold">Aplicar alternativa</h2>
      <p className="mb-4 text-sm text-suave">Revisión final · la autorización humana se separa de la simulación.</p>
      <Card>
        <p className="font-bold">Agregar {alt.seats} asientos al transporte</p>
        <KeyValues
          items={[
            ['Costo adicional', fmtMoney(alt.cost)],
            ['Cobertura potencial', alt.scenario.coverage_delta === null ? 'N/D' : `+${jornadas(alt.scenario.coverage_delta)}`],
          ]}
        />
        <Checkbox checked={authorized} onChange={setAuthorized}>
          <span className="font-bold">Autorizo aplicar el cambio y reoptimizar.</span>
        </Checkbox>
        <Checkbox checked={dispatch} onChange={setDispatch}>
          Enviar ofertas después de reoptimizar.
        </Checkbox>
      </Card>
      <Notice tone="neutral" className="mt-3" title="No se confirma ningún cupo automáticamente">
        Cada trabajador debe aceptar la oferta.
      </Notice>
      {apply.error && <div className="mt-3"><ErrorState compact error={apply.error} /></div>}
      {done && <Notice tone="ok" className="mt-3">{done}</Notice>}
      <div className="mt-4 flex justify-end">
        <Button disabled={!authorized || !!done} busy={apply.busy} onClick={() => void run()}>
          Aplicar escenario
        </Button>
      </div>
    </div>
  );
}
