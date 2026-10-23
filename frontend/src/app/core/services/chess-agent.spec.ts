import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';

import { ChessAgent } from './chess-agent';

describe('ChessAgent', () => {
  let api: ChessAgent;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    api = TestBed.inject(ChessAgent);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('envoie la FEN en POST à /api/v1/agent/analyze', () => {
    let recu: unknown;
    api.analyze('fen de test').subscribe((r) => (recu = r));

    const req = http.expectOne('/api/v1/agent/analyze');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ fen: 'fen de test' });
    req.flush({ fen: 'fen de test', explication: 'ok' });

    expect(recu).toEqual({ fen: 'fen de test', explication: 'ok' });
  });

  it('lit le healthcheck', () => {
    api.health().subscribe();
    expect(http.expectOne('/api/v1/healthcheck').request.method).toBe('GET');
  });
});
