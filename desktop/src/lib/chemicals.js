// What the screens need to know about chemicals: hazard classes, storage
// groups, stock in bottles, expiry, search and order.
import { faNumber, formulaParts } from './format.js';

/** The API's hazard classes (src/chemstock/compatibility.py), in Persian. */
export const HAZARD_LABELS = {
  flammable: 'اشتعال‌پذیر',
  oxidizer: 'اکسنده',
  oxidizing_acid: 'اسید اکسنده',
  inorganic_acid: 'اسید معدنی',
  organic_acid: 'اسید آلی',
  inorganic_base: 'باز معدنی',
  organic_base: 'باز آلی',
  active_metal: 'فلز فعال',
  acid_gas_generator: 'مولد گاز اسیدی',
  water_reactive: 'واکنش‌پذیر با آب',
  halogenated_solvent: 'حلال هالوژنه',
  isolate: 'نگهداری جداگانه',
  unclassified: 'بدون گروه',
};

/** GHS pictograms by code (PubChem gives the codes). */
export const GHS_LABELS = {
  GHS01: 'منفجره',
  GHS02: 'اشتعال‌پذیر',
  GHS03: 'اکسنده',
  GHS04: 'گاز تحت فشار',
  GHS05: 'خورنده',
  GHS06: 'سمی',
  GHS07: 'زیان‌آور',
  GHS08: 'خطر سلامتی',
  GHS09: 'خطر محیط زیست',
};

/** The classes a person can pick ("unclassified" means none picked). */
export const HAZARD_CLASSES = Object.keys(HAZARD_LABELS).filter((key) => key !== 'unclassified');

/**
 * Storage groups: the colour code of chemical stores (red flammable, yellow
 * oxidizing or reactive, white corrosive, blue health hazard, green general).
 * The CSS classes store-<group> in base.css draw them.
 */
export const STORAGE_GROUPS = {
  flammable: 'اشتعال‌پذیر',
  reactive: 'اکسنده و واکنش‌پذیر',
  corrosive: 'خورنده',
  health: 'خطر سلامتی',
  general: 'عمومی',
};

const GROUP_OF_CLASS = {
  flammable: 'flammable',
  oxidizer: 'reactive',
  oxidizing_acid: 'reactive',
  active_metal: 'reactive',
  water_reactive: 'reactive',
  inorganic_acid: 'corrosive',
  organic_acid: 'corrosive',
  inorganic_base: 'corrosive',
  organic_base: 'corrosive',
  acid_gas_generator: 'health',
  halogenated_solvent: 'health',
  isolate: 'health',
};
const GROUP_PRIORITY = Object.keys(STORAGE_GROUPS);

/** The one group a chemical is stored with: the first that applies, in order. */
export function storageGroup(hazardClasses) {
  const groups = new Set((hazardClasses ?? []).map((name) => GROUP_OF_CLASS[name]));
  return GROUP_PRIORITY.find((group) => groups.has(group)) ?? 'general';
}

// Units of the API (schemas.Unit), by kind, in grams or millilitres.
const UNITS = {
  mg: ['mass', 0.001],
  g: ['mass', 1],
  kg: ['mass', 1000],
  mL: ['volume', 1],
  L: ['volume', 1000],
};

export const UNIT_LABELS = {
  L: 'لیتر',
  mL: 'میلی‌لیتر',
  kg: 'کیلوگرم',
  g: 'گرم',
  mg: 'میلی‌گرم',
};

/** Bottles added up: {mass (g), volume (mL), count}. */
export function stockTotals(items) {
  const totals = { mass: 0, volume: 0, count: 0 };
  for (const item of items ?? []) {
    const [kind, factor] = UNITS[item.unit] ?? [];
    if (kind) totals[kind] += Number(item.quantity) * factor;
    totals.count += 1;
  }
  return totals;
}

/** A total in the unit easiest to read: 2500 mL -> "۲٫۵ لیتر". */
export function formatAmount(value, kind) {
  const [big, base, small] = kind === 'mass' ? ['kg', 'g', 'mg'] : ['L', 'mL', null];
  if (value >= 1000) return `${faNumber(value / 1000)} ${UNIT_LABELS[big]}`;
  if (small && value > 0 && value < 1) return `${faNumber(value * 1000)} ${UNIT_LABELS[small]}`;
  return `${faNumber(value)} ${UNIT_LABELS[base]}`;
}

