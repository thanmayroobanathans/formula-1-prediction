/**
 * Engine audio. Silent until ignite() is called from a user gesture; mute is remembered.
 * Each era has its own character:
 *   1984  1.5 L turbo four: turbo whistle, wastegate chatter on every lift, downshift crackle
 *   1998  3.0 L V10: no turbo, 17,000 rpm scream (bright upper harmonics), sharp crackle
 *   2026  1.6 L V6 turbo-hybrid: muted whistle, MGU-K electric whine, softer crackle
 * If public/audio/engine-<era>.ogg exists (and assets.json says so) the recording is played
 * granularly instead of the synth, grain rate following the same RPM curve. A stereo panner
 * lets the scene move the sound as the camera orbits.
 */
import { optionalAsset } from "./assets";

const MUTE_KEY = "pitwall-muted";
export const REV_SECONDS = 4.2;
const IDLE = 1600;
const REDLINE = 10500;

/** RPM timeline for the rev sequence: launch, three upshifts with dips, lift, idle. */
export function rpmAt(t: number): number {
  if (t < 0 || t > REV_SECONDS) return IDLE;
  // [time, rpm] control points; linear in between
  const pts: [number, number][] = [
    [0, IDLE], [0.25, 3400], [0.9, 9400], [1.0, 7600], // 1->2
    [1.55, 10200], [1.65, 8200], // 2->3
    [2.15, 10500], [2.25, 8800], // 3->4
    [2.7, 10500], [3.0, 5200], // lift, downshift region
    [3.25, 6800], [3.4, 4300], [3.7, 3000], [REV_SECONDS, IDLE],
  ];
  for (let i = 1; i < pts.length; i++) {
    if (t <= pts[i][0]) {
      const [t0, r0] = pts[i - 1];
      const [t1, r1] = pts[i];
      return r0 + ((r1 - r0) * (t - t0)) / (t1 - t0);
    }
  }
  return IDLE;
}
/** 0..1 how hard the engine is working (drives shake and exhaust glow). */
export const revLevel = (t: number): number =>
  Math.max(0, Math.min(1, (rpmAt(t) - IDLE) / (REDLINE - IDLE)));

function makeCurve(n: number, fn: (t: number) => number): Float32Array {
  const a = new Float32Array(n);
  for (let i = 0; i < n; i++) a[i] = fn((i / (n - 1)) * REV_SECONDS);
  return a;
}

function distortionCurve(amount: number): Float32Array {
  const n = 1024;
  const c = new Float32Array(n);
  for (let i = 0; i < n; i++) c[i] = Math.tanh(((i / (n - 1)) * 2 - 1) * amount);
  return c;
}

export function loadMuted(): boolean {
  try { return localStorage.getItem(MUTE_KEY) === "1"; } catch { return false; }
}
function saveMuted(m: boolean): void {
  try { localStorage.setItem(MUTE_KEY, m ? "1" : "0"); } catch { /* storage blocked */ }
}

export type Era = "1984" | "1998" | "2026";
export interface EngineVoice { era: Era; cylinders: number; redline: number; turbo: boolean }

/** Moments (s) where the driver lifts: upshifts and the lift before the downshifts. */
const LIFTS = [0.9, 1.55, 2.15, 2.7];

export class EngineAudio {
  private voice: EngineVoice = { era: "1984", cylinders: 4, redline: 11000, turbo: true };
  private panner: StereoPannerNode | null = null;
  private samples = new Map<Era, AudioBuffer | null>();
  /** Pick the engine character (firing order, redline, turbo whistle) for the selected car. */
  setVoice(v: EngineVoice): void { this.voice = v; }
  private rpm(t: number): number { return IDLE + revLevel(t) * (this.voice.redline - IDLE); }
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private startedAt = -Infinity;
  private grainTimer = 0;
  muted = loadMuted();

  /** Seconds since the rev started on the audio clock, or -1 if idle. */
  elapsed(): number {
    if (!this.ctx) return -1;
    const t = this.ctx.currentTime - this.startedAt;
    return t >= 0 && t <= REV_SECONDS ? t : -1;
  }

  setMuted(m: boolean): void {
    this.muted = m;
    saveMuted(m);
    if (this.master && this.ctx) this.master.gain.setTargetAtTime(m ? 0 : 0.7, this.ctx.currentTime, 0.03);
  }

  /** -1 (left) .. 1 (right): where the car sits relative to the camera. */
  setPan(p: number): void {
    if (this.panner && this.ctx) this.panner.pan.setTargetAtTime(Math.max(-1, Math.min(1, p)), this.ctx.currentTime, 0.08);
  }

