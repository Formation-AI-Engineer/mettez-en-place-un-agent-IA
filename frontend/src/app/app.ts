import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  signal,
  viewChild,
} from '@angular/core';
import { KeyValuePipe } from '@angular/common';
import { toSignal } from '@angular/core/rxjs-interop';
import { catchError, of } from 'rxjs';

import { DEMO_POSITIONS, START_FEN } from './core/demo-positions';
import { AnalysisStore } from './core/services/analysis-store';
import { ChessAgent } from './core/services/chess-agent';
import { CoachCard } from './features/analysis/coach-card/coach-card';
import { ContextPassages } from './features/analysis/context-passages/context-passages';
import { DecisionsTrace } from './features/analysis/decisions-trace/decisions-trace';
import { EvaluationCard } from './features/analysis/evaluation-card/evaluation-card';
import { TheoreticalMoves } from './features/analysis/theoretical-moves/theoretical-moves';
import { VideoList } from './features/analysis/video-list/video-list';
import { ChessBoard } from './features/board/chess-board/chess-board';

/**
 * Coquille de l'application : barre d'outils, bandeau de l'entraîneur, puis une grille
 * échiquier / coups, encyclopédie / vidéos, trace. Chaque changement de position déclenche une analyse.
 */
@Component({
  selector: 'app-root',
  imports: [
    ChessBoard,
    CoachCard,
    TheoreticalMoves,
    EvaluationCard,
    ContextPassages,
    VideoList,
    DecisionsTrace,
    KeyValuePipe,
  ],
  templateUrl: './app.html',
  styleUrl: './app.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(window:resize)': 'onResize()' },
})
export class App {
  private readonly api = inject(ChessAgent);
  protected readonly store = inject(AnalysisStore);
  private readonly board = viewChild.required(ChessBoard);

  protected readonly demos = DEMO_POSITIONS;
  protected readonly fen = signal(START_FEN);
  protected readonly flipped = signal(false);
  private readonly viewportWidth = signal(window.innerWidth);
  protected readonly boardSize = computed(() => Math.min(440, this.viewportWidth() - 56));

  protected readonly health = toSignal(this.api.health().pipe(catchError(() => of(null))), {
    initialValue: undefined,
  });

  constructor() {
    this.store.analyze(START_FEN);
  }

  protected onFen(fen: string): void {
    this.fen.set(fen);
    this.store.analyze(fen);
  }

  protected onPlayMove(uci: string): void {
    this.board().playMove(uci); // l'échiquier émettra fenChange → onFen → analyse
  }

  protected onDemoChange(event: Event): void {
    const fen = (event.target as HTMLSelectElement).value;
    if (fen) {
      this.board().setFen(fen);
    }
  }

  protected reset(): void {
    this.board().reset();
  }

  protected undo(): void {
    this.board().undo();
  }

  protected reverse(): void {
    this.board().reverse();
    this.flipped.update((f) => !f);
  }

  protected onResize(): void {
    this.viewportWidth.set(window.innerWidth);
  }
}
