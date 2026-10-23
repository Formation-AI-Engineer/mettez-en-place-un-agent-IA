import { ChangeDetectionStrategy, Component, computed, input } from '@angular/core';

import { AnalyzeResponse } from '../../../core/models/analysis';
import { AnalysisStatus } from '../../../core/services/analysis-store';

/**
 * La parole de l'entraîneur : nom de l'ouverture, trait, explication rédigée par l'agent.
 * Affiche aussi l'état (analyse en cours, erreur) et l'avertissement « texte de secours ».
 */
@Component({
  selector: 'app-coach-card',
  templateUrl: './coach-card.html',
  styleUrl: './coach-card.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CoachCard {
  readonly result = input<AnalyzeResponse | null>(null);
  readonly status = input<AnalysisStatus>('idle');
  readonly error = input<string | null>(null);

  protected readonly title = computed(() => {
    const r = this.result();
    if (!r) {
      return 'Bienvenue';
    }
    if (r.ouverture) {
      return r.ouverture.name;
    }
    if (r.partie_terminee) {
      return 'Partie terminée';
    }
    return r.en_theorie === false ? 'Hors des sentiers battus' : 'Position de départ';
  });

  protected readonly subtitle = computed(() => {
    const r = this.result();
    if (!r) {
      return "Joue un coup ou choisis une position : l'agent analyse après chaque coup.";
    }
    const trait = r.trait === 'white' ? 'aux Blancs' : 'aux Noirs';
    const eco = r.ouverture?.eco ? ` · ECO ${r.ouverture.eco}` : '';
    return `Trait ${trait} · coup n° ${r.numero_coup}${eco}`;
  });

  protected readonly isFallback = computed(() => this.result()?.explication_source === 'modele');
}
