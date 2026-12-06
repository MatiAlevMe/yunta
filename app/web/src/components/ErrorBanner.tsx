import { AlertOctagon, RefreshCw } from 'lucide-react';
import type { ApiErrorDetail } from '../contracts/types';

interface ErrorBannerProps {
  error: ApiErrorDetail | string | null;
  onRetry?: () => void;
  onDismiss?: () => void;
}

export function ErrorBanner({ error, onRetry, onDismiss }: ErrorBannerProps) {
  if (!error) return null;

  const detail: ApiErrorDetail =
    typeof error === 'string'
      ? { code: 'CLIENT_ERROR', message: error, retryable: true }
      : error;

  return (
    <div
      role="alert"
      className="flex flex-wrap items-start justify-between gap-3 rounded-lg border-2 border-rose-700 bg-rose-50 p-4 text-rose-950"
    >
      <div className="flex items-start gap-2.5">
        <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
        <div className="text-sm">
          <p className="font-bold">Error ({detail.code})</p>
          <p className="mt-0.5">{detail.message}</p>
        </div>
      </div>
      <div className="flex items-center gap-2">
        {onRetry && detail.retryable && (
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-1.5 rounded border border-rose-700 bg-white px-3 py-1.5 text-xs font-bold text-rose-900 hover:bg-rose-100"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Reintentar
          </button>
        )}
        {onDismiss && (
          <button
            type="button"
            onClick={onDismiss}
            className="rounded border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold text-rose-900 hover:bg-rose-100"
          >
            Cerrar
          </button>
        )}
      </div>
    </div>
  );
}
