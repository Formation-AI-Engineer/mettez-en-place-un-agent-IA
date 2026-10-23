import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AnalyzeResponse } from '../../../core/models/analysis';
import { CoachCard } from './coach-card';

const RESULT = {
  trait: 'black',
  numero_coup: 3,
  partie_terminee: false,
  ouverture: { eco: 'C50', name: 'Italian Game' },
  en_theorie: true,
  explication: 'Les Noirs développent le fou en c5.',
  explication_source: 'llm',
} as AnalyzeResponse;

describe('CoachCard', () => {
  let fixture: ComponentFixture<CoachCard>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({ imports: [CoachCard] }).compileComponents();
    fixture = TestBed.createComponent(CoachCard);
  });

  it("invite à jouer tant qu'il n'y a pas de résultat", async () => {
    await fixture.whenStable();
    expect(fixture.nativeElement.textContent).toContain('Bienvenue');
  });

  it("affiche l'ouverture, le trait et l'explication", async () => {
    fixture.componentRef.setInput('result', RESULT);
    fixture.componentRef.setInput('status', 'ready');
    await fixture.whenStable();
    const texte = fixture.nativeElement.textContent;
    expect(texte).toContain('Italian Game');
    expect(texte).toContain('Trait aux Noirs · coup n° 3 · ECO C50');
    expect(texte).toContain('Les Noirs développent le fou en c5.');
    expect(texte).not.toContain('Texte de secours');
  });

  it('signale le texte de secours quand le LLM n’a pas répondu', async () => {
    fixture.componentRef.setInput('result', { ...RESULT, explication_source: 'modele' });
    await fixture.whenStable();
    expect(fixture.nativeElement.textContent).toContain('Texte de secours');
  });

  it("montre l'erreur et l'état de chargement", async () => {
    fixture.componentRef.setInput('status', 'loading');
    fixture.componentRef.setInput('error', 'API injoignable');
    await fixture.whenStable();
    expect(fixture.nativeElement.textContent).toContain('Analyse en cours');
    expect(fixture.nativeElement.querySelector('[role=alert]').textContent).toContain(
      'API injoignable',
    );
  });
});
