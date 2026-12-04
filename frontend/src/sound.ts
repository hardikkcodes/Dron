/**
 * Board sounds in the style of Lichess's "standard" set — a crisp wooden tap for moves, a sharper
 * double-knock for captures — synthesized with WebAudio, so there are no audio files to download.
 * Mute is remembered per device.
 */

let ctx: AudioContext | null = null;
let noiseBuf: AudioBuffer | null = null;
const KEY = "ct.sound";

export function soundOn(): boolean {
  try {
    return localStorage.getItem(KEY) !== "off";
  } catch {
    return true;
  }
}

export function setSound(on: boolean): void {
  try {
    localStorage.setItem(KEY, on ? "on" : "off");
  } catch {
    /* ignore */
  }
}

function audio(): AudioContext | null {
  if (!soundOn()) return null;
  try {
    ctx = ctx ?? new AudioContext();
    if (ctx.state === "suspended") void ctx.resume();
    if (!noiseBuf) {
      noiseBuf = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 0.12), ctx.sampleRate);
      const d = noiseBuf.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    return ctx;
  } catch {
    return null;
  }
}

/**
 * One wooden tap: a very short, bright transient (the piece touching the board) plus a quick
 * hollow resonance (the wood) and a faint low body. Lichess's move sound is ~40 ms and dry.
 */
function tap(a: AudioContext, at: number, opts: { gain: number; wood: number; bright: number; decay: number }): void {
  const out = a.createGain();
  out.gain.value = opts.gain;
  out.connect(a.destination);

  // Click: filtered noise, extremely fast decay.
  const n = a.createBufferSource();
  n.buffer = noiseBuf;
  const hp = a.createBiquadFilter();
  hp.type = "highpass";
  hp.frequency.value = 700;
  const pk = a.createBiquadFilter();
  pk.type = "peaking";
  pk.frequency.value = opts.bright;
  pk.Q.value = 1.2;
  pk.gain.value = 9;
  const ng = a.createGain();
  ng.gain.setValueAtTime(0.0001, at);
  ng.gain.exponentialRampToValueAtTime(1, at + 0.002);
  ng.gain.exponentialRampToValueAtTime(0.0001, at + opts.decay);
  n.connect(hp).connect(pk).connect(ng).connect(out);
  n.start(at);
  n.stop(at + opts.decay + 0.02);

  // Wood: a short damped tone that drops slightly in pitch.
  const o = a.createOscillator();
  o.type = "triangle";
  o.frequency.setValueAtTime(opts.wood, at);
  o.frequency.exponentialRampToValueAtTime(opts.wood * 0.8, at + opts.decay);
  const og = a.createGain();
  og.gain.setValueAtTime(0.0001, at);
  og.gain.exponentialRampToValueAtTime(0.55, at + 0.003);
  og.gain.exponentialRampToValueAtTime(0.0001, at + opts.decay * 1.3);
  o.connect(og).connect(out);
  o.start(at);
  o.stop(at + opts.decay * 1.4);

  // Body: faint low thump.
  const b = a.createOscillator();
  b.type = "sine";
  b.frequency.setValueAtTime(150, at);
  b.frequency.exponentialRampToValueAtTime(90, at + 0.05);
  const bg = a.createGain();
  bg.gain.setValueAtTime(0.0001, at);
  bg.gain.exponentialRampToValueAtTime(0.35, at + 0.004);
  bg.gain.exponentialRampToValueAtTime(0.0001, at + 0.06);
  b.connect(bg).connect(out);
  b.start(at);
  b.stop(at + 0.07);
}

function bell(freqs: number[], gap = 0.09, gain = 0.16): void {
  const a = audio();
  if (!a) return;
  freqs.forEach((f, i) => {
    const t = a.currentTime + i * gap;
    for (const [mult, g] of [[1, 1], [2.01, 0.35], [3.02, 0.12]] as const) {
      const o = a.createOscillator();
      o.type = "sine";
      o.frequency.value = f * mult;
      const gn = a.createGain();
      gn.gain.setValueAtTime(0.0001, t);
      gn.gain.exponentialRampToValueAtTime(gain * g, t + 0.01);
      gn.gain.exponentialRampToValueAtTime(0.0001, t + 0.6);
      o.connect(gn).connect(a.destination);
      o.start(t);
      o.stop(t + 0.65);
    }
  });
}

export const sounds = {
  move: () => {
    const a = audio();
    if (a) tap(a, a.currentTime, { gain: 0.55, wood: 820, bright: 2400, decay: 0.045 });
  },
  capture: () => {
    const a = audio();
    if (!a) return;
    // Two pieces: the capturing piece lands, the captured one is knocked — sharper and louder.
    tap(a, a.currentTime, { gain: 0.75, wood: 640, bright: 3200, decay: 0.05 });
    tap(a, a.currentTime + 0.028, { gain: 0.4, wood: 980, bright: 3600, decay: 0.035 });
  },
  check: () => {
    sounds.move();
    bell([1046], 0, 0.06);
  },
  correct: () => bell([784, 1046], 0.08, 0.12),
  wrong: () => bell([392, 330], 0.11, 0.1),
  end: () => bell([523, 659, 784], 0.1, 0.12),
};

/** Pick the right sound for a SAN move. */
export function playMoveSound(san: string | null | undefined): void {
  if (!san) return sounds.move();
  if (san.includes("#")) return sounds.end();
  if (san.includes("+")) return sounds.check();
  if (san.includes("x")) return sounds.capture();
  return sounds.move();
}
