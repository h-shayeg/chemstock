const FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹';

/** Latin digits to Persian digits: 12.5 -> "۱۲.۵". */
export function toFaDigits(value) {
  return String(value ?? '').replace(/\d/g, (digit) => FA_DIGITS[digit]);
}

/** Persian or Arabic digits typed by the user back to Latin: "۱٫۵" -> "1.5". */
export function toLatinDigits(value) {
  return String(value ?? '')
    .replace(/[۰-۹]/g, (digit) => String(digit.charCodeAt(0) - 0x06f0))
    .replace(/[٠-٩]/g, (digit) => String(digit.charCodeAt(0) - 0x0660))
    .replace(/[٫,]/g, '.');
}

/** A number for reading: at most two decimals, Persian digits and "٫": 2.5 -> "۲٫۵". */
export function faNumber(value) {
  const rounded = Math.round(Number(value) * 100) / 100;
  return toFaDigits(String(rounded)).replace('.', '٫');
}

/** A date in the Jalali calendar with Persian month names: "۲۸ آذر ۱۴۰۵". */
export function faDate(date) {
  return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(date);
}

/** A "YYYY-MM-DD" date from the API, in the Jalali calendar. */
export function faIsoDate(isoDate) {
  if (!isoDate) return '';
  const [year, month, day] = isoDate.split('-').map(Number);
  return faDate(new Date(year, month - 1, day));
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

/** The API lets "member" and above change data; "viewer" only reads. */
export function canChange(role) {
  return ['member', 'admin', 'owner'].includes(role);
}
