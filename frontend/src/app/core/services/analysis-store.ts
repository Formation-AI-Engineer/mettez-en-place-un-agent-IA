import { HttpErrorResponse } from '@angular/common/http';
import { Injectable, InjectionToken, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Subject, catchError, debounceTime, map, of, switchMap } from 'rxjs';

import { AnalyzeResponse } from '../models/analysis';
import { ChessAgent } from './chess-agent';

/** Délai d'anti-rebond entre le dernier coup joué et l'appel à l'agent (surchargé à 0 dans les tests). */
export const ANALYSIS_DEBOUNCE_MS = new InjectionToken<number>('ANALYSIS_DEBOUNCE_MS', {
  providedIn: 'root',
  factory: () => 500,
});

export type AnalysisStatus = 'idle' | 'loading' | 'ready' | 'error';

/**
 * État de l'analyse courante, exposé en signaux en lecture seule.
 *
 * Chaque coup pousse une FEN dans `requests` ; `debounceTime` attend que le joueur ait fini d'enchaîner
 * ses coups, `switchMap` annule l'appel HTTP précédent s'il est encore en vol. Une seule analyse à la fois,
 * toujours celle de la dernière position.
 */
@Injectable({ providedIn: 'root' })
export class AnalysisStore {
  private readonly api = inject(ChessAgent);
  private readonly requests = new Subject<string>();

  private readonly _status = signal<AnalysisStatus>('idle');
  private readonly _result = signal<AnalyzeResponse | null>(null);
  private readonly _error = signal<string | null>(null);

  readonly status = this._status.asReadonly();
  readonly result = this._result.asReadonly();
  readonly error = this._error.asReadonly();
  readonly isLoading = computed(() => this._status() === 'loading');

  constructor() {
    this.requests
      .pipe(
        debounceTime(inject(ANALYSIS_DEBOUNCE_MS)),
        switchMap((fen) =>
          this.api.analyze(fen).pipe(
            map((result) => ({ result, error: null as string | null })),
            catchError((err: unknown) => of({ result: null, error: describeError(err) })),
          ),
        ),
        takeUntilDestroyed(),
      )
      .subscribe(({ result, error }) => {
        this._result.set(result);
        this._error.set(error);
        this._status.set(error ? 'error' : 'ready');
      });
  }

  /** Demande l'analyse d'une position ; l'appel part après le délai d'anti-rebond. */
  analyze(fen: string): void {
    this._status.set('loading');
    this._error.set(null);
    this.requests.next(fen);
  }

  clear(): void {
    this._status.set('idle');
    this._result.set(null);
    this._error.set(null);
  }
}

/** Message lisible à partir d'une erreur HTTP : 422 ou 503 portent un `detail` écrit par l'API. */
export function describeError(err: unknown): string {
  if (err instanceof HttpErrorResponse) {
    if (err.status === 0) {
      return 'API injoignable : vérifie que le backend est démarré.';
    }
    const detail = (err.error as { detail?: unknown } | null)?.detail;
    if (typeof detail === 'string') {
      return detail;
    }
    return `Erreur ${err.status} de l'API.`;
  }
  return 'Erreur inattendue.';
}
