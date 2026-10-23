import { ChangeDetectionStrategy, Component, input } from '@angular/core';

import { ContextMode, ContextPassage } from '../../../core/models/analysis';

const MODE_LABELS: Record<ContextMode, string> = {
  fen: 'position exacte',
  eco: 'même code ECO',
  vectoriel: 'similarité vectorielle',
  aucun: 'aucun',
};

/** Extraits Wikichess retenus par le nœud `contexte_rag`, avec le palier qui les a trouvés et la source. */
@Component({
  selector: 'app-context-passages',
  templateUrl: './context-passages.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ContextPassages {
  readonly passages = input.required<ContextPassage[]>();
  readonly mode = input<ContextMode | null>(null);

  protected modeLabel(mode: ContextMode | null): string {
    return mode ? MODE_LABELS[mode] : '';
  }
}
