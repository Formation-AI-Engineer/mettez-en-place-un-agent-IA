import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { AnalyzeResponse, HealthResponse } from '../models/analysis';

/** Client HTTP de l'API : une méthode par route, typée par le contrat de `models/analysis.ts`. */
@Injectable({ providedIn: 'root' })
export class ChessAgent {
  private readonly http = inject(HttpClient);
  private readonly base = '/api/v1'; // chemin relatif : proxy ng serve en dev, nginx en Docker

  health(): Observable<HealthResponse> {
    return this.http.get<HealthResponse>(`${this.base}/healthcheck`);
  }

  analyze(fen: string): Observable<AnalyzeResponse> {
    return this.http.post<AnalyzeResponse>(`${this.base}/agent/analyze`, { fen });
  }
}
