import { Evaluation } from '../../../core/models/analysis';
import { describeScore } from './evaluation-card';

const base: Evaluation = {
  fen: '',
  depth: 15,
  score_cp: null,
  mate_in: null,
  best_move: null,
  best_move_uci: null,
  pv: [],
};

describe('describeScore', () => {
  it('traduit les centipions du point de vue du camp au trait', () => {
    expect(describeScore({ ...base, score_cp: 120 }, 'white')).toBe(
      'Avantage les Blancs : 1,2 pion.',
    );
    expect(describeScore({ ...base, score_cp: -45 }, 'white')).toBe(
      'Avantage les Noirs : 0,5 pion.',
    );
    expect(describeScore({ ...base, score_cp: 40 }, 'black')).toBe(
      'Avantage les Noirs : 0,4 pion.',
    );
  });

  it('considère un petit écart comme équilibré', () => {
    expect(describeScore({ ...base, score_cp: 10 }, 'white')).toBe('Position équilibrée.');
  });

  it('annonce les mats', () => {
    expect(describeScore({ ...base, mate_in: 1 }, 'white')).toBe('Mat en 1 pour les Blancs.');
    expect(describeScore({ ...base, mate_in: -2 }, 'white')).toBe('Mat en 2 pour les Noirs.');
    expect(describeScore({ ...base, mate_in: 0 }, 'black')).toBe('Partie terminée : mat.');
  });
});
