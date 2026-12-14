#!/usr/bin/env python3
"""
Procedural sound effects for «باران سیاه» (Black Rain) — Unity Android FPS zombie game.

Generates 16-bit PCM mono WAV files at 44100 Hz into ../Assets/Audio/
using only numpy + stdlib. No external samples, no downloads.

Run:  python3 make_sounds.py
Each file is peak-normalized (no clipping), starts/ends near zero
(rain_loop.wav is spectrally periodic, so it loops seamlessly).
"""
import os
import wave
import numpy as np

SR = 44100
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Audio")


# ---------------------------------------------------------------- helpers
def n_samp(dur):
    return int(round(dur * SR))


def time_axis(dur):
    return np.arange(n_samp(dur)) / SR


def rng(seed):
    return np.random.default_rng(seed)


def noise(dur, seed):
    return rng(seed).standard_normal(n_samp(dur))


def exp_decay(dur, tau, attack=0.001):
    """Exponential decay envelope with a short linear attack."""
    t = time_axis(dur)
    env = np.exp(-t / tau)
    a = max(1, int(attack * SR))
    env[:a] *= np.linspace(0.0, 1.0, a)
    return env


def adsr(dur, attack, decay_tau, release=0.03):
    t = time_axis(dur)
    env = np.exp(-np.maximum(t - attack, 0.0) / decay_tau)
    a = max(1, int(attack * SR))
    env[:a] *= np.linspace(0.0, 1.0, a) ** 1.5
    r = max(1, int(release * SR))
    env[-r:] *= np.linspace(1.0, 0.0, r)
    return env


def fft_filter(x, kind, freq, freq2=None, order=2.0):
    """Zero-phase Butterworth-ish magnitude filter via FFT (padded)."""
    n = len(x)
    nfft = 1 << int(np.ceil(np.log2(n * 2)))
    spec = np.fft.rfft(x, nfft)
    f = np.fft.rfftfreq(nfft, 1.0 / SR)
    f[0] = 1e-6
    if kind == "low":
        h = 1.0 / np.sqrt(1.0 + (f / freq) ** (2 * order))
    elif kind == "high":
        h = 1.0 / np.sqrt(1.0 + (freq / f) ** (2 * order))
    elif kind == "band":
        h = (1.0 / np.sqrt(1.0 + (freq / f) ** (2 * order))
             * 1.0 / np.sqrt(1.0 + (f / freq2) ** (2 * order)))
    else:
        raise ValueError(kind)
    return np.fft.irfft(spec * h, nfft)[:n]


def sine_glide(dur, f0, f1, curve=1.0):
    """Sine whose frequency glides f0 -> f1 (exponential-ish)."""
    t = time_axis(dur)
    frac = (t / dur) ** curve
    freq = f0 * (f1 / f0) ** frac
    phase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(phase)


def place(buf, sig, at):
    """Add sig into buf starting at time `at` seconds (clipped to buf)."""
    i = int(round(at * SR))
    j = min(len(buf), i + len(sig))
    if j > i:
        buf[i:j] += sig[:j - i]
    return buf


def click(dur=0.05, lo=1500, hi=6000, tau=0.008, seed=1, ping=None):
    """Short mechanical click: band-passed noise burst (+ optional metal ping)."""
    x = fft_filter(noise(dur, seed), "band", lo, hi) * exp_decay(dur, tau)
    if ping:
        t = time_axis(dur)
        x = x + 0.5 * np.sin(2 * np.pi * ping * t) * exp_decay(dur, tau * 2.5)
    return x


def clunk(dur=0.18, f0=180, f1=70, seed=2):
    """Low mechanical clunk: pitch-dropping thump + dull noise."""
    thump = sine_glide(dur, f0, f1) * exp_decay(dur, 0.045)
    body = fft_filter(noise(dur, seed), "low", 500) * exp_decay(dur, 0.03)
    return thump + 0.6 * body


def scrape(dur=0.16, lo=900, hi=3800, seed=3):
    """Metal slide/scrape: band-passed noise with a humped envelope."""
    t = time_axis(dur)
    env = np.sin(np.pi * t / dur) ** 1.5
    # slight roughness so it sounds like metal on metal, not hiss
    rough = 0.75 + 0.25 * np.sin(2 * np.pi * 90 * t)
    return fft_filter(noise(dur, seed), "band", lo, hi) * env * rough


