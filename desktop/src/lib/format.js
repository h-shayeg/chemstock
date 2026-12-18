const FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹';

/** Latin digits to Persian digits: 12.5 -> "۱۲.۵". */
export function toFaDigits(value) {
  return String(value ?? '').replace(/\d/g, (digit) => FA_DIGITS[digit]);
}

/** A date in the Jalali calendar with Persian month names: "۲۸ آذر ۱۴۰۵". */
export function faDate(date) {
  return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date);
}

/**
 * Split a formula so that atom counts can be shown as subscripts.
 * "H2SO4" -> H, 2(sub), SO, 4(sub). A number at the start or after "·"
 * is a coefficient and stays full size: "CuSO4·5H2O".
 */
export function formulaParts(formula) {
  const parts = [];
  for (const [text] of String(formula ?? '').matchAll(/\d+|\D+/g)) {
    const isNumber = /^\d/.test(text);
    const previous = parts.at(-1)?.text ?? '';
    const isCoefficient = isNumber && (parts.length === 0 || /[·*.]\s*$/.test(previous));
    parts.push({ text, sub: isNumber && !isCoefficient });
  }
  return parts;
}

const ROLES = {
  viewer: 'بیننده',
  member: 'عضو انبار',
  admin: 'مدیر',
  owner: 'مالک سامانه',
};

export function roleLabel(role) {
  return ROLES[role] ?? role ?? '';
}
