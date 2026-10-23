import { ChangeDetectionStrategy, Component, input } from '@angular/core';

/** Le journal du graphe LangGraph : quel nœud a tourné, ce qu'il a trouvé, pourquoi il a bifurqué. */
@Component({
  selector: 'app-decisions-trace',
  templateUrl: './decisions-trace.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class DecisionsTrace {
  readonly decisions = input.required<string[]>();
  readonly errors = input<string[]>([]);
}