/** One line for a tile: "۲٫۵ لیتر · ۳ بطری". */
export function stockText(totals) {
  if (!totals?.count) return 'بدون بطری';
  const amounts = [];
  if (totals.volume) amounts.push(formatAmount(totals.volume, 'volume'));
  if (totals.mass) amounts.push(formatAmount(totals.mass, 'mass'));
  return [...amounts, `${faNumber(totals.count)} بطری`].join(' · ');
}

/** A quantity of one bottle: "۵۰۰ میلی‌لیتر". */
export function quantityText(quantity, unit) {
  return `${faNumber(quantity)} ${UNIT_LABELS[unit] ?? unit}`;
}

/** Whether the stock is below the reorder level (null: no level set). */
export function isBelowReorder(chemical, totals) {
  if (chemical.reorder_level == null || !chemical.reorder_unit) return null;
  const [kind, factor] = UNITS[chemical.reorder_unit] ?? [];
  if (!kind) return null;
  return totals[kind] < Number(chemical.reorder_level) * factor;
}

/** Days from today to a "YYYY-MM-DD" date; negative when it has passed. */
export function daysUntil(isoDate, today = new Date()) {
  if (!isoDate) return null;
  const [year, month, day] = isoDate.split('-').map(Number);
  const target = Date.UTC(year, month - 1, day);
  const now = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((target - now) / 86_400_000);
}

/** How a bottle's expiry looks: {tone, label}; tone is expired, soon, ok or none. */
export function expiryStatus(days, soonDays = 30) {
  if (days == null) return { tone: 'none', label: 'بدون تاریخ' };
  if (days < 0) return { tone: 'expired', label: 'منقضی' };
  if (days <= soonDays) return { tone: 'soon', label: `${faNumber(days)} روز` };
  return { tone: 'ok', label: 'خوب' };
}

/** Lower case, Persian letters unified, no spaces: what search compares. */
export function searchKey(text) {
  return String(text ?? '')
    .toLowerCase()
    .replace(/ي/g, 'ی')
    .replace(/ك/g, 'ک')
    .replace(/[\s\u200c\u200f]/g, '');
}

/** Name, formula (with or without subscripts) or CAS number contains the query. */
export function matchesSearch(chemical, query) {
  const key = searchKey(query);
  if (!key) return true;
  const formula = formulaParts(chemical.formula)
    .map((part) => part.text)
    .join('');
  return [chemical.name, formula, chemical.cas_number].some((field) =>
    searchKey(field).includes(key),
  );
}

/** The CAS check digit (same rule as the API's chemistry.is_valid_cas). */
export function isValidCas(cas) {
  const match = /^(\d{2,7})-(\d{2})-(\d)$/.exec(String(cas ?? '').trim());
  if (!match) return false;
  const digits = (match[1] + match[2]).split('').reverse();
  const sum = digits.reduce((total, digit, index) => total + Number(digit) * (index + 1), 0);
  return sum % 10 === Number(match[3]);
}

const BY_NAME = (a, b) => a.name.localeCompare(b.name, 'fa');

/**
 * Order for the list: "name", "newest", or "lowest" (low stock first, then
 * fewest bottles). stock: Map of chemical id -> {totals, low}.
 */
export function sortChemicals(chemicals, order, stock) {
  const list = [...chemicals];
  if (order === 'newest') return list.sort((a, b) => b.created_at.localeCompare(a.created_at));
  if (order === 'lowest') {
    const rank = (chemical) => {
      const entry = stock.get(chemical.id);
      return [entry?.low ? 0 : 1, entry?.totals.count ?? 0];
    };
    return list.sort((a, b) => {
      const [lowA, countA] = rank(a);
      const [lowB, countB] = rank(b);
      return lowA - lowB || countA - countB || BY_NAME(a, b);
    });
  }
  return list.sort(BY_NAME);
}
