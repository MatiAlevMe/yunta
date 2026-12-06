import { useEffect, type ReactNode } from 'react';
import { match, navigate, usePath } from './app/router';
import { SessionProvider, useSession } from './app/session';
import { CONTRACTOR_NAV, DeskShell, PublicShell, REVIEWER_NAV, WorkerShell } from './app/shells';
import { Convocar } from './screens/contractor/Convocar';
import { FaenaDetail } from './screens/contractor/FaenaDetail';
import { FaenaNew } from './screens/contractor/FaenaNew';
import { FaenasList } from './screens/contractor/Faenas';
import { Field } from './screens/contractor/Field';
import { ContractorHome } from './screens/contractor/Home';
import { Messages } from './screens/contractor/Messages';
import { People, SmartSearch } from './screens/contractor/People';
import { Planning } from './screens/contractor/Planning';
import { Results } from './screens/contractor/Results';
import { Trust } from './screens/contractor/Trust';
import { WorkerPassport } from './screens/contractor/WorkerPassport';
import { ReviewerTrust } from './screens/reviewer/Review';
import { Login } from './screens/shared/Login';
import { Support } from './screens/shared/Support';
import { WorkerChat } from './screens/worker/Chat';
import { PassportHistory, PassportShift } from './screens/worker/History';
import { Opportunities, WorkerHome } from './screens/worker/Home';
import { ProfileInterview } from './screens/worker/Interview';
import { WorkerOffer } from './screens/worker/Offer';
import { PassportHome, PassportPreferences, PassportProfile, PassportRevisions } from './screens/worker/Passport';
import { PassportSchedule, PassportScheduleNew } from './screens/worker/Schedule';
import { PassportShareNew, PassportShares, PublicPassport } from './screens/worker/Share';
import { PassportSkillEdit, PassportSkillEvidence, PassportSkills } from './screens/worker/Skills';
import { Spinner } from './ui/primitives';
import { EmptyState } from './ui/states';

type Route = [pattern: string, render: (p: Record<string, string>) => ReactNode];

const CONTRACTOR: Route[] = [
  ['/inicio', () => <ContractorHome />],
  ['/faenas', () => <FaenasList />],
  ['/faenas/nueva', () => <FaenaNew />],
  ['/faenas/:id', (p) => <FaenaDetail id={p.id} />],
  ['/faenas/:id/convocar', (p) => <Convocar id={p.id} />],
  ['/personas', () => <People />],
  ['/personas/buscar', () => <SmartSearch />],
  ['/personas/:id', (p) => <WorkerPassport id={p.id} />],
  ['/planificacion', () => <Planning />],
  ['/mensajes', () => <Messages />],
  ['/confianza', () => <Trust />],
  ['/terreno', () => <Field />],
  ['/resultados', () => <Results />],
  ['/soporte', () => <Support />],
];

const REVIEWER: Route[] = [
  ['/inicio', () => <ContractorHome readOnly />],
  ['/confianza', () => <ReviewerTrust />],
  ['/resultados', () => <Results />],
  ['/soporte', () => <Support />],
];

const WORKER: Route[] = [
  ['/inicio', () => <WorkerHome />],
  ['/ofertas/:id', (p) => <WorkerOffer id={p.id} />],
  ['/oportunidades', () => <Opportunities />],
  ['/chat', () => <WorkerChat />],
  ['/pasaporte', () => <PassportHome />],
  ['/pasaporte/perfil', () => <PassportProfile />],
  ['/pasaporte/preferencias', () => <PassportPreferences />],
  ['/pasaporte/competencias', () => <PassportSkills />],
  ['/pasaporte/competencias/nueva', () => <PassportSkillEdit />],
  ['/pasaporte/competencias/:id', (p) => <PassportSkillEdit key={p.id} id={p.id} />],
  ['/pasaporte/competencias/:id/respaldo', (p) => <PassportSkillEvidence id={p.id} />],
  ['/pasaporte/horarios', () => <PassportSchedule />],
  ['/pasaporte/horarios/nuevo', () => <PassportScheduleNew />],
  ['/pasaporte/historial', () => <PassportHistory />],
  ['/pasaporte/historial/:id', (p) => <PassportShift id={p.id} />],
  ['/pasaporte/cambios', () => <PassportRevisions />],
  ['/pasaporte/compartir', () => <PassportShareNew />],
  ['/pasaporte/enlaces', () => <PassportShares />],
  ['/pasaporte/ia', () => <ProfileInterview />],
];

function resolve(routes: Route[], path: string): ReactNode | null {
  for (const [pattern, render] of routes) {
    const params = match(pattern, path);
    if (params) return render(params);
  }
  return null;
}

function NotFound() {
  return (
    <EmptyState title="Página no encontrada" action={<button type="button" className="min-h-11 font-bold text-accion" onClick={() => navigate('/inicio')}>Ir al inicio</button>}>
      La dirección no existe o no corresponde a tu rol.
    </EmptyState>
  );
}

function Redirect({ to }: { to: string }) {
  useEffect(() => navigate(to, { replace: true }), [to]);
  return null;
}

function Router() {
  const path = usePath();
  const { user, checking } = useSession();

  const shared = match('/passport/s/:token', path);
  if (shared) {
    return (
      <PublicShell>
        <PublicPassport token={shared.token} />
      </PublicShell>
    );
  }
  if (checking) return <div className="p-6"><Spinner label="Verificando sesión…" /></div>;
  if (!user) return <Login />;
  if (path === '/' || path === '') return <Redirect to="/inicio" />;

  if (user.role === 'WORKER') {
    return <WorkerShell>{resolve(WORKER, path) ?? <NotFound />}</WorkerShell>;
  }
  const isReviewer = user.role === 'REVIEWER';
  const page = resolve(isReviewer ? REVIEWER : CONTRACTOR, path);
  return <DeskShell items={isReviewer ? REVIEWER_NAV : CONTRACTOR_NAV}>{page ?? <NotFound />}</DeskShell>;
}

export default function App() {
  return (
    <SessionProvider>
      <Router />
    </SessionProvider>
  );
}
