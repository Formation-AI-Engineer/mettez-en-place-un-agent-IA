import { ChangeDetectionStrategy, Component, input, output, viewChild } from '@angular/core';
import { MoveChange, NgxChessBoardModule, NgxChessBoardView } from 'ngx-chess-board';

import { START_FEN } from '../../../core/demo-positions';

/**
 * Enveloppe de `ngx-chess-board` : expose une API minimale (FEN, coup UCI, réinitialisation)
 * et émet la FEN à chaque changement, que le coup vienne de la souris ou du code.
 */
@Component({
  selector: 'app-chess-board',
  imports: [NgxChessBoardModule],
  templateUrl: './chess-board.html',
  styleUrl: './chess-board.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ChessBoard {
  readonly size = input(480);
  readonly fenChange = output<string>();

  private readonly board = viewChild.required<NgxChessBoardView>('board');

  protected onMove(move: MoveChange): void {
    this.fenChange.emit(move.fen);
  }

  /** Joue un coup au format UCI de Lichess (`e2e4`, `e7e8q`) ; la librairie émet ensuite `moveChange`. */
  playMove(uci: string): void {
    this.board().move(toBoardCoords(uci));
  }

  setFen(fen: string): void {
    this.board().setFEN(fen);
    this.fenChange.emit(fen);
  }

  reset(): void {
    this.board().reset();
    this.fenChange.emit(START_FEN);
  }

  undo(): void {
    this.board().undo();
    this.fenChange.emit(this.board().getFEN());
  }

  reverse(): void {
    this.board().reverse();
  }
}

/** `ngx-chess-board` attend la promotion comme un chiffre : 1 dame, 2 tour, 3 fou, 4 cavalier. */
export function toBoardCoords(uci: string): string {
  const promotion: Record<string, string> = { q: '1', r: '2', b: '3', n: '4' };
  const squares = uci.slice(0, 4);
  const piece = uci.slice(4, 5).toLowerCase();
  return squares + (promotion[piece] ?? '');
}
