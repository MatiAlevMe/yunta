import { useEffect, useState, type ComponentType, type ReactNode } from 'react';
import {
  BarChart3,
  CalendarDays,
  Check,
  Home,
  LifeBuoy,
  LogOut,
  Menu,
  MessageSquare,
  Shield,
  TrendingUp,
  User,
  X,
} from 'lucide-react';
import { Avatar, Logo, cx } from '../ui/primitives';
import { navigate, usePath } from './router';
import { useRemote, useSession, useUser } from './session';

export interface NavItem {
  to: string;
  label: string;
  icon: ComponentType<{ className?: string }>;
}

export const CONTRACTOR_NAV: NavItem[] = [
  { to: '/inicio', label: 'Inicio', icon: Home },
  { to: '/faenas', label: 'Faenas', icon: CalendarDays },
  { to: '/personas', label: 'Personas', icon: User },
  { to: '/planificacion', label: 'Planificación', icon: BarChart3 },
  { to: '/mensajes', label: 'Mensajes', icon: MessageSquare },
  { to: '/confianza', label: 'Confianza', icon: Shield },
  { to: '/terreno', label: 'Terreno', icon: Check },
  { to: '/resultados', label: 'Resultados', icon: TrendingUp },
];

export const REVIEWER_NAV: NavItem[] = [
  { to: '/inicio', label: 'Inicio', icon: Home },
  { to: '/confianza', label: 'Confianza', icon: Shield },
  { to: '/resultados', label: 'Resultados', icon: TrendingUp },
];

function isActive(path: string, to: string) {
  return path === to || path.startsWith(`${to}/`);
}

function useDemoFlag(): boolean {
  const salud = useRemote((api) => api.getSalud(), []);
  return Boolean(salud.data?.modo_demo);
}

function SkipLink() {
  return (
    <a
      href="#contenido"
      className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:font-bold focus:text-accion"
    >
      Saltar al contenido
    </a>
  );
}

function AccountMenu({ onNavigate }: { onNavigate?: () => void }) {
  const user = useUser();
  const { signOut } = useSession();
  const demo = useDemoFlag();
  const [open, setOpen] = useState(false);
  return (
    <div className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full min-h-12 items-center gap-3 rounded-lg px-2 py-2 text-left hover:bg-menta-fuerte"
      >
        <Avatar name={user.displayName} size="sm" />
        <span className="min-w-0">
          <span className="block truncate text-sm font-bold">{user.displayName}</span>
          <span className="block text-xs text-suave">{demo ? 'Sesión demo' : 'Sesión activa'}</span>
        </span>
      </button>
      {open && (
        <div role="menu" className="absolute bottom-full left-0 mb-2 w-full rounded-xl border border-linea bg-white p-1 shadow-lg">
          {user.role !== 'WORKER' && (
            <button
              role="menuitem"
              type="button"
              onClick={() => {
                setOpen(false);
                onNavigate?.();
                navigate('/soporte');
              }}
              className="flex w-full min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-bold text-tinta hover:bg-panel"
            >
              <LifeBuoy className="h-4 w-4" aria-hidden="true" /> Diagnóstico y soporte
            </button>
          )}
          <button
            role="menuitem"
            type="button"
            onClick={() => void signOut().then(() => navigate('/', { replace: true }))}
            className="flex w-full min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-bold text-tinta hover:bg-panel"
          >
            <LogOut className="h-4 w-4" aria-hidden="true" /> Cerrar sesión
          </button>
        </div>
      )}
    </div>
  );
}

