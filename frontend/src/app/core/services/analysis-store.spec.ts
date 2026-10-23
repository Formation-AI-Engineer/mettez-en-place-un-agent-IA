import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse } from '@angular/common/http';
import { of, throwError } from 'rxjs';

import { AnalyzeResponse } from '../models/analysis';
import { ANALYSIS_DEBOUNCE_MS, AnalysisStore, describeError } from './analysis-store';
import { ChessAgent } from './chess-agent';

const RESULT = {
  fen: 'fen A',
  explication: 'Explication.',
  explication_source: 'llm',
  decisions: [],
  erreurs: [],
} as unknown as AnalyzeResponse;

const attendre = (ms: number) => new Promise((r) => setTimeout(r, ms));

function configurer(analyze: ReturnType<typeof vi.fn>, debounce = 0): AnalysisStore {
  TestBed.configureTestingModule({
    providers: [
      { provide: ChessAgent, useValue: { analyze } },
      { provide: ANALYSIS_DEBOUNCE_MS, useValue: debounce },
    ],
  });
  return TestBed.inject(AnalysisStore);
}

describe('AnalysisStore', () => {
  it('passe en loading puis ready avec le résultat', async () => {
    const analyze = vi.fn(() => of(RESULT));
    const store = configurer(analyze);

    expect(store.status()).toBe('idle');
    store.analyze('fen A');
    expect(store.status()).toBe('loading');
    await attendre(5);

    expect(store.status()).toBe('ready');
    expect(store.result()).toEqual(RESULT);
    expect(analyze).toHaveBeenCalledWith('fen A');
  });

  it("n'appelle l'API qu'une fois quand les coups s'enchaînent (anti-rebond)", async () => {
    const analyze = vi.fn(() => of(RESULT));
    const store = configurer(analyze, 30);

    store.analyze('fen 1');
    store.analyze('fen 2');
    store.analyze('fen 3');
    await attendre(60);

    expect(analyze).toHaveBeenCalledTimes(1);
    expect(analyze).toHaveBeenCalledWith('fen 3');
  });

  it("expose le detail de l'API en cas de 422", async () => {
    const erreur = new HttpErrorResponse({ status: 422, error: { detail: 'FEN invalide : ...' } });
    const store = configurer(vi.fn(() => throwError(() => erreur)));

    store.analyze('pas une fen');
    await attendre(5);

    expect(store.status()).toBe('error');
    expect(store.error()).toBe('FEN invalide : ...');
    expect(store.result()).toBeNull();
  });

  it('clear remet le store à zéro', async () => {
    const store = configurer(vi.fn(() => of(RESULT)));
    store.analyze('fen A');
    await attendre(5);
    store.clear();
    expect(store.status()).toBe('idle');
    expect(store.result()).toBeNull();
  });
});

describe('describeError', () => {
  it('reconnaît un backend arrêté', () => {
    expect(describeError(new HttpErrorResponse({ status: 0 }))).toContain('injoignable');
  });

  it('donne le statut quand il n’y a pas de detail', () => {
    expect(describeError(new HttpErrorResponse({ status: 500 }))).toBe("Erreur 500 de l'API.");
  });

  it('gère une erreur qui n’est pas HTTP', () => {
    expect(describeError(new Error('boom'))).toBe('Erreur inattendue.');
  });
});
