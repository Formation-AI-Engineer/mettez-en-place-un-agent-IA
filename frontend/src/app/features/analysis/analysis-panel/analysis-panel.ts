import { ChangeDetectionStrategy, Component, computed, input, output } from '@angular/core';

import { AnalyzeResponse } from '../../../core/models/analysis';
import { AnalysisStatus } from '../../../core/services/analysis-store';
import { ContextPassages } from '../context-passages/context-passages';
import { DecisionsTrace } from '../decisions-trace/decisions-trace';
import { EvaluationCard } from '../evaluation-card/evaluation-card';
import { TheoreticalMoves } from '../theoretical-moves/theoretical-moves';
import { VideoList } from '../video-list/video-list';

/**
 * Panneau de recommandations : assemble les sections selon ce que l'agent a renvoyé.
 * Composant de présentation : il ne connaît ni le store ni HTTP, il reçoit des entrées et émet un coup.
 */
@Component({
  selector: 'app-analysis-panel',
  imports: [TheoreticalMoves, EvaluationCard, ContextPassages, VideoList, DecisionsTrace],
  templateUrl: './analysis-panel.html',
  styleUrl: './analysis-panel.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AnalysisPanel {
  readonly result = input<AnalyzeResponse | null>(null);
  readonly status = input<AnalysisStatus>('idle');
  readonly error = input<string | null>(null);
  readonly playMove = output<string>();

  protected readonly sideLabel = computed(() =>
    this.result()?.trait === 'white' ? 'aux Blancs' : 'aux Noirs',
  );
  protected readonly isFallback = computed(() => this.result()?.explication_source === 'modele');
}