def harmonic_tone(dur, f0, n_harm=24, rolloff=1.0, detune=0.0, seed=4):
    """Sawtooth-ish harmonic stack (f0 may be a scalar or an array contour)."""
    t = time_axis(dur)
    if np.isscalar(f0):
        phase = 2 * np.pi * f0 * t
    else:
        phase = 2 * np.pi * np.cumsum(f0) / SR
    x = np.zeros(n_samp(dur))
    r = rng(seed)
    for k in range(1, n_harm + 1):
        ph = k * phase * (1.0 + detune * (r.random() - 0.5))
        x += np.sin(ph + r.uniform(0, 0.3)) / (k ** rolloff)
    return x


def formant_voice(dur, f0_contour, formants=((420, 1.0), (900, 0.55), (2400, 0.22)),
                  n_harm=40, seed=5):
    """Voiced buzz shaped by formant resonances — the zombie groan core."""
    phase = 2 * np.pi * np.cumsum(f0_contour) / SR
    x = np.zeros(n_samp(dur))
    f0_mean = float(np.mean(f0_contour))
    for k in range(1, n_harm + 1):
        fk = k * f0_mean
        amp = sum(g * np.exp(-0.5 * ((fk - fc) / (0.45 * fc)) ** 2)
                  for fc, g in formants)
        amp = amp / (k ** 0.55) + 0.12 / k  # keep some body below F1
        x += amp * np.sin(k * phase)
    return x


def finalize(x, peak=0.89, fade_ms=4.0):
    """Fade edges to zero and peak-normalize (guarantees no clipping)."""
    x = np.asarray(x, dtype=np.float64).copy()
    x -= np.mean(x)  # remove DC
    f = max(1, int(fade_ms / 1000 * SR))
    x[:f] *= np.linspace(0.0, 1.0, f)
    x[-f:] *= np.linspace(1.0, 0.0, f)
    m = np.max(np.abs(x))
    if m > 0:
        x *= peak / m
    return x


def write_wav(name, x):
    path = os.path.join(OUT_DIR, name)
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


# ---------------------------------------------------------------- sounds
def make_shot():
    dur = 0.35
    # crack: broadband noise, very fast decay
    crack = fft_filter(noise(dur, 11), "high", 350) * exp_decay(dur, 0.028)
    # body: low-mid blast
    body = fft_filter(noise(dur, 12), "low", 900) * exp_decay(dur, 0.075)
    # chest thump
    thump = sine_glide(dur, 130, 42) * exp_decay(dur, 0.06)
    # short tail: a few dark echoes (street / alley slap)
    tail = np.zeros(n_samp(dur))
    for at, g in ((0.07, 0.30), (0.14, 0.17), (0.22, 0.09)):
        echo = fft_filter(noise(0.12, 13 + int(at * 100)), "low", 650)
        place(tail, echo * exp_decay(0.12, 0.035) * g, at)
    x = 1.15 * crack + 0.95 * body + 0.85 * thump + tail
    x = np.tanh(1.6 * x)  # punch / soft saturation
    return finalize(x, peak=0.97)


def make_dry():
    dur = 0.14
    x = np.zeros(n_samp(dur))
    place(x, click(0.06, 1800, 7000, 0.006, seed=21, ping=2400), 0.0)
    place(x, 0.45 * click(0.05, 1200, 4500, 0.005, seed=22, ping=1700), 0.065)
    return finalize(x, peak=0.85)


