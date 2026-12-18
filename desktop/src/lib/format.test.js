import { describe, expect, it } from 'vitest';
import { faDate, formulaParts, roleLabel, toFaDigits } from './format.js';

describe('toFaDigits', () => {
  it('turns Latin digits into Persian digits', () => {
    expect(toFaDigits(1405)).toBe('۱۴۰۵');
    expect(toFaDigits('2.5 L')).toBe('۲.۵ L');
  });

  it('gives an empty string for nothing', () => {
    expect(toFaDigits(null)).toBe('');
  });
});

describe('faDate', () => {
  it('uses the Jalali calendar', () => {
    const text = faDate(new Date(2026, 11, 19, 12));
    expect(text).toContain('آذر');
    expect(text).toContain('۱۴۰۵');
  });
});

describe('formulaParts', () => {
  const subs = (formula) =>
    formulaParts(formula)
      .filter((part) => part.sub)
      .map((part) => part.text);

  it('marks atom counts as subscripts', () => {
    expect(subs('H2SO4')).toEqual(['2', '4']);
  });

  it('keeps a hydrate coefficient full size', () => {
    expect(subs('CuSO4·5H2O')).toEqual(['4', '2']);
  });

  it('keeps the text unchanged', () => {
    const joined = formulaParts('CuSO4·5H2O')
      .map((part) => part.text)
      .join('');
    expect(joined).toBe('CuSO4·5H2O');
  });

  it('handles a formula without numbers', () => {
    expect(subs('NaCl')).toEqual([]);
  });
});

describe('roleLabel', () => {
  it('names each role in Persian', () => {
    expect(roleLabel('owner')).toBe('مالک سامانه');
    expect(roleLabel('viewer')).toBe('بیننده');
  });
});
