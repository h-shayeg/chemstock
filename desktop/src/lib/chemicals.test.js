import { describe, expect, it } from 'vitest';
import {
  HAZARD_CLASSES,
  HAZARD_LABELS,
  daysUntil,
  expiryStatus,
  isBelowReorder,
  isValidCas,
  matchesSearch,
  sortChemicals,
  stockText,
  stockTotals,
  storageGroup,
} from './chemicals.js';

const sulfuric = { id: 1, name: 'اسید سولفوریک', formula: 'H2SO4', cas_number: '7664-93-9' };

describe('storageGroup', () => {
  it('picks one group by priority', () => {
    expect(storageGroup(['flammable', 'organic_acid'])).toBe('flammable');
    expect(storageGroup(['oxidizing_acid'])).toBe('reactive');
    expect(storageGroup(['inorganic_acid'])).toBe('corrosive');
    expect(storageGroup(['halogenated_solvent'])).toBe('health');
    expect(storageGroup([])).toBe('general');
    expect(storageGroup(undefined)).toBe('general');
  });

  it('knows a label for every hazard class', () => {
    expect(HAZARD_CLASSES).not.toContain('unclassified');
    for (const name of HAZARD_CLASSES) expect(HAZARD_LABELS[name]).toBeTruthy();
  });
});

describe('stock', () => {
  const items = [
    { quantity: '1000.000', unit: 'mL' },
    { quantity: '1.5', unit: 'L' },
    { quantity: '500', unit: 'g' },
  ];

  it('adds bottles up by kind and reads them in the best unit', () => {
    expect(stockTotals(items)).toEqual({ mass: 500, volume: 2500, count: 3 });
    expect(stockText(stockTotals(items))).toBe('۲٫۵ لیتر · ۵۰۰ گرم · ۳ بطری');
    expect(stockText(stockTotals([{ quantity: '0.25', unit: 'g' }]))).toBe('۲۵۰ میلی‌گرم · ۱ بطری');
    expect(stockText(stockTotals([]))).toBe('بدون بطری');
  });

  it('compares the stock with the reorder level in any unit', () => {
    const totals = stockTotals(items);
    expect(isBelowReorder({ reorder_level: '3', reorder_unit: 'L' }, totals)).toBe(true);
    expect(isBelowReorder({ reorder_level: '2000', reorder_unit: 'mL' }, totals)).toBe(false);
    expect(isBelowReorder({ reorder_level: null, reorder_unit: null }, totals)).toBeNull();
  });
});

describe('expiry', () => {
  const today = new Date(2026, 11, 19);

  it('counts days to a date', () => {
    expect(daysUntil('2026-12-28', today)).toBe(9);
    expect(daysUntil('2026-12-18', today)).toBe(-1);
    expect(daysUntil(null, today)).toBeNull();
  });

  it('describes a bottle by its days left', () => {
    expect(expiryStatus(-1)).toEqual({ tone: 'expired', label: 'منقضی' });
    expect(expiryStatus(9)).toEqual({ tone: 'soon', label: '۹ روز' });
    expect(expiryStatus(90).tone).toBe('ok');
    expect(expiryStatus(null).tone).toBe('none');
  });
});

describe('matchesSearch', () => {
  it('finds by name, formula with or without subscripts, and CAS', () => {
    expect(matchesSearch(sulfuric, 'سولفوریک')).toBe(true);
    expect(matchesSearch(sulfuric, 'h2so4')).toBe(true);
    expect(matchesSearch(sulfuric, '7664-93')).toBe(true);
    expect(matchesSearch(sulfuric, 'نیتریک')).toBe(false);
    expect(matchesSearch(sulfuric, '  ')).toBe(true);
  });

  it('treats Arabic and Persian letters and spaces alike', () => {
    expect(matchesSearch({ name: 'کلروفرم' }, 'كلروفرم')).toBe(true);
    expect(matchesSearch({ name: 'اسید استیک' }, 'اسیداستیک')).toBe(true);
  });
});

describe('isValidCas', () => {
  it('checks the format and the check digit', () => {
    expect(isValidCas('7664-93-9')).toBe(true);
    expect(isValidCas('7732-18-5')).toBe(true);
    expect(isValidCas('7664-93-8')).toBe(false);
    expect(isValidCas('766493-9')).toBe(false);
    expect(isValidCas('')).toBe(false);
  });
});

describe('sortChemicals', () => {
  const list = [
    { id: 1, name: 'ب', created_at: '2026-01-02T00:00:00' },
    { id: 2, name: 'الف', created_at: '2026-01-03T00:00:00' },
    { id: 3, name: 'پ', created_at: '2026-01-01T00:00:00' },
  ];
  const stock = new Map([
    [1, { totals: { count: 4 }, low: false }],
    [2, { totals: { count: 1 }, low: false }],
    [3, { totals: { count: 2 }, low: true }],
  ]);

  it('orders by name, newest or lowest stock', () => {
    expect(sortChemicals(list, 'name', stock).map((c) => c.id)).toEqual([2, 1, 3]);
    expect(sortChemicals(list, 'newest', stock).map((c) => c.id)).toEqual([2, 1, 3]);
    expect(sortChemicals(list, 'lowest', stock).map((c) => c.id)).toEqual([3, 2, 1]);
  });
});