def make_reload():
    dur = 1.4
    x = np.zeros(n_samp(dur))
    # magazine release + mag sliding out
    place(x, click(0.06, 1500, 6000, 0.007, seed=31, ping=2100), 0.02)
    place(x, 0.55 * scrape(0.20, 700, 3000, seed=32), 0.08)
    place(x, 0.5 * clunk(0.14, 150, 65, seed=33), 0.30)          # mag out / handled
    # fresh magazine slams in
    place(x, 0.8 * scrape(0.12, 800, 3200, seed=34), 0.48)
    place(x, 1.0 * clunk(0.20, 200, 75, seed=35), 0.60)
    place(x, click(0.06, 1400, 5500, 0.008, seed=36, ping=1900), 0.615)
    # slide rack: back, then forward
    place(x, 0.9 * scrape(0.17, 1000, 4200, seed=37), 0.92)
    place(x, 0.7 * click(0.06, 1600, 6500, 0.007, seed=38, ping=2600), 1.09)
    place(x, 1.0 * scrape(0.14, 1100, 4600, seed=39), 1.13)
    place(x, 1.0 * clunk(0.16, 240, 90, seed=40), 1.27)          # slide home
    place(x, click(0.05, 1800, 7000, 0.006, seed=41, ping=2900), 1.285)
    return finalize(x, peak=0.92)


def make_hit():
    dur = 0.16
    splat = fft_filter(noise(dur, 51), "low", 650) * exp_decay(dur, 0.035)
    thump = sine_glide(dur, 160, 65) * exp_decay(dur, 0.04)
    return finalize(0.9 * splat + 0.8 * thump, peak=0.88)


def make_headshot():
    dur = 0.32
    crack = fft_filter(noise(dur, 61), "high", 900) * exp_decay(dur, 0.02)
    splat = fft_filter(noise(dur, 62), "low", 800) * exp_decay(dur, 0.05)
    thump = sine_glide(dur, 190, 55) * exp_decay(dur, 0.055)
    t = time_axis(dur)
    ping = np.sin(2 * np.pi * 2650 * t) * exp_decay(dur, 0.07)  # skull crack ring
    x = 1.1 * crack + 0.8 * splat + 0.75 * thump + 0.28 * ping
    return finalize(np.tanh(1.3 * x), peak=0.94)


def groan_core(dur, seed, f_start, f_peak, f_end):
    t = time_axis(dur)
    frac = t / dur
    # pitch contour: rise then fall, with slow wobble + vibrato
    base = np.where(frac < 0.4,
                    f_start + (f_peak - f_start) * (frac / 0.4),
                    f_peak + (f_end - f_peak) * ((frac - 0.4) / 0.6))
    r = rng(seed)
    wobble = 1.0 + 0.05 * np.sin(2 * np.pi * 2.3 * t + r.uniform(0, 6))
    vibrato = 1.0 + 0.018 * np.sin(2 * np.pi * 6.5 * t)
    f0 = base * wobble * vibrato
    voice = formant_voice(dur, f0, seed=seed)
    voice = fft_filter(voice, "low", 1600)
    breath = fft_filter(noise(dur, seed + 1), "band", 500, 2400)
    env = adsr(dur, attack=dur * 0.22, decay_tau=dur * 0.55, release=dur * 0.18)
    am = 0.85 + 0.15 * np.sin(2 * np.pi * 5.2 * t + 1.0)  # throaty pulsing
    x = (voice + 0.16 * breath * np.max(np.abs(voice))) * env * am
    return np.tanh(1.8 * x / (np.max(np.abs(x)) + 1e-9))


def make_groan():
    return finalize(groan_core(1.2, seed=71, f_start=82, f_peak=112, f_end=68),
                    peak=0.82)


def make_zombie_die():
    dur = 0.95
    x = np.zeros(n_samp(dur))
    place(x, groan_core(0.8, seed=81, f_start=150, f_peak=165, f_end=52), 0.0)
    place(x, 0.9 * clunk(0.22, 110, 40, seed=83), 0.68)          # body hits ground
    place(x, 0.35 * fft_filter(noise(0.2, 84), "low", 400)
          * exp_decay(0.2, 0.06), 0.68)
    return finalize(x, peak=0.9)


def make_hurt():
    dur = 0.32
    thump = sine_glide(dur, 105, 48) * exp_decay(dur, 0.09)
    body = fft_filter(noise(dur, 91), "low", 450) * exp_decay(dur, 0.06)
    grunt = harmonic_tone(dur, 135, n_harm=10, rolloff=1.4, seed=92)
    grunt = fft_filter(grunt, "low", 700) * adsr(dur, 0.02, 0.09, 0.05)
    return finalize(thump + 0.7 * body + 0.45 * grunt, peak=0.9)


