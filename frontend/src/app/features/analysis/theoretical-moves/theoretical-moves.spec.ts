import { registerLocaleData } from '@angular/common';
import localeFr from '@angular/common/locales/fr';
import { LOCALE_ID } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TheoreticalMove } from '../../../core/models/analysis';
import { TheoreticalMoves } from './theoretical-moves';

const MOVES: TheoreticalMove[] = [
  { san: 'Bc5', uci: 'f8c5', games: 25000, white_rate: 0.35, draw_rate: 0.4, black_rate: 0.25 },
  { san: 'Nf6', uci: 'g8f6', games: 18000, white_rate: 0.36, draw_rate: 0.38, black_rate: 0.26 },
];

registerLocaleData(localeFr);

describe('TheoreticalMoves', () => {
  let fixture: ComponentFixture<TheoreticalMoves>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TheoreticalMoves],
      providers: [{ provide: LOCALE_ID, useValue: 'fr-FR' }],
    }).compileComponents();
    fixture = TestBed.createComponent(TheoreticalMoves);
    fixture.componentRef.setInput('moves', MOVES);
    await fixture.whenStable();
  });

  it('affiche une ligne par coup avec le nombre de parties', () => {
    const lignes: NodeListOf<HTMLTableRowElement> =
      fixture.nativeElement.querySelectorAll('tbody tr');
    expect(lignes).toHaveLength(2);
    expect(lignes[0].textContent).toContain('Bc5');
    expect(lignes[0].textContent?.replace(/\s/g, '')).toContain('25000'); // « 25 000 » en français
    // Angular insère des espaces insécables (U+202F, U+00A0) : on les normalise avant de comparer
    expect(lignes[0].textContent?.replace(/\s+/g, ' ')).toContain('35 % / 40 % / 25 %');
  });

  it('émet le coup UCI quand on clique dessus', () => {
    const emis: string[] = [];
    fixture.componentInstance.playMove.subscribe((uci) => emis.push(uci));

    (fixture.nativeElement.querySelectorAll('button.move')[1] as HTMLButtonElement).click();

    expect(emis).toEqual(['g8f6']);
  });
});
