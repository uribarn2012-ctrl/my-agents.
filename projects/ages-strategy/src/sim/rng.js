// Seeded deterministic RNG (mulberry32). Never use Math.random in src/sim.
// Class with prototype methods (state is the plain `a` field) so two game
// states with the same RNG position are deep-equal.
class Rng {
  constructor(seed) { this.a = seed >>> 0; }
  next() {
    this.a = (this.a + 0x6D2B79F5) >>> 0;
    let t = this.a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  int(min, max) { return min + Math.floor(this.next() * (max - min + 1)); }
  pick(arr) { return arr[Math.floor(this.next() * arr.length)]; }
}

export function makeRng(seed) { return new Rng(seed); }