def make_heal():
    dur = 0.65
    x = np.zeros(n_samp(dur))
    for i, f in enumerate((523.25, 659.25, 783.99)):  # C5 E5 G5
        t = time_axis(0.45)
        note = (np.sin(2 * np.pi * f * t)
                + 0.35 * np.sin(2 * np.pi * 2 * f * t)
                + 0.12 * np.sin(2 * np.pi * 3 * f * t))
        place(x, note * adsr(0.45, 0.015, 0.16, 0.08), i * 0.11)
    return finalize(x, peak=0.8)


def make_pickup():
    dur = 0.34
    x = np.zeros(n_samp(dur))
    for at, f in ((0.0, 880.0), (0.09, 1318.5)):  # A5 -> E6 blip
        t = time_axis(0.24)
        note = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 3 * f * t)
        place(x, note * adsr(0.24, 0.004, 0.07, 0.03), at)
    return finalize(x, peak=0.82)


def make_thunder():
    dur = 3.0
    t = time_axis(dur)
    # initial crack
    crack = fft_filter(noise(dur, 101), "high", 500) * exp_decay(dur, 0.07)
    crack += 0.6 * fft_filter(noise(dur, 102), "band", 300, 2500) * exp_decay(dur, 0.16)
    # rumble: brown noise, heavily low-passed, slow random swells
    brown = np.cumsum(noise(dur, 103))
    brown = fft_filter(brown, "band", 28, 160, order=2.5)
    brown /= np.max(np.abs(brown))
    swell_src = fft_filter(noise(dur, 104), "low", 1.6)
    swell = 0.65 + 0.35 * swell_src / (np.max(np.abs(swell_src)) + 1e-9)
    env = (1 - np.exp(-t / 0.10)) * np.exp(-t / 1.15)
    rumble = brown * env * swell
    # a couple of distant secondary crackles
    x = 1.0 * crack + 1.25 * rumble
    for at, g, sd in ((0.55, 0.22, 105), (1.25, 0.13, 106)):
        c = fft_filter(noise(0.3, sd), "band", 250, 1800) * exp_decay(0.3, 0.06)
        place(x, g * c, at)
    return finalize(np.tanh(1.25 * x), peak=0.95)


def make_rain_loop():
    """Seamless 8 s rain loop.

    Built spectrally: shaped magnitude + random phase, inverse FFT.
    The result is exactly periodic, so the loop point is inaudible.
    Droplet pings are added with wraparound for the same reason.
    """
    dur = 8.0
    n = n_samp(dur)
    r = rng(111)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    f = np.maximum(freqs, 1.0)
    # rain wash: strong mids, gentle top, no rumble
    mag = (1.0 / np.sqrt(1.0 + (f / 5200.0) ** 3)
           * 1.0 / np.sqrt(1.0 + (260.0 / f) ** 4)
           * (f / 900.0) ** 0.18)
    mag[0] = 0.0
    spec = mag * np.exp(1j * r.uniform(0, 2 * np.pi, len(freqs)))
    x = np.fft.irfft(spec, n)
    x /= np.max(np.abs(x))

    # droplet patter (wraparound placement keeps the loop seamless)
    drops = np.zeros(n)
    for _ in range(170):
        at = int(r.integers(0, n))
        f0 = r.uniform(1500, 3400)
        dd = r.uniform(0.02, 0.05)
        ping = sine_glide(dd, f0, f0 * 0.55) * exp_decay(dd, dd / 3.5)
        idx = (at + np.arange(len(ping))) % n
        drops[idx] += r.uniform(0.05, 0.20) * ping
    x = x + drops
    x = np.tanh(1.35 * x)  # raise RMS a little; still periodic
    # normalize without edge fades (fades would break the loop)
    x -= np.mean(x)
    x *= 0.70 / np.max(np.abs(x))
    return x


