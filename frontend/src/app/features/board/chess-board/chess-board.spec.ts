import { TestBed } from '@angular/core/testing';

import { DEMO_POSITIONS, START_FEN } from '../../../core/demo-positions';
import { ChessBoard, toBoardCoords } from './chess-board';

describe('toBoardCoords', () => {
  it('laisse un coup simple inchangé', () => {
    expect(toBoardCoords('e2e4')).toBe('e2e4');
  });

  it('traduit la promotion UCI en indice de la librairie', () => {
    expect(toBoardCoords('e7e8q')).toBe('e7e81');
    expect(toBoardCoords('a2a1N')).toBe('a2a14');
  });
});

/** Placement des pièces, trait et roques : les compteurs de la FEN ne nous intéressent pas ici. */
const essentiel = (fen: string) => fen.split(' ').slice(0, 3).join(' ');

/** FEN attendues pour chaque position de démo (mêmes positions que docs/EXEMPLES_API.md). */
const FEN_ATTENDUES: Record<string, string> = {
  'Position de départ': START_FEN,
  'Après 1. e4': 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq',
  'Sicilienne : 1. e4 c5': 'rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq',
  'Italienne : 1. e4 e5 2. Cf3 Cc6 3. Fc4':
    'r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq',
  'Espagnole : 3. Fb5 a6': 'r1bqkbnr/1ppp1ppp/p1n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq',
  'Gambit dame : 1. d4 d5 2. c4': 'rnbqkbnr/ppp1pppp/8/3p4/2PP4/8/PP2PPPP/RNBQKBNR b KQkq',
  'Petrov : 1. e4 e5 2. Cf3 Cf6': 'rnbqkb1r/pppp1ppp/5n2/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq',
  'Piège : gambit Blackburne-Kostić 3...Cd4':
    'r1bqkbnr/pppp1ppp/8/4p3/2BnP3/5N2/PPPP1PPP/RNBQK2R w KQkq',
  'Hors théorie : 1. h4 a5 2. h5': 'rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq',
  'Mat du berger (partie finie)': 'r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq',
};

describe('ChessBoard', () => {
  let board: ChessBoard;
  let emises: string[];

  beforeEach(() => {
    const fixture = TestBed.createComponent(ChessBoard);
    fixture.detectChanges();
    board = fixture.componentInstance;
    emises = [];
    board.fenChange.subscribe((fen) => emises.push(fen));
  });

  const derniere = () => essentiel(emises.at(-1)!);

  for (const demo of DEMO_POSITIONS) {
    it(`rejoue la position de démo « ${demo.label} »`, () => {
      board.loadPgn(demo.pgn);
      expect(derniere()).toBe(essentiel(FEN_ATTENDUES[demo.label]));
    });
  }

  it('reconstruit l’historique : Annuler remonte l’ouverture coup par coup', () => {
    board.loadPgn('1. e4 e5 2. Nf3 Nc6 3. Bc4');
    board.undo();
    expect(derniere()).toBe('r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq');
    board.undo();
    expect(derniere()).toBe('rnbqkbnr/pppp1ppp/8/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R b KQkq');
  });

  it('efface la partie précédente : Annuler ne la fait pas réapparaître', () => {
    board.playMove('d2d4');
    board.playMove('d7d5');
    board.loadPgn('1. e4');
    board.undo();
    expect(derniere()).toBe(essentiel(START_FEN));
  });

  it('garde les Noirs en bas après un chargement ou une nouvelle partie', () => {
    board.reverse();
    board.loadPgn('1. e4 c5');
    expect(board.flipped()).toBe(true);
    expect(derniere()).toBe(essentiel(FEN_ATTENDUES['Sicilienne : 1. e4 c5']));
    board.reset();
    expect(board.flipped()).toBe(true);
  });
});
