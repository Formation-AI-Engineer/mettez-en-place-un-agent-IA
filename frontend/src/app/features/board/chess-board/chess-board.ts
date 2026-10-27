import {
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { MoveChange, NgxChessBoardModule, NgxChessBoardView } from 'ngx-chess-board';

import { START_FEN } from '../../../core/demo-positions';

/**
 * Enveloppe de `ngx-chess-board` : expose une API minimale (PGN, coup UCI, réinitialisation)
 * et émet la FEN à chaque changement, que le coup vienne de la souris ou du code.
 * Elle mémorise aussi l'orientation, que la librairie oublie à chaque chargement.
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
  private readonly cdr = inject(ChangeDetectorRef);
  private readonly _flipped = signal(false);
  /** `true` quand les Noirs sont en bas. */
  readonly flipped = this._flipped.asReadonly();

  protected onMove(move: MoveChange): void {
    this.fenChange.emit(move.fen);
  }

  /** Joue un coup au format UCI de Lichess (`e2e4`, `e7e8q`) ; la librairie émet ensuite `moveChange`. */
  playMove(uci: string): void {
    this.board().move(toBoardCoords(uci));
    this.refresh();
  }

  /**
   * Rejoue une partie depuis la position de départ (PGN en notation anglaise, `1. e4 e5 2. Nf3`).
   * Chaque coup passe par le même chemin qu'un coup joué à la souris : l'historique d'annulation
   * est reconstruit, et l'ancien est effacé. Un PGN vide revient à une nouvelle partie.
   */
  loadPgn(pgn: string): void {
    if (!pgn.trim()) {
      this.reset();
      return;
    }
    this.board().setPGN(pgn);
    this.restoreOrientation();
    this.refresh();
    this.fenChange.emit(this.board().getFEN());
  }

  reset(): void {
    this.board().reset();
    this.restoreOrientation();
    this.refresh();
    this.fenChange.emit(START_FEN);
  }

  undo(): void {
    this.board().undo();
    this.refresh();
    this.fenChange.emit(this.board().getFEN());
  }

  reverse(): void {
    this.board().reverse();
    this._flipped.update((f) => !f);
    this.refresh();
  }

  /** `reset()` et `setPGN()` de la librairie remettent les Blancs en bas : on rétablit le choix. */
  private restoreOrientation(): void {
    if (this._flipped()) {
      this.board().reverse();
    }
  }

  /**
   * La librairie modifie son état sans rien émettre (`reverse`, par exemple). Comme ce composant est
   * en OnPush, Angular ne le redessinerait qu'au prochain événement sur l'échiquier : on le marque
   * donc à vérifier nous-mêmes après chaque appel impératif.
   */
  private refresh(): void {
    this.cdr.markForCheck();
  }
}

/** `ngx-chess-board` attend la promotion comme un chiffre : 1 dame, 2 tour, 3 fou, 4 cavalier. */
export function toBoardCoords(uci: string): string {
  const promotion: Record<string, string> = { q: '1', r: '2', b: '3', n: '4' };
  const squares = uci.slice(0, 4);
  const piece = uci.slice(4, 5).toLowerCase();
  return squares + (promotion[piece] ?? '');
}
