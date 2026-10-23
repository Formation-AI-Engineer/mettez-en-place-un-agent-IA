import { toBoardCoords } from './chess-board';

describe('toBoardCoords', () => {
  it('laisse un coup simple inchangé', () => {
    expect(toBoardCoords('e2e4')).toBe('e2e4');
  });

  it('traduit la promotion UCI en indice de la librairie', () => {
    expect(toBoardCoords('e7e8q')).toBe('e7e81');
    expect(toBoardCoords('a2a1N')).toBe('a2a14');
  });
});
