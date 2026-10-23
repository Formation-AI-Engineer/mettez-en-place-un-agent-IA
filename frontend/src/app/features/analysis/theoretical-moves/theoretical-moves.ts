import { DecimalPipe, PercentPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, input, output } from '@angular/core';

import { TheoreticalMove } from '../../../core/models/analysis';

/** Coups joués par les maîtres : fréquence et répartition des résultats. Un clic joue le coup. */
@Component({
  selector: 'app-theoretical-moves',
  imports: [DecimalPipe, PercentPipe],
  templateUrl: './theoretical-moves.html',
  styleUrl: './theoretical-moves.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TheoreticalMoves {
  readonly moves = input.required<TheoreticalMove[]>();
  readonly playMove = output<string>();
}
