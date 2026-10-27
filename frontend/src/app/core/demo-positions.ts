/**
 * Positions de démonstration (voir docs/EXEMPLES_API.md) : chaque chemin du graphe est représenté.
 *
 * Chaque position est donnée par la suite de coups qui y mène, au format PGN (notation anglaise :
 * N cavalier, B fou, R tour, Q dame, K roi). L'échiquier rejoue ces coups un par un : « Annuler »
 * remonte donc l'ouverture coup par coup, ce qu'une FEN seule ne permettrait pas.
 */
export interface DemoPosition {
  label: string;
  pgn: string;
}

export const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

export const DEMO_POSITIONS: readonly DemoPosition[] = [
  { label: 'Position de départ', pgn: '' },
  { label: 'Après 1. e4', pgn: '1. e4' },
  { label: 'Sicilienne : 1. e4 c5', pgn: '1. e4 c5' },
  { label: 'Italienne : 1. e4 e5 2. Cf3 Cc6 3. Fc4', pgn: '1. e4 e5 2. Nf3 Nc6 3. Bc4' },
  { label: 'Espagnole : 3. Fb5 a6', pgn: '1. e4 e5 2. Nf3 Nc6 3. Bb5 a6' },
  { label: 'Gambit dame : 1. d4 d5 2. c4', pgn: '1. d4 d5 2. c4' },
  { label: 'Petrov : 1. e4 e5 2. Cf3 Cf6', pgn: '1. e4 e5 2. Nf3 Nf6' },
  { label: 'Piège : gambit Blackburne-Kostić 3...Cd4', pgn: '1. e4 e5 2. Nf3 Nc6 3. Bc4 Nd4' },
  { label: 'Hors théorie : 1. h4 a5 2. h5', pgn: '1. h4 a5 2. h5' },
  { label: 'Mat du berger (partie finie)', pgn: '1. e4 e5 2. Bc4 Nc6 3. Qh5 Nf6 4. Qxf7#' },
];
