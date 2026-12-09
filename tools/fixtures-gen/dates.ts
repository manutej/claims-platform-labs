// Calendar helpers on ISO dates (YYYY-MM-DD), UTC only.

export const isLeap = (y: number): boolean => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;

export function addDays(iso: string, n: number): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

// ADJ-1: one calendar year; 29 February plus one year is 28 February.
export function addOneYear(iso: string): string {
  const y = Number(iso.slice(0, 4)) + 1;
  const md = iso.slice(5) === "02-29" && !isLeap(y) ? "02-28" : iso.slice(5);
  return `${y}-${md}`;
}

export const daysBetween = (a: string, b: string): number =>
  (Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86_400_000;

// COD-5: birthdays reached on or before the date; a 29 February birthday counts on 1 March in a common year.
export function ageAt(dob: string, dos: string): number {
  const year = Number(dos.slice(0, 4));
  const md = dob.slice(5) === "02-29" && !isLeap(year) ? "03-01" : dob.slice(5);
  return year - Number(dob.slice(0, 4)) - (dos < `${year}-${md}` ? 1 : 0);
}