  private async trySample(era: Era): Promise<AudioBuffer | null> {
    if (this.samples.has(era)) return this.samples.get(era)!;
    this.samples.set(era, null);
    try {
      const file = await optionalAsset(`engine${era}`); // public/assets.json: { "engine1984": "audio/engine-1984.ogg" }
      if (typeof file !== "string" || !this.ctx) return null;
      const res = await fetch(`${import.meta.env.BASE_URL}${file}`);
      const type = res.headers.get("content-type") ?? "";
      if (res.ok && !type.includes("text/html")) {
        this.samples.set(era, await this.ctx.decodeAudioData(await res.arrayBuffer()));
      }
    } catch { /* no recording for this era: use the synth */ }
    return this.samples.get(era)!;
  }

  /** Start the rev. Must be called from a click/keypress handler. */
  async ignite(): Promise<void> {
    if (!this.ctx) {
      const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AC) return;
      this.ctx = new AC();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.muted ? 0 : 0.7;
      this.panner = this.ctx.createStereoPanner?.() ?? null;
      if (this.panner) this.master.connect(this.panner).connect(this.ctx.destination);
      else this.master.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") await this.ctx.resume();
    if (this.ctx.currentTime - this.startedAt < REV_SECONDS) return; // already revving
    const t0 = this.ctx.currentTime + 0.05;
    this.startedAt = t0;
    const sample = await this.trySample(this.voice.era);
    if (sample) this.playGranular(sample, t0);
    else this.playSynth(t0);
    if (this.voice.era === "1984") this.playWastegate(t0);
    if (this.voice.era === "2026") this.playHybrid(t0);
    this.playCrackle(t0);
  }

  private playSynth(t0: number): void {
    const ctx = this.ctx!;
    const N = 420;
    // a four-stroke fires cylinders/2 times per revolution (turbo four: 2, V6: 3, V10: 5)
    const fire = makeCurve(N, (t) => (this.rpm(t) / 60) * (this.voice.cylinders / 2));
    const saw = ctx.createOscillator(); saw.type = "sawtooth";
    const sq = ctx.createOscillator(); sq.type = "square";
    const sub = ctx.createOscillator(); sub.type = "sawtooth";
    saw.frequency.setValueCurveAtTime(fire, t0, REV_SECONDS);
    sq.frequency.setValueCurveAtTime(fire.map((f) => f * 2), t0, REV_SECONDS); // 2nd harmonic
    sub.frequency.setValueCurveAtTime(fire.map((f) => f * 0.5), t0, REV_SECONDS);
    // era character: the V10 is a bright, thin scream; the turbo four a gruff bark; the V6 muffled
    const era = this.voice.era;
    const tone = era === "1998" ? { saw: 0.42, sq: 0.36, sub: 0.12, drive: 2.2, lpLo: 700, lpHi: 9000 }
      : era === "2026" ? { saw: 0.5, sq: 0.18, sub: 0.28, drive: 2.6, lpLo: 320, lpHi: 3600 }
      : { saw: 0.5, sq: 0.22, sub: 0.34, drive: 3.4, lpLo: 350, lpHi: 5200 };
    const gSaw = ctx.createGain(); gSaw.gain.value = tone.saw;
    const gSq = ctx.createGain(); gSq.gain.value = tone.sq;
    const gSub = ctx.createGain(); gSub.gain.value = tone.sub;
    const shaper = ctx.createWaveShaper(); shaper.curve = distortionCurve(tone.drive) as Float32Array<ArrayBuffer>; shaper.oversample = "4x";
    const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.Q.value = era === "1998" ? 4 : 2.5;
    lp.frequency.setValueCurveAtTime(makeCurve(N, (t) => tone.lpLo + revLevel(t) * (tone.lpHi - tone.lpLo)), t0, REV_SECONDS);
    const env = ctx.createGain();
    env.gain.setValueAtTime(0.0001, t0);
    env.gain.linearRampToValueAtTime(0.9, t0 + 0.08);
    env.gain.setValueAtTime(0.9, t0 + REV_SECONDS - 0.4);
    env.gain.linearRampToValueAtTime(0.0001, t0 + REV_SECONDS);
    saw.connect(gSaw).connect(shaper); sq.connect(gSq).connect(shaper); sub.connect(gSub).connect(shaper);
    shaper.connect(lp).connect(env).connect(this.master!);
    // turbo whistle 1.8 -> 5.6 kHz following RPM
    const whistle = ctx.createOscillator(); whistle.type = "sine";
    whistle.frequency.setValueCurveAtTime(makeCurve(N, (t) => 1800 + revLevel(t) * 3800), t0, REV_SECONDS);
    const gW = ctx.createGain();
    const whistleGain = !this.voice.turbo ? 0 : era === "2026" ? 0.022 : 0.05;
    gW.gain.setValueCurveAtTime(makeCurve(N, (t) => 0.0001 + whistleGain * Math.pow(revLevel(t), 2.2)), t0, REV_SECONDS);
    whistle.connect(gW).connect(env);
    for (const o of [saw, sq, sub, whistle]) { o.start(t0); o.stop(t0 + REV_SECONDS + 0.05); }
  }

