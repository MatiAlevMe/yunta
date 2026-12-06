import { RefreshCw } from 'lucide-react';
import { goBack, useTitle } from '../../app/router';
import { useRemote } from '../../app/session';
import { BackButton, Button, Card, Chip, Notice, PageHeader, type Tone } from '../../ui/primitives';
import { Loadable } from '../../ui/states';

const CAP: Record<string, { label: string; tone: Tone }> = {
  LIVE_TESTED: { label: 'Disponible', tone: 'ok' },
  LIVE_UNVERIFIED: { label: 'Por comprobar', tone: 'warn' },
  MOCK: { label: 'Simulado', tone: 'warn' },
  DEGRADED: { label: 'Degradado', tone: 'warn' },
  DISABLED: { label: 'Según configuración', tone: 'neutral' },
  NOT_IMPLEMENTED: { label: 'No implementado', tone: 'neutral' },
};

/** X01 · Diagnóstico y soporte: capacidades reales, sin secretos ni reset por defecto. */
export function Support() {
  useTitle('Diagnóstico y soporte');
  const data = useRemote(async (api) => {
    const [salud, ready, core, caps] = await Promise.allSettled([api.getSalud(), api.getReady(), api.getCoreCapabilities(), api.getCapabilities()]);
    return { salud, ready, core, caps };
  }, []);

  return (
    <>
      <PageHeader
        back={<BackButton label="Volver a la tarea anterior" onClick={() => goBack('/inicio')} />}
        title="Estado del sistema"
        subtitle="Información de soporte · fuera de la operación cotidiana."
        actions={
          <Button variant="secondary" onClick={data.reload}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" /> Actualizar estado
          </Button>
        }
      />
      <Loadable state={data}>
        {({ salud, ready, core, caps }) => {
          const flags = core.status === 'fulfilled' ? core.value.feature_flags : null;
          const c = caps.status === 'fulfilled' ? caps.value.capabilities : null;
          const rows: Array<[string, { label: string; tone: Tone }, string]> = [
            ['Backend HTTP', salud.status === 'fulfilled' ? CAP.LIVE_TESTED : { label: 'Sin respuesta', tone: 'error' }, salud.status === 'fulfilled' ? `Versión ${salud.value.version}` : 'No responde /api/salud'],
            ['Base de datos y migraciones', ready.status === 'fulfilled' && ready.value.estado === 'ready' ? CAP.LIVE_TESTED : { label: 'No lista', tone: 'error' }, '/api/ready'],
            ['Canal WhatsApp', c ? CAP[c.whatsapp_channel.status] ?? { label: c.whatsapp_channel.status, tone: 'neutral' } : CAP.DISABLED, c?.whatsapp_channel.reason_code ?? ''],
            ['Proveedor de IA', flags ? (flags.llm_enabled ? CAP.LIVE_UNVERIFIED : CAP.DISABLED) : CAP.DISABLED, flags?.llm_enabled ? 'LLM habilitado' : 'LLM apagado (edición manual disponible)'],
            ['Consulta normativa Croma', flags ? (flags.croma_enabled ? CAP.LIVE_UNVERIFIED : CAP.DISABLED) : CAP.DISABLED, ''],
            ['Voz', c ? CAP[c.voice_extra.status] ?? { label: c.voice_extra.status, tone: 'neutral' } : CAP.DISABLED, c?.voice_extra.reason_code ?? ''],
            ['Envío optimizado', flags ? (flags.optimized_waves_enabled ? CAP.LIVE_UNVERIFIED : CAP.DISABLED) : CAP.DISABLED, 'OPTIMIZED_WAVES_ENABLED'],
            ['Aplicar escenarios What-if', flags ? (flags.what_if_apply_enabled ? CAP.LIVE_UNVERIFIED : CAP.DISABLED) : CAP.DISABLED, 'WHAT_IF_APPLY_ENABLED'],
          ];
          return (
            <>
              <Card>
                <h2 className="mb-2 text-lg font-bold">Servicios</h2>
                <ul className="divide-y divide-linea">
                  {rows.map(([name, st, note]) => (
                    <li key={name} className="flex flex-wrap items-center justify-between gap-2 py-3">
                      <span>
                        <span className="font-bold">{name}</span>
                        {note && <span className="block text-sm text-suave">{note}</span>}
                      </span>
                      <Chip tone={st.tone}>{st.label}</Chip>
                    </li>
                  ))}
                </ul>
              </Card>
              {salud.status === 'fulfilled' && salud.value.modo_demo && (
                <Notice tone="neutral" className="mt-4" title="Entorno demo">
                  Los datos de esta sesión son sintéticos. El soporte puede consultar la configuración sin exponer credenciales.
                </Notice>
              )}
            </>
          );
        }}
      </Loadable>
    </>
  );
}
