// Tests for tools/ids.ts (cell 1.3, law G-3). Build-side only; never ships to learners.
// Oracle: DATA.md section 5 worked values, and an independent Luhn over the 80840 prefix written here.

import { describe, expect, test } from "bun:test";
import { appealId, claimId, fictionalCheckDigit, fictionalNpi, memberId, realNpiCheckDigit } from "./ids";

// Independent oracle: the real NPI check is Luhn over "80840" + the ten digits.
function realNpiIsValid(npi: string): boolean {
  let sum = 0;
  [...("80840" + npi)].reverse().forEach((ch, i) => {
    let d = Number(ch);
    if (i % 2 === 1) {
      d *= 2;
      if (d > 9) d -= 9;
    }
    sum += d;
  });
  return sum % 10 === 0;
}

describe("fictionalNpi", () => {
  test("DATA.md section 5 worked values", () => {
    expect(fictionalNpi(1)).toBe("1900000010");
    expect(fictionalNpi(2)).toBe("1900000028");
    expect(fictionalNpi(3)).toBe("1900000036");
  });

  test("real check digits of the worked stems are 3, 1, 9 (DATA.md section 5)", () => {
    expect(realNpiCheckDigit("190000001")).toBe(3);
    expect(realNpiCheckDigit("190000002")).toBe(1);
    expect(realNpiCheckDigit("190000003")).toBe(9);
  });

  test("never valid as a real NPI, for 100000 consecutive stems", () => {
    for (let n = 1; n <= 100000; n++) {
      const npi = fictionalNpi(n);
      expect(npi).toMatch(/^[12][0-9]{9}$/);
      expect(realNpiIsValid(npi)).toBe(false);
    }
  });

  test("fictional and real check digits differ by 3 modulo 10 for every stem shape", () => {
    for (let n = 0; n < 1000; n++) {
      const stem = String(100000000 + n * 7919).slice(0, 9);
      expect((fictionalCheckDigit(stem) - realNpiCheckDigit(stem) + 10) % 10).toBe(7);
    }
  });

  test("rejects n outside the stem range", () => {
    expect(() => fictionalNpi(0)).toThrow();
    expect(() => fictionalNpi(1.5)).toThrow();
    expect(() => fictionalNpi(10000000)).toThrow();
  });
});

describe("memberId, claimId, appealId", () => {
  test("member id is ZZM plus nine digits", () => {
    expect(memberId(42)).toBe("ZZM000000042");
    expect(memberId(1)).toMatch(/^ZZM[0-9]{9}$/);
    expect(() => memberId(0)).toThrow();
    expect(() => memberId(1_000_000_000)).toThrow();
  });
  test("claim and appeal ids are sequential and padded", () => {
    expect(claimId(2026, 1)).toBe("CLM-2026-000001");
    expect(appealId(2027, 1)).toBe("APL-2027-0001");
    expect(() => claimId(2026, 0)).toThrow();
    expect(() => appealId(2027, 10000)).toThrow();
  });
});