  /** Granular playback of a supplied recording; grain rate follows RPM. */
  private playGranular(buf: AudioBuffer, t0: number): void {
    const ctx = this.ctx!;
    // the clips are cut at full song (near the top of the rev range): play them back at
    // 0.55x at idle up to 1.3x at the redline so the pitch follows the RPM curve
    const REF_RPM = 0.8 * this.voice.redline;
    const grain = 0.09;
    const out = ctx.createGain();
    out.gain.setValueAtTime(0.0001, t0);
    out.gain.linearRampToValueAtTime(0.9, t0 + 0.1);
    out.gain.setValueAtTime(0.9, t0 + REV_SECONDS - 0.4);
    out.gain.linearRampToValueAtTime(0.0001, t0 + REV_SECONDS);
    out.connect(this.master!);
    const win = new Float32Array(64);
    for (let i = 0; i < 64; i++) win[i] = Math.sin((Math.PI * i) / 63) ** 2;
    let next = t0;
    window.clearInterval(this.grainTimer);
    this.grainTimer = window.setInterval(() => {
      while (next < ctx.currentTime + 0.2) {
        const rel = next - t0;
        if (rel > REV_SECONDS) { window.clearInterval(this.grainTimer); return; }
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.playbackRate.value = Math.min(1.3, Math.max(0.55, this.rpm(rel) / REF_RPM));
        const g = ctx.createGain();
        g.gain.setValueCurveAtTime(win, next, grain);
        src.connect(g).connect(out);
        const off = Math.random() * Math.max(0, buf.duration - grain * 2);
        src.start(next, off, grain);
        next += grain / 2;
      }
    }, 40);
  }

  private noise(seconds: number): AudioBuffer {
    const ctx = this.ctx!;
    const len = Math.floor(ctx.sampleRate * seconds);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    return buf;
  }

  /** 1984: the wastegate chatters on every lift: a fluttering, high-passed hiss. */
  private playWastegate(t0: number): void {
    const ctx = this.ctx!;
    const buf = this.noise(0.32);
    for (const rel of LIFTS) {
      const t = t0 + rel;
      const src = ctx.createBufferSource(); src.buffer = buf;
      const hp = ctx.createBiquadFilter(); hp.type = "highpass"; hp.frequency.value = 2400;
      const g = ctx.createGain();
      // flutter: 9 quick open/close pulses that die away
      const steps = 64, curve = new Float32Array(steps);
      for (let i = 0; i < steps; i++) { const k = i / (steps - 1); curve[i] = 0.0001 + 0.22 * (1 - k) ** 1.5 * (0.5 + 0.5 * Math.cos(k * Math.PI * 18)); }
      g.gain.setValueCurveAtTime(curve, t, 0.3);
      src.connect(hp).connect(g).connect(this.master!);
      src.start(t); src.stop(t + 0.32);
    }
  }

  /** 2026: the MGU-K adds a clean electric whine that rises with speed. */
  private playHybrid(t0: number): void {
    const ctx = this.ctx!;
    const N = 240;
    const whine = ctx.createOscillator(); whine.type = "triangle";
    whine.frequency.setValueCurveAtTime(makeCurve(N, (t) => 900 + revLevel(t) * 2600), t0, REV_SECONDS);
    const g = ctx.createGain();
    g.gain.setValueCurveAtTime(makeCurve(N, (t) => 0.0001 + 0.03 * revLevel(t)), t0, REV_SECONDS);
    whine.connect(g).connect(this.master!);
    whine.start(t0); whine.stop(t0 + REV_SECONDS + 0.05);
  }

  /** Short filtered noise bursts during the lift / downshift phase. */
  private playCrackle(t0: number): void {
    const ctx = this.ctx!;
    const len = Math.floor(ctx.sampleRate * 0.06);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** 2;
    const times = [2.85, 2.97, 3.1, 3.22, 3.33, 3.5, 3.62, 3.9];
    for (const rel of times) {
      const t = t0 + rel + (Math.random() - 0.5) * 0.03;
      const src = ctx.createBufferSource(); src.buffer = buf;
      const bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = (this.voice.era === "1998" ? 1400 : 700) + Math.random() * 1800; bp.Q.value = 1.4;
      const g = ctx.createGain(); g.gain.value = (0.35 + Math.random() * 0.4) * (this.voice.era === "2026" ? 0.45 : 1);
      src.connect(bp).connect(g).connect(this.master!);
      src.start(t);
    }
  }
}
