import { useEffect, useState, type ReactNode } from 'react';
import { X } from 'lucide-react';

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: ReactNode;
  confirmLabel: string;
  confirmTone?: 'primary' | 'danger';
  requireTextInput?: {
    label: string;
    placeholder: string;
    expectedExactValue?: string;
    minLength?: number;
  };
  busy?: boolean;
  onCancel: () => void;
  onConfirm: (inputValue: string) => void;
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel,
  confirmTone = 'primary',
  requireTextInput,
  busy = false,
  onCancel,
  onConfirm,
}: ConfirmDialogProps) {
  const [inputValue, setInputValue] = useState('');

  useEffect(() => {
    if (open) {
      setInputValue('');
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !busy) {
        onCancel();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, busy, onCancel]);

  if (!open) return null;

  const trimmed = inputValue.trim();
  let isInputValid = true;
  if (requireTextInput) {
    if (requireTextInput.expectedExactValue) {
      isInputValid = trimmed === requireTextInput.expectedExactValue;
    } else if (requireTextInput.minLength) {
      isInputValid = trimmed.length >= requireTextInput.minLength;
    } else {
      isInputValid = trimmed.length > 0;
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="yunta-dialog-title"
    >
      <div className="w-full max-w-lg rounded-xl border border-slate-300 bg-white p-5 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <h2 id="yunta-dialog-title" className="text-lg font-bold text-slate-950">
            {title}
          </h2>
          <button
            type="button"
            disabled={busy}
            onClick={onCancel}
            aria-label="Cerrar diálogo"
            className="rounded p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-900 disabled:opacity-50"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        </div>

        <div className="mt-3 text-sm text-slate-800">{description}</div>

        {requireTextInput && (
          <div className="mt-4">
            <label className="block text-sm font-semibold text-slate-900">
              {requireTextInput.label}
              <input
                type="text"
                autoFocus
                value={inputValue}
                disabled={busy}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder={requireTextInput.placeholder}
                className="mt-1.5 w-full rounded-md border border-slate-400 bg-white px-3 py-2 text-sm text-slate-950"
              />
            </label>
          </div>
        )}

        <div className="mt-5 flex flex-wrap justify-end gap-2.5">
          <button
            type="button"
            disabled={busy}
            onClick={onCancel}
            className="rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-100 disabled:opacity-50"
          >
            Volver
          </button>
          <button
            type="button"
            disabled={busy || !isInputValid}
            onClick={() => onConfirm(trimmed)}
            className={`rounded-md px-4 py-2 text-sm font-bold text-white transition disabled:cursor-not-allowed disabled:opacity-50 ${
              confirmTone === 'danger'
                ? 'bg-rose-700 hover:bg-rose-800'
                : 'bg-blue-700 hover:bg-blue-800'
            }`}
          >
            {busy ? 'Procesando en servidor...' : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
