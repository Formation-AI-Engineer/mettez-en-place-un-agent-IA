/** Positions de démonstration (voir docs/EXEMPLES_API.md) : chaque chemin du graphe est représenté. */
export interface DemoPosition {
  label: string;
  fen: string;
}

export const START_FEN = 'rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1';

export const DEMO_POSITIONS: readonly DemoPosition[] = [
  { label: 'Position de départ', fen: START_FEN },
  { label: 'Après 1. e4', fen: 'rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1' },
  {
    label: 'Sicilienne : 1. e4 c5',
    fen: 'rnbqkbnr/pp1ppppp/8/2p5/4P3/8/PPPP1PPP/RNBQKBNR w KQkq c6 0 2',
  },
  {
    label: 'Italienne : 1. e4 e5 2. Cf3 Cc6 3. Fc4',
    fen: 'r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3',
  },
  {
    label: 'Espagnole : 3. Fb5 a6',
    fen: 'r1bqkbnr/1ppp1ppp/p1n5/1B2p3/4P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 0 4',
  },
  {
    label: 'Gambit dame : 1. d4 d5 2. c4',
    fen: 'rnbqkbnr/ppp1pppp/8/3p4/2PP4/8/PP2PPPP/RNBQKBNR b KQkq c3 0 2',
  },
  {
    label: 'Petrov : 1. e4 e5 2. Cf3 Cf6',
    fen: 'rnbqkb1r/pppp1ppp/5n2/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3',
  },
  {
    label: 'Piège : gambit Blackburne-Kostić 3...Cd4',
    fen: 'r1bqkbnr/pppp1ppp/8/4p3/2BnP3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4',
  },
  {
    label: 'Hors théorie : 1. h4 a5 2. h5',
    fen: 'rnbqkbnr/1ppppppp/8/p6P/8/8/PPPPPPP1/RNBQKBNR b KQkq - 0 2',
  },
  {
    label: 'Mat du berger (partie finie)',
    fen: 'r1bqkb1r/pppp1Qpp/2n2n2/4p3/2B1P3/8/PPPP1PPP/RNB1K1NR b KQkq - 0 4',
  },
];