def make_wave():
    """Wave-start horn: low brass-ish minor chord swell."""
    dur = 1.25
    x = np.zeros(n_samp(dur))
    for f, g in ((146.83, 1.0), (174.61, 0.55), (220.0, 0.7), (293.66, 0.4)):
        tone = harmonic_tone(dur, f, n_harm=26, rolloff=1.15, detune=0.004,
                             seed=int(f))
        x += g * tone
    x = fft_filter(x, "low", 1500)
    env = adsr(dur, attack=0.14, decay_tau=0.75, release=0.28)
    return finalize(np.tanh(1.2 * x / (np.max(np.abs(x)) + 1e-9)) * env, peak=0.9)


def make_gameover():
    """Dark descending sting: A2 -> F2 -> D2 with sub weight."""
    dur = 2.3
    x = np.zeros(n_samp(dur))
    for at, f in ((0.0, 110.0), (0.55, 87.31), (1.10, 73.42)):
        nd = dur - at
        tone = harmonic_tone(nd, f, n_harm=22, rolloff=1.25, detune=0.006,
                             seed=int(f * 10))
        tone = fft_filter(tone, "low", 950)
        sub = np.sin(2 * np.pi * (f / 2) * time_axis(nd))
        place(x, (tone + 0.8 * sub) * adsr(nd, 0.05, 0.55, 0.25), at)
    place(x, 0.7 * clunk(0.5, 75, 34, seed=121), 1.10)  # final boom
    return finalize(x, peak=0.92)


def make_start():
    """Run-start sting: rising D-minor arpeggio into a bright chord."""
    dur = 0.9
    x = np.zeros(n_samp(dur))
    for i, f in enumerate((293.66, 349.23, 440.0, 587.33)):  # D4 F4 A4 D5
        nd = 0.55
        tone = harmonic_tone(nd, f, n_harm=14, rolloff=1.5, seed=int(f))
        tone = fft_filter(tone, "low", 3800)
        place(x, tone * adsr(nd, 0.008, 0.20, 0.10), i * 0.10)
    return finalize(x, peak=0.86)


SOUNDS = {
    "shot.wav": make_shot,
    "dry.wav": make_dry,
    "reload.wav": make_reload,
    "hit.wav": make_hit,
    "headshot.wav": make_headshot,
    "zombie_die.wav": make_zombie_die,
    "groan.wav": make_groan,
    "hurt.wav": make_hurt,
    "heal.wav": make_heal,
    "pickup.wav": make_pickup,
    "thunder.wav": make_thunder,
    "rain_loop.wav": make_rain_loop,
    "wave.wav": make_wave,
    "gameover.wav": make_gameover,
    "start.wav": make_start,
}


def verify(path):
    with wave.open(path, "rb") as w:
        ch, sw, fr, nf = (w.getnchannels(), w.getsampwidth(),
                          w.getframerate(), w.getnframes())
        raw = w.readframes(nf)
    data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32767.0
    return {
        "dur": nf / fr, "peak": float(np.max(np.abs(data))),
        "rms": float(np.sqrt(np.mean(data ** 2))),
        "size": os.path.getsize(path), "ch": ch, "bits": sw * 8, "rate": fr,
        "first": float(data[0]), "last": float(data[-1]),
    }


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"{'file':<16} {'dur(s)':>7} {'peak':>6} {'rms':>6} {'size(B)':>9}  fmt")
    total = 0
    for name, fn in SOUNDS.items():
        path = write_wav(name, fn())
        v = verify(path)
        total += v["size"]
        assert v["ch"] == 1 and v["bits"] == 16 and v["rate"] == SR
        assert v["peak"] <= 0.98, f"{name} clips: peak {v['peak']}"
        print(f"{name:<16} {v['dur']:>7.3f} {v['peak']:>6.3f} {v['rms']:>6.3f} "
              f"{v['size']:>9}  {v['rate']}Hz mono 16-bit")
    # loop-seam check: rain start/end sample jump should be tiny vs peak
    v = verify(os.path.join(OUT_DIR, "rain_loop.wav"))
    print(f"\nrain_loop seam: first={v['first']:+.4f} last={v['last']:+.4f} "
          f"(periodic construction, jump is one normal sample step)")
    print(f"total: {len(SOUNDS)} files, {total} bytes ({total / 1024:.0f} KiB)")


if __name__ == "__main__":
    main()
