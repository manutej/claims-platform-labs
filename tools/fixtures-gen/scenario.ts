// Reads the scenario table (data/plan/scenarios.csv, DATA.md section 9) as questions the generator asks: what may this
// member have on this procedure, and at which place of service. A clean claim line is only ever one this table allows.
import type { ScenarioRow } from "./tables";

export class Scenarios {
  readonly codes: string[];
  private readonly by = new Map<string, ScenarioRow[]>();

  constructor(rows: readonly ScenarioRow[]) {
    for (const r of rows) this.by.set(r.code, [...(this.by.get(r.code) ?? []), r]);
    this.codes = [...this.by.keys()].sort();
  }

  // Rows of a procedure that fit the member's age (whole years) and sex.
  rowsFor(code: string, age: number, sex: string): ScenarioRow[] {
    return (this.by.get(code) ?? []).filter((r) => r.min <= age && age <= r.max && (r.sex === "any" || r.sex === sex));
  }

  // Diagnoses the procedure may carry first, in table order, without repeats.
  dxOptions(code: string, age: number, sex: string): string[] {
    return [...new Set(this.rowsFor(code, age, sex).flatMap((r) => r.dx))];
  }

  // Places of service the table allows for the procedure with that first diagnosis.
  posOptions(code: string, dx: string, age: number, sex: string): string[] {
    return [...new Set(this.rowsFor(code, age, sex).filter((r) => r.dx.includes(dx)).flatMap((r) => r.pos))];
  }

  allows(code: string, dx: string, age: number, sex: string, pos: string): boolean {
    return this.posOptions(code, dx, age, sex).includes(pos);
  }

  // First diagnoses that every one of the codes allows for this member.
  commonDx(codes: readonly string[], age: number, sex: string): string[] {
    const [head, ...rest] = codes.map((c) => this.dxOptions(c, age, sex));
    return (head ?? []).filter((d) => rest.every((o) => o.includes(d)));
  }
}
