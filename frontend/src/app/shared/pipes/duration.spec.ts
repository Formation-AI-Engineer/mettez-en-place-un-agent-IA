import { DurationPipe } from './duration';

describe('DurationPipe', () => {
  const pipe = new DurationPipe();

  it.each([
    [750, '13 min'],
    [1380, '23 min'],
    [3900, '1 h 05'],
    [0, '0 min'],
    [null, '0 min'],
  ])('%s secondes → %s', (seconds, attendu) => {
    expect(pipe.transform(seconds)).toBe(attendu);
  });
});