function SideNav({ items, onNavigate }: { items: NavItem[]; onNavigate?: () => void }) {
  const path = usePath();
  return (
    <nav aria-label="Navegación principal" className="flex-1">
      <ul className="space-y-1">
        {items.map(({ to, label, icon: Icon }) => {
          const active = isActive(path, to);
          return (
            <li key={to}>
              <a
                href={to}
                aria-current={active ? 'page' : undefined}
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate?.();
                  navigate(to);
                }}
                className={cx(
                  'flex min-h-11 items-center gap-3 rounded-lg px-3 text-[15px]',
                  active ? 'bg-menta-fuerte font-bold text-tinta' : 'text-tinta/85 hover:bg-menta-fuerte/70',
                )}
              >
                <Icon className={cx('h-5 w-5', active ? 'text-accion' : 'text-suave')} aria-hidden="true" />
                {label}
              </a>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

/** Contratista y revisor: menú lateral persistente en escritorio; cajón en móvil. */
export function DeskShell({ items, children }: { items: NavItem[]; children: ReactNode }) {
  const [drawer, setDrawer] = useState(false);
  const path = usePath();
  useEffect(() => setDrawer(false), [path]);
  const quick = items.filter((i) => i.to === '/faenas' || i.to === '/terreno' || (items.length <= 3 && i.to !== '/inicio'));

  return (
    <div className="min-h-dvh bg-white lg:flex">
      <SkipLink />
      <aside className="sticky top-0 hidden h-dvh w-64 shrink-0 flex-col bg-panel p-4 lg:flex">
        <div className="mb-6 px-2 pt-1">
          <Logo />
        </div>
        <SideNav items={items} />
        <div className="border-t border-linea pt-3">
          <AccountMenu />
        </div>
      </aside>

      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-linea bg-white px-4 lg:hidden">
        <Logo size="sm" />
        <button
          type="button"
          aria-label="Abrir menú"
          aria-expanded={drawer}
          onClick={() => setDrawer(true)}
          className="inline-flex h-11 w-11 items-center justify-center rounded-lg text-accion hover:bg-panel"
        >
          <Menu className="h-6 w-6" aria-hidden="true" />
        </button>
      </header>

      {drawer && (
        <div className="fixed inset-0 z-40 lg:hidden" role="dialog" aria-modal="true" aria-label="Menú">
          <button type="button" aria-label="Cerrar menú" className="absolute inset-0 bg-tinta/40" onClick={() => setDrawer(false)} />
          <div className="absolute inset-y-0 left-0 flex w-72 max-w-[85vw] flex-col bg-panel p-4">
            <div className="mb-4 flex items-center justify-between px-2">
              <Logo />
              <button type="button" aria-label="Cerrar menú" onClick={() => setDrawer(false)} className="inline-flex h-11 w-11 items-center justify-center rounded-lg text-suave">
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
            <SideNav items={items} onNavigate={() => setDrawer(false)} />
            <div className="border-t border-linea pt-3">
              <AccountMenu onNavigate={() => setDrawer(false)} />
            </div>
          </div>
        </div>
      )}

      <main id="contenido" tabIndex={-1} className="min-w-0 flex-1 px-4 pb-24 pt-6 sm:px-8 lg:py-8">
        <div className="mx-auto max-w-5xl">{children}</div>
      </main>

      <nav aria-label="Accesos rápidos" className="fixed inset-x-0 bottom-0 z-30 border-t border-linea bg-white lg:hidden">
        <ul className="grid" style={{ gridTemplateColumns: `repeat(${quick.length + 1}, minmax(0, 1fr))` }}>
          {quick.map(({ to, label, icon: Icon }) => {
            const on = isActive(path, to);
            return (
              <li key={to}>
                <a
                  href={to}
                  aria-current={on ? 'page' : undefined}
                  onClick={(e) => {
                    e.preventDefault();
                    navigate(to);
                  }}
                  className="flex min-h-16 flex-col items-center justify-center gap-0.5 text-xs"
                >
                  <span className={cx('flex h-7 w-16 items-center justify-center rounded-full', on && 'bg-menta')}>
                    <Icon className={cx('h-5 w-5', on ? 'text-accion' : 'text-suave')} aria-hidden="true" />
                  </span>
                  <span className={on ? 'font-bold text-accion' : 'text-suave'}>{label}</span>
                </a>
              </li>
            );
          })}
          <li>
            <button type="button" onClick={() => setDrawer(true)} className="flex min-h-16 w-full flex-col items-center justify-center gap-0.5 text-xs text-suave">
              <span className="flex h-7 w-16 items-center justify-center rounded-full">
                <Menu className="h-5 w-5" aria-hidden="true" />
              </span>
              Más
            </button>
          </li>
        </ul>
      </nav>
    </div>
  );
}

const WORKER_TABS: NavItem[] = [
  { to: '/inicio', label: 'Inicio', icon: Home },
  { to: '/chat', label: 'Chat', icon: MessageSquare },
  { to: '/pasaporte', label: 'Pasaporte', icon: User },
];

/** Trabajador: web móvil con tres destinos fijos. */
export function WorkerShell({ children, language }: { children: ReactNode; language?: string }) {
  const path = usePath();
  const { signOut } = useSession();
  const active = (to: string) =>
    to === '/inicio' ? isActive(path, '/inicio') || isActive(path, '/ofertas') || isActive(path, '/oportunidades') : isActive(path, to);
  return (
    <div className="min-h-dvh bg-marfil">
      <SkipLink />
      <div className="mx-auto flex min-h-dvh max-w-[480px] flex-col bg-white sm:border-x sm:border-linea">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-linea bg-white px-4">
          <Logo size="sm" />
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => navigate('/pasaporte/perfil')}
              aria-label={`Idioma: ${(language ?? 'es').slice(0, 2).toUpperCase()}. Cambiar en Mi perfil`}
              className="inline-flex h-11 min-w-11 items-center justify-center rounded-lg px-2 text-sm font-bold text-tinta hover:bg-panel"
            >
              {(language ?? 'es').slice(0, 2).toUpperCase()}
            </button>
            <button
              type="button"
              onClick={() => void signOut().then(() => navigate('/', { replace: true }))}
              aria-label="Cerrar sesión"
              className="inline-flex h-11 w-11 items-center justify-center rounded-lg text-suave hover:bg-panel"
            >
              <LogOut className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>
        </header>
        <main id="contenido" tabIndex={-1} className="flex-1 px-4 pb-28 pt-5">
          {children}
        </main>
        <nav aria-label="Navegación principal" className="fixed inset-x-0 bottom-0 z-30 mx-auto max-w-[480px] border-t border-linea bg-white sm:border-x">
          <ul className="grid grid-cols-3">
            {WORKER_TABS.map(({ to, label, icon: Icon }) => {
              const on = active(to);
              return (
                <li key={to}>
                  <a
                    href={to}
                    aria-current={on ? 'page' : undefined}
                    onClick={(e) => {
                      e.preventDefault();
                      navigate(to);
                    }}
                    className="flex min-h-16 flex-col items-center justify-center gap-0.5 text-xs"
                  >
                    <span className={cx('flex h-7 w-16 items-center justify-center rounded-full', on && 'bg-menta')}>
                      <Icon className={cx('h-5 w-5', on ? 'text-accion' : 'text-suave')} aria-hidden="true" />
                    </span>
                    <span className={on ? 'font-bold text-accion' : 'text-suave'}>{label}</span>
                  </a>
                </li>
              );
            })}
          </ul>
        </nav>
      </div>
    </div>
  );
}

/** Lectura pública sin navegación privada. */
export function PublicShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-dvh bg-marfil">
      <div className="mx-auto min-h-dvh max-w-[480px] bg-white sm:border-x sm:border-linea">
        <header className="flex h-14 items-center justify-between border-b border-linea px-4">
          <Logo size="sm" />
          <span className="rounded-full bg-gris px-2.5 py-0.5 text-xs font-bold text-gris-texto">Solo lectura</span>
        </header>
        <main id="contenido" className="px-4 py-5">
          {children}
        </main>
      </div>
    </div>
  );
}
