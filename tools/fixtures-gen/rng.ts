// Seeded randomness for the fixture generator: mulberry32 plus a "deck" that deals every item before repeating one.
// No clock and no Math.random: the same seed gives the same bytes.

export class Rng {
  private state: number;

  constructor(seed: number) {
    this.state = seed >>> 0;
  }

  next(): number {
    this.state = (this.state + 0x6d2b79f5) >>> 0;
    let t = this.state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  int(lo: number, hi: number): number {
    return lo + Math.floor(this.next() * (hi - lo + 1));
  }

  chance(p: number): boolean {
    return this.next() < p;
  }

  pick<T>(items: readonly T[]): T {
    const item = items[this.int(0, items.length - 1)];
    if (item === undefined) throw new Error("pick from an empty list");
    return item;
  }

  shuffle<T>(items: readonly T[]): T[] {
    const out = [...items];
    for (let i = out.length - 1; i > 0; i--) {
      const j = this.int(0, i);
      [out[i], out[j]] = [out[j]!, out[i]!];
    }
    return out;
  }
}

// Deals items in shuffled rounds, so over enough draws every item appears. A draw may refuse items (accept), which
// stay in the queue for the next draw.
export class Deck<T> {
  private queue: T[];

  constructor(private readonly items: readonly T[], private readonly rng: Rng) {
    this.queue = rng.shuffle(items);
  }

  draw(accept: (item: T) => boolean = () => true): T {
    for (let round = 0; round < 2; round++) {
      const i = this.queue.findIndex(accept);
      if (i >= 0) return this.queue.splice(i, 1)[0]!;
      this.queue.push(...this.rng.shuffle(this.items));
    }
    throw new Error("deck: no acceptable item");
  }
}
