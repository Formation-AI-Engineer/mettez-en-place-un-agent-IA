import { Component, ViewChild, inject, signal } from '@angular/core';
import { KeyValuePipe } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { MoveChange, NgxChessBoardModule, NgxChessBoardView } from 'ngx-chess-board';

interface HealthResponse {
  status: string;
  app: string;
  env: string;
  services: Record<string, string>;
}

@Component({
  selector: 'app-root',
  imports: [NgxChessBoardModule, KeyValuePipe],
  templateUrl: './app.html',
  styleUrl: './app.scss',
})
export class App {
  private readonly http = inject(HttpClient);

  @ViewChild('board', { static: false }) board!: NgxChessBoardView;

  protected readonly fen = signal('rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1');
  protected readonly lastMove = signal<string | null>(null);
  protected readonly health = signal<HealthResponse | null>(null);
  protected readonly healthError = signal<string | null>(null);

  constructor() {
    this.http.get<HealthResponse>('/api/v1/healthcheck').subscribe({
      next: (h) => this.health.set(h),
      error: (err) => this.healthError.set(err?.message ?? 'API injoignable'),
    });
  }

  onMove(move: MoveChange): void {
    this.lastMove.set(move.pgn?.pgn ?? null);
    this.fen.set(move.fen);
  }

  reset(): void {
    this.board.reset();
    this.lastMove.set(null);
    this.fen.set(this.board.getFEN());
  }
}
