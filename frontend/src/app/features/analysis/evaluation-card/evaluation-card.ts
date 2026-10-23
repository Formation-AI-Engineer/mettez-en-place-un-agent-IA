import { ChangeDetectionStrategy, Component, computed, input, output } from '@angular/core';

import { Evaluation, Side } from '../../../core/models/analysis';

/** Évaluation Stockfish traduite en langage courant, avec le meilleur coup à jouer d'un clic. */
@Component({
  selector: 'app-evaluation-card',
  templateUrl: './evaluation-card.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EvaluationCard {
  readonly evaluation = input.required<Evaluation>();
  readonly side = input.required<Side>();
  readonly playMove = output<string>();

  /** Le score Stockfish est donné du point de vue du camp au trait. */
  protected readonly verdict = computed(() => describeScore(this.evaluation(), this.side()));
}

export function describeScore(ev: Evaluation, side: Side): string {
  const camp = side === 'white' ? 'les Blancs' : 'les Noirs';
  const autre = side === 'white' ? 'les Noirs' : 'les Blancs';
  if (ev.mate_in !== null) {
    if (ev.mate_in === 0) {
      return 'Partie terminée : mat.';
    }
    return ev.mate_in > 0
      ? `Mat en ${ev.mate_in} pour ${camp}.`
      : `Mat en ${-ev.mate_in} pour ${autre}.`;
  }
  const cp = ev.score_cp ?? 0;
  const pions = (Math.abs(cp) / 100).toFixed(1).replace('.', ',');
  if (Math.abs(cp) < 30) {
    return 'Position équilibrée.';
  }
  return cp > 0 ? `Avantage ${camp} : ${pions} pion.` : `Avantage ${autre} : ${pions} pion.`;
}
