// The generator's claim model, its FHIR-shaped output (contracts/claim-input.schema.json), and canonical JSON (G-5).

// `charge` says how the line's amount relates to the provider's one charge per (provider, code, rate class), W3-F-9: unset,
// the amount is repriced to that charge when the claim is added; "set", the amount is kept and becomes that charge; "keep",
// the amount is kept and is no one's charge (a fixed amount for an edge case). It is never written to the output.
export interface Line { code: string; mods: string[]; units: number; cents: number; pos: string; net?: string; charge?: "set" | "keep" }
// `raw` is how the diagnoses are written on the claim when that is not the canonical code (W3-F-3: dotted, lower case).
export interface Claim {
  tag: string; label: string; seq: number; member: string; dob: string; billing: string; rendering: string;
  created: string; dos: string; dx: string[]; lines: Line[]; raw?: string[];
}

export const money = (cents: number): string => `${Math.floor(cents / 100)}.${String(cents % 100).padStart(2, "0")}`;

type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
const coding = (code: string): Json => ({ coding: [{ code }] });

function fhirItem(line: Line, dos: string, sequence: number): Json {
  const item: { [key: string]: Json } = {
    sequence, servicedDate: dos, productOrService: coding(line.code), quantity: { value: line.units },
    net: { value: line.net ?? money(line.cents) }, locationCodeableConcept: coding(line.pos),
  };
  if (line.mods.length > 0) item.modifier = line.mods.map(coding);
  return item;
}

export function toFhir(c: Claim, id: string): Json {
  return {
    resourceType: "Claim", id, created: c.created,
    contained: [{ resourceType: "Patient", identifier: [{ value: c.member }], birthDate: c.dob }],
    provider: { identifier: { value: c.billing } },
    careTeam: [{ provider: { identifier: { value: c.rendering } } }],
    diagnosis: (c.raw ?? c.dx).map((code, i) => ({ sequence: i + 1, diagnosisCodeableConcept: coding(code) })),
    item: c.lines.map((l, i) => fhirItem(l, c.dos, i + 1)),
  };
}

// Keys sorted at every level, no insignificant spaces.
export function canonical(v: unknown): string {
  if (Array.isArray(v)) return `[${v.map(canonical).join(",")}]`;
  if (v !== null && typeof v === "object") {
    const o = v as Record<string, unknown>;
    return `{${Object.keys(o).sort().map((k) => `${JSON.stringify(k)}:${canonical(o[k])}`).join(",")}}`;
  }
  return JSON.stringify(v);
}

export const jsonLines = (rows: unknown[]): string => rows.map((r) => canonical(r) + "\n").join("");
