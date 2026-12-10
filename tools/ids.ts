// Fictional identifier generators (DATA.md section 5; law G-3). Build-side only; never ships to learners.
//
// NPI: the real check digit is Luhn mod 10 over the nine-digit stem plus the constant 24 (the 80840 prefix).
// The lab's fictional profile adds the constant 27 instead. The two digits always differ by 3 modulo 10,
// so an identifier valid here is never valid as a real NPI, for every stem.

const REAL_NPI_CONSTANT = 24;
const FICTIONAL_NPI_CONSTANT = 27;
const STEM_LEAD = "19"; // stems start with 1 so the format looks issued and INT-1's leading-digit rule is exercised
const STEM_MAX = 10_000_000; // n runs 1 to 9,999,999: "19" plus seven digits is a nine-digit stem

// Luhn sum of a nine-digit stem, doubling from the rightmost stem digit (the check digit would sit to its right).
function stemSum(stem: string): number {
  if (!/^[0-9]{9}$/.test(stem)) throw new Error(`stem must be nine digits: ${stem}`);
  let sum = 0;
  [...stem].reverse().forEach((ch, i) => {
    let d = Number(ch);
    if (i % 2 === 0) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    sum += d;
  });
  return sum;
}

function checkDigit(stem: string, constant: number): number {
  return (10 - ((stemSum(stem) + constant) % 10)) % 10;
}

export function realNpiCheckDigit(stem: string): number {
  return checkDigit(stem, REAL_NPI_CONSTANT);
}

export function fictionalCheckDigit(stem: string): number {
  return checkDigit(stem, FICTIONAL_NPI_CONSTANT);
}

function requireInRange(label: string, n: number, max: number): void {
  if (!Number.isInteger(n) || n < 1 || n >= max) throw new Error(`${label}: ${n} is outside 1..${max - 1}`);
}

export function fictionalNpi(n: number): string {
  requireInRange("fictionalNpi", n, STEM_MAX);
  const stem = STEM_LEAD + String(n).padStart(7, "0");
  return stem + fictionalCheckDigit(stem);
}

export function memberId(n: number): string {
  requireInRange("memberId", n, 1_000_000_000);
  return "ZZM" + String(n).padStart(9, "0");
}

export function claimId(year: number, n: number): string {
  requireInRange("claimId", n, 1_000_000);
  return `CLM-${year}-${String(n).padStart(6, "0")}`;
}

export function appealId(year: number, n: number): string {
  requireInRange("appealId", n, 10_000);
  return `APL-${year}-${String(n).padStart(4, "0")}`;
}
