/**
 * Engine audio. Silent until ignite() is called from a user gesture.
 * Default: Web Audio synth of a 1984 turbo four. If public/audio/engine.ogg exists it is
 * played back granularly, with grain pitch following the same RPM curve.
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

export interface EngineVoice { cylinders: number; redline: number; turbo: boolean }

export class EngineAudio {
  private voice: EngineVoice = { cylinders: 4, redline: REDLINE, turbo: true };
  /** Pick the engine character (firing order, redline, turbo whistle) for the selected car. */
  setVoice(v: EngineVoice): void { this.voice = v; }
  private rpm(t: number): number { return IDLE + revLevel(t) * (this.voice.redline - IDLE); }
  private ctx: AudioContext | null = null;
  private master: GainNode | null = null;
  private sample: AudioBuffer | null | undefined; // undefined = not tried yet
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

  private async trySample(): Promise<AudioBuffer | null> {
    if (this.sample !== undefined) return this.sample;
    this.sample = null;
    try {
      if (!(await optionalAsset("engineOgg"))) return null; // set true in public/assets.json once engine.ogg is added
      const res = await fetch(`${import.meta.env.BASE_URL}audio/engine.ogg`);
      const type = res.headers.get("content-type") ?? "";
      if (res.ok && !type.includes("text/html") && this.ctx) {
        this.sample = await this.ctx.decodeAudioData(await res.arrayBuffer());
      }
    } catch { /* no recording supplied: use the synth */ }
    return this.sample;
  }

  /** Start the rev. Must be called from a click/keypress handler. */
  async ignite(): Promise<void> {
    if (!this.ctx) {
      const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
      if (!AC) return;
      this.ctx = new AC();
      this.master = this.ctx.createGain();
      this.master.gain.value = this.muted ? 0 : 0.7;
      this.master.connect(this.ctx.destination);
    }
    if (this.ctx.state === "suspended") await this.ctx.resume();
    if (this.ctx.currentTime - this.startedAt < REV_SECONDS) return; // already revving
    const t0 = this.ctx.currentTime + 0.05;
    this.startedAt = t0;
    const sample = await this.trySample();
    if (sample) this.playGranular(sample, t0);
    else this.playSynth(t0);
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
    const gSaw = ctx.createGain(); gSaw.gain.value = 0.5;
    const gSq = ctx.createGain(); gSq.gain.value = 0.22;
    const gSub = ctx.createGain(); gSub.gain.value = 0.3;
    const shaper = ctx.createWaveShaper(); shaper.curve = distortionCurve(3.2) as Float32Array<ArrayBuffer>; shaper.oversample = "4x";
    const lp = ctx.createBiquadFilter(); lp.type = "lowpass"; lp.Q.value = 2.5;
    lp.frequency.setValueCurveAtTime(makeCurve(N, (t) => 350 + ((rpmAt(t) - IDLE) / (REDLINE - IDLE)) * 5200), t0, REV_SECONDS);
    const env = ctx.createGain();
    env.gain.setValueAtTime(0.0001, t0);
    env.gain.linearRampToValueAtTime(0.9, t0 + 0.08);
    env.gain.setValueAtTime(0.9, t0 + REV_SECONDS - 0.4);
    env.gain.linearRampToValueAtTime(0.0001, t0 + REV_SECONDS);
    saw.connect(gSaw).connect(shaper); sq.connect(gSq).connect(shaper); sub.connect(gSub).connect(shaper);
    shaper.connect(lp).connect(env).connect(this.master!);
    // turbo whistle 1.8 -> 5.6 kHz following RPM
    const whistle = ctx.createOscillator(); whistle.type = "sine";
    whistle.frequency.setValueCurveAtTime(makeCurve(N, (t) => 1800 + ((rpmAt(t) - IDLE) / (REDLINE - IDLE)) * 3800), t0, REV_SECONDS);
    const gW = ctx.createGain();
    const whistleGain = this.voice.turbo ? 0.045 : 0;
    gW.gain.setValueCurveAtTime(makeCurve(N, (t) => 0.0001 + whistleGain * Math.pow(revLevel(t), 2.2)), t0, REV_SECONDS);
    whistle.connect(gW).connect(env);
    for (const o of [saw, sq, sub, whistle]) { o.start(t0); o.stop(t0 + REV_SECONDS + 0.05); }
  }

  /** Granular playback of a supplied recording; grain rate follows RPM. */
  private playGranular(buf: AudioBuffer, t0: number): void {
    const ctx = this.ctx!;
    const REF_RPM = 6000; // assume the recording is a steady ~6000 rpm note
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
        src.playbackRate.value = Math.max(0.3, this.rpm(rel) / REF_RPM);
        const g = ctx.createGain();
        g.gain.setValueCurveAtTime(win, next, grain);
        src.connect(g).connect(out);
        const off = Math.random() * Math.max(0, buf.duration - grain * 2);
        src.start(next, off, grain);
        next += grain / 2;
      }
    }, 40);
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
      const bp = ctx.createBiquadFilter(); bp.type = "bandpass"; bp.frequency.value = 700 + Math.random() * 1800; bp.Q.value = 1.4;
      const g = ctx.createGain(); g.gain.value = 0.35 + Math.random() * 0.4;
      src.connect(bp).connect(g).connect(this.master!);
      src.start(t);
    }
  }
}
