import { describe, expect, it } from 'vitest';
import {
  canChange,
  faDate,
  faIsoDate,
  faNumber,
  formulaParts,
  roleLabel,
  toFaDigits,
  toLatinDigits,
} from './format.js';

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

describe('numbers typed and shown', () => {
  it('reads Persian digits and decimal marks as Latin', () => {
    expect(toLatinDigits('۱٫۵')).toBe('1.5');
    expect(toLatinDigits('٢,٥')).toBe('2.5');
  });

  it('shows at most two decimals with Persian digits', () => {
    expect(faNumber(2.5)).toBe('۲٫۵');
    expect(faNumber('1.000')).toBe('۱');
    expect(faNumber(1 / 3)).toBe('۰٫۳۳');
  });
});

describe('canChange', () => {
  it('lets members and above change data', () => {
    expect(canChange('member')).toBe(true);
    expect(canChange('owner')).toBe(true);
    expect(canChange('viewer')).toBe(false);
  });
});

describe('faIsoDate', () => {
  it('shows an API date in the Jalali calendar', () => {
    expect(faIsoDate('2026-12-19')).toBe(faDate(new Date(2026, 11, 19)));
    expect(faIsoDate(null)).toBe('');
  });
});
