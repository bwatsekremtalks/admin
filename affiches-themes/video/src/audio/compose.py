#!/usr/bin/env python3
"""Epic hybrid-orchestral track for the 5-themes video. 120 BPM, 58 s.
Timeline (s): intro 0-8 | themes at 8,16,24,32,40 (8 s each) | outro 48-58 (hits 48,50,52,54)."""
import mido, numpy as np, subprocess, random, os, sys
from scipy.io import wavfile
from scipy import signal
from scipy.ndimage import minimum_filter1d, uniform_filter1d

SR = 48000
BEAT = 0.5
BAR = 2.0
TOTAL = 58.0
SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'
OUT = os.path.dirname(os.path.abspath(__file__))
rnd = random.Random(11)
np.random.seed(5)


def T(bar, beat=1.0):
    return (bar - 1) * BAR + (beat - 1) * BEAT


def S16(bar, idx):
    return (bar - 1) * BAR + idx * 0.125


def jit(t, amt=0.005):
    return max(0.0, t + rnd.uniform(-amt, amt))


def vj(v, amt=5):
    return int(max(1, min(127, round(v + rnd.uniform(-amt, amt)))))


class Stem:
    def __init__(self, name):
        self.name = name
        self.ev = []

    def prog(self, ch, program, pan=64):
        self.ev.append((0.0, 0, mido.Message('program_change', channel=ch, program=program)))
        self.ev.append((0.0, 0, mido.Message('control_change', channel=ch, control=7, value=110)))
        self.ev.append((0.0, 0, mido.Message('control_change', channel=ch, control=10, value=pan)))
        self.ev.append((0.0, 0, mido.Message('control_change', channel=ch, control=11, value=127)))

    def note(self, ch, t, dur, n, vel):
        vel = int(max(1, min(127, vel)))
        self.ev.append((t, 2, mido.Message('note_on', channel=ch, note=int(n), velocity=vel)))
        self.ev.append((t + max(0.02, dur), 1, mido.Message('note_off', channel=ch, note=int(n), velocity=0)))

    def cc(self, ch, t, num, val):
        self.ev.append((t, 0, mido.Message('control_change', channel=ch, control=num, value=int(max(0, min(127, val))))))

    def ramp(self, ch, t0, t1, v0, v1, num=11, step=0.04):
        n = max(2, int((t1 - t0) / step))
        for i in range(n + 1):
            u = i / n
            self.cc(ch, t0 + (t1 - t0) * u, num, v0 + (v1 - v0) * u)

    def render(self):
        ev = sorted(self.ev, key=lambda e: (round(e[0] * 960), e[1]))
        mid = mido.MidiFile(ticks_per_beat=480)
        tr = mido.MidiTrack()
        mid.tracks.append(tr)
        tr.append(mido.MetaMessage('set_tempo', tempo=500000, time=0))
        last = 0
        for sec, _, msg in ev:
            tick = int(round(sec * 960))
            msg.time = max(0, tick - last)
            last = tick
            tr.append(msg)
        end = int(round((TOTAL + 4) * 960))
        tr.append(mido.Message('note_on', channel=15, note=60, velocity=1, time=max(0, end - last)))
        tr.append(mido.Message('note_off', channel=15, note=60, velocity=0, time=10))
        mp = os.path.join(OUT, self.name + '.mid')
        wp = os.path.join(OUT, self.name + '.wav')
        mid.save(mp)
        subprocess.run(['fluidsynth', '-ni', '-q', '-F', wp, '-r', str(SR), '-g', '0.5', '-O', 'float',
                        '-R', '0', '-C', '0', '-o', 'synth.polyphony=512', SF, mp], check=True, capture_output=True)
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            sr, x = wavfile.read(wp)
        x = x.astype(np.float64)
        n = int((TOTAL + 3) * SR)
        if len(x) < n:
            x = np.vstack([x, np.zeros((n - len(x), 2))])
        return x[:n]


# ---------------------------------------------------------------- harmony
V = {
    'Dm': dict(bass=38, ost=[50, 57, 62, 57, 65, 57, 62, 57], pad=[50, 57, 62, 65], choir=[57, 62, 65], brass=[50, 57, 62], hit=[50, 57, 62, 65], timp=38),
    'Bb': dict(bass=34, ost=[46, 53, 58, 53, 62, 53, 58, 53], pad=[46, 53, 58, 62], choir=[58, 62, 65], brass=[46, 53, 58], hit=[46, 53, 58, 62], timp=46),
    'F': dict(bass=29, ost=[53, 60, 65, 60, 69, 60, 65, 60], pad=[53, 57, 60, 65], choir=[57, 60, 65], brass=[53, 60, 65], hit=[41, 53, 60, 65], timp=41),
    'C': dict(bass=36, ost=[48, 55, 60, 55, 64, 55, 60, 55], pad=[48, 55, 60, 64], choir=[55, 60, 64], brass=[48, 55, 60], hit=[48, 55, 60, 64], timp=48),
    'Em': dict(bass=40, ost=[52, 59, 64, 59, 67, 59, 64, 59], pad=[52, 59, 64, 67], choir=[59, 64, 67], brass=[52, 59, 64], hit=[52, 59, 64, 67], timp=40),
    'G': dict(bass=31, ost=[55, 62, 67, 62, 71, 62, 67, 62], pad=[55, 59, 62, 67], choir=[59, 62, 67], brass=[55, 62, 67], hit=[43, 55, 62, 67], timp=43),
    'D': dict(bass=38, ost=[50, 57, 62, 57, 66, 57, 62, 57], pad=[50, 57, 62, 66], choir=[57, 62, 66], brass=[50, 57, 62], hit=[50, 57, 62, 66], timp=38),
    'E': dict(bass=40, ost=[52, 59, 64, 59, 68, 59, 64, 59], pad=[52, 59, 64, 68], choir=[59, 64, 68], brass=[52, 59, 64], hit=[40, 52, 59, 64, 68], timp=40),
}
DM = ['Dm', 'Bb', 'F', 'C']
EM = ['Em', 'C', 'G', 'D']


def chord_at(bar):
    if 5 <= bar <= 20:
        return DM[(bar - 5) % 4]
    if 21 <= bar <= 24:
        return EM[bar - 21]
    if bar == 25:
        return 'C'
    if bar == 26:
        return 'D'
    if bar >= 27:
        return 'E'
    return 'Dm'


THEME_BARS = [5, 9, 13, 17, 21]          # first bar of each theme
LEVEL = {5: 0, 9: 1, 13: 2, 17: 3, 21: 4}


def level_of(bar):
    return (bar - 5) // 4

# ---------------------------------------------------------------- stems
perc = Stem('perc')
low = Stem('low')
ost = Stem('ost')
pad = Stem('pad')
mel = Stem('mel')

# perc channels
TAIKO, TIMP, OHIT, PIANO, BELL, DR = 0, 1, 2, 3, 4, 9
perc.prog(TAIKO, 116, 64); perc.prog(TIMP, 47, 52); perc.prog(OHIT, 55, 64); perc.prog(PIANO, 0, 64); perc.prog(BELL, 14, 76)
perc.ev.append((0.0, 0, mido.Message('program_change', channel=DR, program=0)))
# low channels
CB, TUBA = 0, 1
low.prog(CB, 43, 64); low.prog(TUBA, 58, 64)
# ost channels
OSTR, PIZZ = 0, 1
ost.prog(OSTR, 48, 44); ost.prog(PIZZ, 45, 50)
# pad channels
PSTR, CHOIR, TREM, HARP, OOH = 0, 1, 2, 3, 4
pad.prog(PSTR, 48, 58); pad.prog(CHOIR, 52, 64); pad.prog(TREM, 44, 70); pad.prog(HARP, 46, 84); pad.prog(OOH, 53, 64)
# mel channels
HORN, TPT, BRASS, HISTR, STAB = 0, 1, 2, 3, 4
mel.prog(HORN, 60, 50); mel.prog(TPT, 56, 78); mel.prog(BRASS, 61, 70); mel.prog(HISTR, 48, 40); mel.prog(STAB, 61, 64)


def impact(t, chord, big=1.0, crash=True):
    v = V[chord]
    perc.note(TAIKO, t, 1.2, 38, 127 * big)
    perc.note(TAIKO, t, 1.2, 33, 120 * big)
    perc.note(TIMP, t, 1.5, v['timp'], 122 * big)
    perc.note(DR, t, 0.3, 36, 127 * big)
    if crash:
        perc.note(DR, t, 3.0, 49, 118 * big)
        perc.note(DR, t, 3.0, 57, 100 * big)
    for n in v['hit']:
        perc.note(OHIT, t, 0.5, n, 92 * big)
    for n in v['brass']:
        mel.note(STAB, t, 0.42, n, 124 * big)
        mel.note(STAB, t, 0.42, n + 12, 112 * big)
    perc.note(PIANO, t, 1.6, v['bass'] if v['bass'] >= 33 else v['bass'] + 12, 120 * big)
    perc.note(PIANO, t, 1.6, (v['bass'] if v['bass'] >= 33 else v['bass'] + 12) - 12, 118 * big)


# ================================================================ INTRO (bars 1-4, 0-8 s)
low.note(CB, 0.0, 7.7, 38, 70)
low.ramp(CB, 0.0, 7.7, 60, 118)
pad.note(TREM, 0.0, 4.0, 50, 62)
pad.note(TREM, 0.0, 4.0, 57, 58)
pad.ramp(TREM, 0.0, 4.0, 46, 84)
for k, t in enumerate([0.5, 1.0, 1.5]):
    b = [0.80, 0.88, 1.0][k]
    perc.note(TAIKO, t, 1.0, 38, 127 * b)
    perc.note(TAIKO, t, 1.0, 33, 115 * b)
    perc.note(DR, t, 0.3, 36, 120 * b)
    perc.note(TIMP, t, 1.2, 38, 112 * b)
    for n in ([50, 57, 62] if k < 2 else [50, 57, 62, 65]):
        perc.note(OHIT, t, 0.45, n, 96 * b)
        mel.note(STAB, t, 0.4, n, 118 * b)
    perc.note(PIANO, t, 1.4, 38, 112 * b)
    perc.note(PIANO, t, 1.4, 26, 110 * b)
perc.note(DR, 1.5, 3.0, 49, 96)
# bar 2 : "Et vous ?" -- calm, sparkle
pad.note(OOH, 2.0, 2.0, 62, 58)
pad.note(OOH, 2.0, 2.0, 69, 54)
for t, n, vel in [(2.5, 81, 66), (3.0, 86, 60), (3.5, 89, 54)]:
    perc.note(PIANO, t, 1.8, n, vel)
    pad.note(HARP, t, 1.5, n - 12, vel - 6)
# bar 3 : count 1..5 on 8ths
for k, t in enumerate([4.0, 4.25, 4.5, 4.75, 5.0]):
    perc.note(TAIKO, t, 0.6, [38, 41, 45, 48, 50][k], [96, 102, 108, 116, 126][k])
    ost.note(PIZZ, t, 0.3, [50, 53, 57, 60, 62][k], 112)
    ost.note(PIZZ, t, 0.3, [62, 65, 69, 72, 74][k], 104)
    perc.note(PIANO, t, 0.5, [50, 53, 57, 60, 62][k], 84 + 6 * k)
for n in [50, 57, 62, 65]:
    perc.note(OHIT, 5.0, 0.5, n, 114)
perc.note(DR, 5.0, 0.3, 36, 122)
perc.note(TIMP, 5.0, 1.4, 38, 116)
perc.note(DR, 5.0, 2.5, 57, 92)
# tremolo build 4.0 -> 7.75
for n, vel in [(62, 64), (65, 62), (69, 62)]:
    pad.note(TREM, 4.0, 3.75, n, vel)
pad.note(TREM, 6.0, 1.75, 74, 66)
pad.note(TREM, 7.0, 0.75, 77, 70)
pad.ramp(TREM, 4.0, 7.75, 50, 127)
# drums build
perc.note(TAIKO, 5.5, 0.5, 38, 84)
for i in range(8):      # 6.0-7.0 : 8ths
    t = 6.0 + i * 0.125 * 2 / 2
for i, t in enumerate(np.arange(6.0, 7.0, 0.25)):
    perc.note(TAIKO, t, 0.4, 38, 88 + i * 6 + (8 if i % 2 == 0 else 0))
for i, t in enumerate(np.arange(7.0, 7.74, 0.125)):
    perc.note(TAIKO, t, 0.3, 38 if i % 2 == 0 else 45, 106 + i * 3.6)
for i, t in enumerate(np.arange(6.5, 7.0, 0.125)):
    perc.note(TIMP, t, 0.3, 45, 62 + i * 6)
for i, t in enumerate(np.arange(7.0, 7.74, 0.0625)):
    perc.note(TIMP, t, 0.2, 45, 84 + i * 3.4)
    perc.note(DR, t, 0.1, 38, 42 + i * 6.2)
for i, n in enumerate([57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 74, 76]):
    pad.note(HARP, 7.25 + i * 0.04, 0.6, n, 60 + i * 4)

# ================================================================ THEMES (bars 5-24)
P_SPARSE = [(0, 38, 124), (6, 38, 94), (8, 38, 112), (14, 38, 96)]
P_MID = [(0, 38, 125), (3, 38, 92), (6, 38, 100), (8, 38, 114), (11, 38, 92), (14, 38, 100),
         (2, 50, 58), (5, 50, 58), (10, 50, 62), (13, 50, 62), (15, 50, 70)]
P_FULL = [(0, 38, 127), (2, 45, 80), (3, 38, 98), (4, 50, 70), (6, 38, 104), (7, 50, 66), (8, 38, 118),
          (10, 45, 82), (11, 38, 98), (12, 50, 70), (14, 38, 106), (15, 45, 90)]

MEL = {
    # (note, start_beat (1-based within the 4-bar phrase, in beats from phrase start), dur_beats)
    'A': [(62, 0, 2), (69, 2, 2), (70, 4, 3), (74, 7, 1), (72, 8, 3), (69, 11, 1), (67, 12, 2), (64, 14, 1), (67, 15, 1)],
    'B': [(69, 0, 1), (74, 1, 1), (77, 2, 2), (77, 4, 1.5), (79, 5.5, .5), (77, 6, 1), (74, 7, 1), (72, 8, 1), (77, 9, 1), (81, 10, 2), (79, 12, 3), (76, 15, 1)],
    'A8': [(74, 0, 2), (81, 2, 2), (82, 4, 3), (77, 7, 1), (84, 8, 3), (81, 11, 1), (79, 12, 2), (76, 14, 1), (79, 15, 1)],
}

for tb in THEME_BARS:
    L = LEVEL[tb]
    t0 = T(tb)
    first = chord_at(tb)
    impact(t0, first, big=[0.92, 0.95, 0.98, 1.0, 1.0][L])
    # title hit (bar 1 beat 3)
    th = t0 + 1.0
    perc.note(DR, th, 0.3, 36, 116)
    perc.note(DR, th, 1.6, 57, 78)
    for n in V[first]['hit'][:3]:
        perc.note(OHIT, th, 0.4, n + 12, 84)
        mel.note(STAB, th, 0.35, n + 12, 108)
    perc.note(PIANO, th, 1.0, V[first]['bass'] + 12, 104)
    # keyword pops (pizz) at s=1.5, 1.75, 2.0
    pz = [65, 69, 74] if tb < 21 else [67, 71, 76]
    for k, tt in enumerate([t0 + 1.5, t0 + 1.75, t0 + 2.0]):
        ost.note(PIZZ, tt, 0.25, pz[k], 100)
        ost.note(PIZZ, tt, 0.25, pz[k] + 12, 84)
    # "pourquoi" sparkle at s=2.5 (bar 2, beat 2)
    sp = [70, 74, 77, 82] if tb < 21 else [72, 76, 79, 84]
    for k, n in enumerate(sp):
        pad.note(HARP, t0 + 2.5 + k * 0.09, 1.2, n, 70 + k * 4)

    for i in range(4):
        bar = tb + i
        c = chord_at(bar)
        v = V[c]
        bt = T(bar)
        last_bar = (i == 3)
        # --- bass
        low.note(CB, bt, 1.94, v['bass'], [92, 98, 104, 110, 116][L])
        if v['bass'] < 36:
            low.note(CB, bt, 1.94, v['bass'] + 12, [80, 86, 92, 98, 104][L])
        if L >= 1:
            low.note(TUBA, bt, 1.9, v['bass'] if v['bass'] >= 34 else v['bass'] + 12, [0, 78, 88, 98, 108][L])
        low.ramp(CB, bt, bt + 1.9, 104, 124)
        low.ramp(TUBA, bt, bt + 1.9, 100, 124)
        # --- ostinato strings (8ths)
        base = [72, 82, 90, 98, 104][L]
        for k in range(8):
            tt = bt + k * 0.25
            vel = base + (12 if k % 2 == 0 else -4) + (6 if k == 0 else 0)
            ost.note(OSTR, jit(tt), 0.21, v['ost'][k], vj(vel))
            ost.note(PIZZ, jit(tt), 0.2, v['ost'][k], vj(vel - 22))
            if L >= 2:
                ost.note(OSTR, jit(tt), 0.2, v['ost'][k] + 12, vj(vel - (16 if L == 2 else 8)))
            if L >= 3:
                ost.note(OSTR, jit(tt), 0.2, v['ost'][k] - 12, vj(vel - 10))
        # --- taiko
        pat = [P_SPARSE, P_MID, P_MID, P_FULL, P_FULL][L]
        for idx, n, vel in pat:
            if last_bar and idx >= 8:
                continue
            if i == 0 and idx == 0:
                continue  # impact already there
            perc.note(TAIKO, jit(S16(bar, idx), 0.004), 0.5, n, vj(vel * [0.9, 0.94, 0.97, 1.0, 1.0][L]))
        if last_bar:   # fill
            for k in range(8):
                perc.note(TAIKO, S16(bar, 8 + k), 0.3, 45 if k % 2 else 38, 86 + k * 5.5)
        # --- timpani
        if i > 0:
            if L == 0 and i == 2 or L >= 1:
                perc.note(TIMP, bt, 1.2, v['timp'], [100, 104, 108, 114, 118][L])
        if L >= 2 and not last_bar:
            perc.note(TIMP, S16(bar, 14), 0.2, v['timp'], 82)
            perc.note(TIMP, S16(bar, 15), 0.2, v['timp'], 94)
        if L >= 3:
            perc.note(TIMP, bt + 1.0, 0.8, v['timp'], 96)
        if last_bar:   # roll into next section
            nxt = chord_at(bar + 1)
            rn = {'Dm': 45, 'Em': 47, 'C': 43}.get(nxt, 45)
            for k, tt in enumerate(np.arange(bt + 1.5, bt + 1.99, 0.0625)):
                perc.note(TIMP, tt, 0.2, rn, 74 + k * 6.5)
        # --- ticking hats
        if L >= 1:
            for k in range(16):
                if last_bar and k >= 12:
                    continue
                hv = [0, 40, 46, 54, 60][L] + (16 if k % 4 == 2 else (6 if k % 2 == 0 else 0))
                perc.note(DR, jit(S16(bar, k), 0.003), 0.05, 42, vj(hv, 4))
        # --- crash accents
        if L == 4 and i == 2:
            perc.note(DR, bt, 2.5, 57, 104)
        if L >= 3 and i in (1, 2, 3):
            perc.note(DR, bt, 0.3, 36, 108)
        # --- strings pad
        if L >= 1:
            for n in v['pad']:
                pad.note(PSTR, bt, 1.95, n, [0, 62, 74, 86, 96][L])
            if L >= 3:
                pad.note(PSTR, bt, 1.95, v['pad'][0] + 24, 80)
            pad.ramp(PSTR, bt, bt + 1.9, 92, 124)
        # --- choir (starts a touch early: slow attack)
        if L >= 2:
            for n in v['choir']:
                pad.note(CHOIR, max(0, bt - 0.12), 2.02, n, [0, 0, 84, 98, 112][L])
                if L >= 3:
                    pad.note(CHOIR, max(0, bt - 0.12), 2.02, n + 12, [0, 0, 0, 84, 100][L])
            pad.ramp(CHOIR, bt, bt + 1.9, 96, 126)
        # --- brass chords
        if L >= 1:
            notes = v['brass'] + ([v['pad'][3]] if L >= 2 else [])
            for n in notes:
                mel.note(BRASS, bt, 1.9, n, [0, 72, 84, 96, 106][L])
            mel.ramp(BRASS, bt, bt + 0.25, 124, 84)
            mel.ramp(BRASS, bt + 0.25, bt + 1.9, 84, 124)
        # --- bells (last theme)
        if L == 4:
            perc.note(BELL, bt, 2.5, v['pad'][0] + 12, 96)
            perc.note(BELL, bt, 2.5, v['pad'][1] + 12, 84)
        # --- harp gliss into next section
        if last_bar:
            sc = [57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 74, 76] if tb < 17 else [59, 60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 78]
            for k, n in enumerate(sc):
                pad.note(HARP, bt + 1.5 + k * 0.04, 0.6, n, 62 + k * 4)
    # snare roll into last theme
    if L == 3:
        for k, tt in enumerate(np.arange(t0 + 7.0, t0 + 7.99, 0.0625)):
            perc.note(DR, tt, 0.1, 38, 40 + k * 5)

    # --- melody
    if L == 0:
        hp = {0: [57, 62], 1: [58, 62], 2: [57, 60], 3: [55, 60]}
        for i in range(4):
            for n in hp[i]:
                mel.note(HORN, T(tb + i), 1.92, n, 74)
        mel.note(HORN, T(tb + 3, 3), 0.95, 64, 80)
    else:
        key = {1: 'A', 2: 'B', 3: 'A8', 4: 'B'}[L]
        tr = 2 if L == 4 else 0
        for n, sb, db in MEL[key]:
            tt = t0 + sb * BEAT
            dd = db * BEAT * 0.96
            n += tr
            if L == 1:
                mel.note(HORN, tt, dd, n, 108)
                mel.note(HORN, tt, dd, n - 12, 92)
            elif L == 2:
                mel.note(TPT, tt, dd, n, 104)
                mel.note(HORN, tt, dd, n - 12, 112)
            elif L == 3:
                mel.note(TPT, tt, dd, n, 112)
                mel.note(HORN, tt, dd, n - 12, 114)
                mel.note(HISTR, tt, dd, n, 100)
                mel.note(HISTR, tt, dd, n + 12, 88)
            else:
                mel.note(TPT, tt, dd, n, 120)
                mel.note(TPT, tt, dd, n - 12, 100)
                mel.note(HORN, tt, dd, n - 12, 120)
                mel.note(HISTR, tt, dd, n, 108)
                mel.note(HISTR, tt, dd, n + 12, 96)

# snare roll + timpani into outro (bar 24 last beats)
for k, tt in enumerate(np.arange(47.0, 47.99, 0.0625)):
    perc.note(DR, tt, 0.1, 38, 44 + k * 4.8)

# ================================================================ OUTRO (bars 25-29, 48-58 s)
def tutti(t, dur, chord, extra_top, vel=118, choir_vel=116):
    v = V[chord]
    low.note(CB, t, dur, v['bass'], 120)
    low.note(CB, t, dur, v['bass'] - 12 if v['bass'] - 12 >= 28 else v['bass'], 112)
    low.note(TUBA, t, dur, v['bass'], 114)
    low.ramp(CB, t, t + min(dur, 1.9), 112, 127)
    low.ramp(TUBA, t, t + min(dur, 1.9), 108, 127)
    for n in v['pad'] + [v['pad'][0] + 24, v['pad'][1] + 24]:
        pad.note(PSTR, t, dur, n, 104)
    for n in v['choir']:
        pad.note(CHOIR, max(0, t - 0.1), dur + 0.1, n, choir_vel)
        pad.note(CHOIR, max(0, t - 0.1), dur + 0.1, n + 12, choir_vel - 12)
    for n in v['brass'] + [v['pad'][3]]:
        mel.note(BRASS, t, dur, n, vel)
    for n in extra_top:
        mel.note(TPT, t, dur, n, vel)
        mel.note(HORN, t, dur, n - 12, vel)
        mel.note(HISTR, t, dur, n, 104)
        mel.note(HISTR, t, dur, n + 12, 92)


# bar 25 : C  (48-50)
impact(48.0, 'C', 1.0)
tutti(48.0, 1.95, 'C', [76, 79])
perc.note(BELL, 48.0, 3, 72, 104); perc.note(BELL, 48.0, 3, 79, 96)
for tt, vel in [(49.0, 110), (49.5, 114)]:
    perc.note(TAIKO, tt, 0.6, 38, vel)
for k, tt in enumerate(np.arange(49.5, 49.99, 0.0625)):
    perc.note(TIMP, tt, 0.2, 45, 76 + k * 6)
for ch in (PSTR, CHOIR):
    pad.ramp(ch, 48.0, 49.9, 100, 127)
mel.ramp(BRASS, 48.0, 48.3, 127, 92); mel.ramp(BRASS, 48.3, 49.9, 92, 127)
# bar 26 : D  (50-52)
impact(50.0, 'D', 0.96)
tutti(50.0, 1.95, 'D', [78, 81])
perc.note(BELL, 50.0, 3, 74, 104); perc.note(BELL, 50.0, 3, 81, 96)
perc.note(TAIKO, 51.0, 0.6, 38, 112)
for k, tt in enumerate(np.arange(51.25, 51.99, 0.125)):
    perc.note(TAIKO, tt, 0.3, 45 if k % 2 else 38, 96 + k * 5)
for k, tt in enumerate(np.arange(51.0, 51.99, 0.0625)):
    perc.note(DR, tt, 0.1, 38, 44 + k * 4.8)
for k, tt in enumerate(np.arange(51.5, 51.99, 0.0625)):
    perc.note(TIMP, tt, 0.2, 47, 78 + k * 6)
for k, n in enumerate([59, 61, 63, 64, 66, 68, 69, 71, 73, 75, 76, 78]):
    pad.note(HARP, 51.5 + k * 0.04, 0.6, n, 64 + k * 4)
for ch in (PSTR, CHOIR):
    pad.ramp(ch, 50.0, 51.9, 100, 127)
mel.ramp(BRASS, 50.0, 50.3, 127, 92); mel.ramp(BRASS, 50.3, 51.9, 92, 127)
# bar 27 : E major (52-54)
impact(52.0, 'E', 1.0)
tutti(52.0, 1.95, 'E', [80, 83])
perc.note(BELL, 52.0, 3, 76, 108); perc.note(BELL, 52.0, 3, 83, 100)
for tt, vel in [(52.5, 100), (53.0, 112), (53.5, 116)]:
    perc.note(TAIKO, tt, 0.6, 38, vel)
for k, tt in enumerate(np.arange(53.5, 53.99, 0.125)):
    perc.note(TAIKO, tt, 0.3, 45 if k % 2 else 38, 110 + k * 5)
for k, (tt, n) in enumerate(zip([53.0, 53.25, 53.5, 53.75], [76, 80, 83, 88])):
    perc.note(BELL, tt, 2.0, n, 96 + k * 6)
    pad.note(HARP, tt, 1.0, n, 96)
    pad.note(HARP, tt + 0.125, 1.0, [80, 83, 88, 92][k], 84)
for k, tt in enumerate(np.arange(53.0, 53.99, 0.0625)):
    perc.note(TIMP, tt, 0.2, 40, 70 + k * 3.6)
    perc.note(DR, tt, 0.1, 38, 46 + k * 4.8)
for ch in (PSTR, CHOIR):
    pad.ramp(ch, 52.0, 53.9, 100, 127)
mel.ramp(BRASS, 52.0, 52.3, 127, 94); mel.ramp(BRASS, 52.3, 53.9, 94, 127)
# bar 28 : FINAL HIT (54) + fermata until 56.4
impact(54.0, 'E', 1.0)
perc.note(TAIKO, 54.0, 2.0, 31, 127)
tutti(54.0, 2.4, 'E', [76, 80, 83, 88], vel=124, choir_vel=122)
for n in [64, 71, 76, 83, 88]:
    perc.note(BELL, 54.0, 4, n, 112)
for ch in (PSTR, CHOIR):
    pad.ramp(ch, 54.0, 54.2, 127, 127)
    pad.ramp(ch, 55.2, 56.4, 127, 86)
mel.ramp(BRASS, 54.0, 54.2, 127, 127); mel.ramp(BRASS, 55.2, 56.4, 127, 90)
mel.ramp(TPT, 55.2, 56.4, 127, 90); mel.ramp(HORN, 55.2, 56.4, 127, 92)
low.ramp(CB, 54.0, 54.2, 127, 127); low.ramp(CB, 55.2, 56.4, 127, 96)

print('rendering stems…', flush=True)
stems = {s.name: s.render() for s in (perc, low, ost, pad, mel)}
N = len(stems['perc'])
tt_all = np.arange(N) / SR

# ================================================================ numpy synth layers
def butter(x, kind, fc, order=2):
    sos = signal.butter(order, fc, kind, fs=SR, output='sos')
    return signal.sosfilt(sos, x, axis=0)


def lowpass(x, fc, order=2): return butter(x, 'lowpass', fc, order)
def highpass(x, fc, order=2): return butter(x, 'highpass', fc, order)
def bandpass(x, lo, hi, order=2): return butter(x, 'bandpass', [lo, hi], order)


def saw_add(f, t, fmax=6000, phase=0.0):
    """band-limited saw by additive synthesis"""
    k = np.arange(1, max(2, int(fmax / f)) + 1)
    x = np.zeros_like(t)
    for h in k:
        x += np.sin(2 * np.pi * f * h * t + phase * h) / h
    return x * (2 / np.pi)


def place(buf, x, t, gain=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]; i = 0
    j = min(len(buf), i + len(x))
    buf[i:j] += x[:j - i] * gain


def st(x, pan=0.0):
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l, x * r], 1) * np.sqrt(2)


def sub_boom(dur=2.6, f_start=110, f_end=40, tau_f=0.07, tau_a=0.75, drive=2.2):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f_end + (f_start - f_end) * np.exp(-t / tau_f)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / tau_a)
    x = np.tanh(x * drive) / np.tanh(drive)
    nb = lowpass(np.random.randn(n) * np.exp(-t / 0.035), 500) * 1.6
    ck = highpass(np.random.randn(n) * np.exp(-t / 0.004), 2500) * 0.35
    y = x + nb + ck
    y *= np.minimum(t / 0.002, 1)
    return st(y)


def braam(midi, dur=2.6):
    f = 440 * 2 ** ((midi - 69) / 12)
    n = int(dur * SR); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for c in range(2):
        x = np.zeros(n)
        for det in ([-0.14, -0.05, 0.03, 0.11] if c == 0 else [-0.11, -0.03, 0.05, 0.14]):
            x += saw_add(f * 2 ** (det / 12), t, 5000, phase=np.random.rand() * 6.28)
        x += 0.9 * saw_add(f / 2, t, 3000, phase=np.random.rand() * 6.28)
        x += 0.45 * saw_add(f * 1.5, t, 5000, phase=np.random.rand() * 6.28)
        dark = lowpass(x, 320, 2)
        bright = lowpass(x, 2600, 2)
        be = np.minimum(t / 0.06, 1) * np.exp(-t / 0.8)
        growl = 1 + 0.25 * np.sin(2 * np.pi * 27 * t) * np.exp(-t / 0.6)
        y = (dark * 1.2 + bright * be * 0.9) * growl
        amp = np.minimum(t / 0.025, 1) * np.exp(-t / 1.0) * np.minimum((dur - t) / 0.2, 1)
        out[:, c] = np.tanh(y * amp * 0.55)
    return out


def riser(dur, strength=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    out = np.zeros((n, 2))
    bands = [(180, 360), (360, 720), (720, 1440), (1440, 2880), (2880, 5760), (5760, 11000)]
    for c in range(2):
        nz = np.random.randn(n)
        y = np.zeros(n)
        for k, (lo, hi) in enumerate(bands):
            cen = (k + 0.5) / len(bands)
            g = np.exp(-((u * 1.15 - cen) / 0.3) ** 2)
            y += bandpass(nz, lo, hi) * g
        y *= u ** 2.4
        out[:, c] = y
    f = 98 * 2 ** (2.0 * u ** 1.6)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.5 * np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR)
    trem = 0.55 + 0.45 * np.sin(2 * np.pi * np.cumsum(5 + 22 * u ** 2) / SR)
    tone = tone * trem * u ** 2.2 * 0.22
    out += tone[:, None]
    out *= np.minimum((dur - t) / 0.012, 1)[:, None]
    return out * strength


def whoosh(dur=0.7, lo=300, hi=5000, peak=0.62):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    nz = np.random.randn(n)
    a = bandpass(nz, lo, lo * 3); b = bandpass(nz, hi / 3, hi)
    y = a * (1 - u) + b * u
    env = np.exp(-((u - peak) / 0.2) ** 2)
    y *= env
    pan = -0.8 + 1.6 * u
    l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
    return np.stack([y * l, y * r], 1)


def pop(freq, dur=0.09):
    n = int(dur * SR); t = np.arange(n) / SR
    f = freq * (1 + 0.5 * np.exp(-t / 0.008))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.022)
    x += 0.3 * highpass(np.random.randn(n) * np.exp(-t / 0.003), 4000)
    return st(x * np.minimum(t / 0.001, 1))


_spic_cache = {}
def spic(midi, dur=0.2):
    if midi in _spic_cache:
        return _spic_cache[midi]
    f = 440 * 2 ** ((midi - 69) / 12)
    n = int(dur * SR); t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for c in range(2):
        d = 1.004 if c == 0 else 0.996
        x = saw_add(f * d, t, 7000, phase=0.3 + c) + 0.7 * saw_add(f * 2 * d, t, 7000, phase=1.1 + c) + 0.5 * np.sign(np.sin(2 * np.pi * f / 2 * t))
        dark = lowpass(x, 900); bright = bandpass(x, 900, 5200)
        y = dark + bright * np.exp(-t / 0.03) * 1.6
        amp = (1 - np.exp(-t / 0.003)) * np.exp(-t / 0.055) * np.minimum((dur - t) / 0.01, 1)
        out[:, c] = y * amp
    _spic_cache[midi] = out
    return out


def crash_sample():
    s = Stem('crash1')
    s.ev.append((0.0, 0, mido.Message('program_change', channel=9, program=0)))
    s.note(9, 0.05, 3.0, 49, 120); s.note(9, 0.05, 3.0, 57, 110)
    x = s.render()[:int(2.6 * SR)]
    x = x[int(0.05 * SR):]
    r = x[::-1].copy()
    n = len(r); t = np.arange(n) / SR
    r *= (np.minimum(t / 0.6, 1) ** 2)[:, None]
    return highpass(r, 500)

fx_rev = np.zeros((N, 2))
RC = crash_sample()
for th, g in [(8, 1.0), (16, .8), (24, .8), (32, .9), (40, .95), (48, 1.0), (52, .9), (54, 1.0)]:
    place(fx_rev, RC, th - len(RC) / SR - 0.01, g)

fx_boom = np.zeros((N, 2)); fx_braam = np.zeros((N, 2)); fx_rise = np.zeros((N, 2))
fx_whoosh = np.zeros((N, 2)); fx_pop = np.zeros((N, 2)); fx_spic = np.zeros((N, 2)); fx_sub = np.zeros((N, 2))

boom = sub_boom()
boom_big = sub_boom(dur=3.2, f_start=120, f_end=36, tau_a=1.0)
for t, g in [(0.5, .45), (1.0, .55), (1.5, .78), (5.0, .6)]:
    place(fx_boom, boom, t, g)
for tb in THEME_BARS:
    place(fx_boom, boom_big, T(tb), 1.0)
    place(fx_boom, boom, T(tb) + 1.0, 0.42)
for t, g in [(48, 1.0), (50, .85), (52, 1.0), (54, 1.1)]:
    place(fx_boom, boom_big, t, g)

for tb in THEME_BARS:
    place(fx_braam, braam(38 if tb < 21 else 40), T(tb), 1.0)
for t, m, g in [(48, 36, 1.0), (50, 38, .9), (52, 40, 1.0), (54, 40, 1.1)]:
    place(fx_braam, braam(m, 3.0 if t == 54 else 2.6), t, g)

place(fx_rise, riser(2.25, 1.0), 5.5)
for tb in THEME_BARS[1:]:
    place(fx_rise, riser(1.5, 0.8), T(tb) - 1.5)
place(fx_rise, riser(1.75, 1.0), 48 - 1.75)
place(fx_rise, riser(1.0, 0.7), 51.0)
place(fx_rise, riser(1.0, 0.9), 53.0)

for tb in THEME_BARS:
    place(fx_whoosh, whoosh(0.7), T(tb) + 0.42)          # zoom-through (peak ~ s=0.85)
    place(fx_whoosh, whoosh(0.45, 500, 7000, 0.7), T(tb) - 0.42, 0.8)  # bands closing
place(fx_whoosh, whoosh(0.4, 400, 6000), 2.3, 0.8)       # intro lines exit
place(fx_whoosh, whoosh(0.4, 400, 6000), 3.8, 0.7)
place(fx_whoosh, whoosh(0.5, 500, 7000, 0.7), 47.6, 0.9)
place(fx_whoosh, whoosh(0.6, 400, 6000, 0.7), 51.55, 0.9)  # cards collapse

for tb in THEME_BARS:
    fr = [698.5, 880.0, 1174.7] if tb < 21 else [784.0, 987.8, 1318.5]
    for k in range(3):
        place(fx_pop, pop(fr[k]), T(tb) + 1.5 + 0.25 * k)

# synth spiccato 16ths
SP = [0, 0, 7, 0, 12, 0, 7, 0, 0, 0, 7, 0, 12, 7, 12, 7]
for bar in range(5, 25):
    c = chord_at(bar); L = level_of(bar)
    root = V[c]['bass'] + (12 if V[c]['bass'] < 36 else 0) + 12
    for k in range(16):
        acc = 1.0 if k % 4 == 0 else (0.72 if k % 2 == 0 else 0.55)
        place(fx_spic, spic(root + SP[k]), S16(bar, k), acc * [0.55, 0.7, 0.82, 0.94, 1.0][L])

# sub sine following the bass
for bar in range(5, 29):
    c = chord_at(bar)
    b = V[c]['bass']
    f = 440 * 2 ** ((b - 69) / 12)
    if f < 42:
        f *= 2
    dur = 1.96 if bar < 28 else 2.5
    n = int(dur * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)) * np.minimum(t / 0.03, 1) * np.minimum((dur - t) / 0.08, 1)
    place(fx_sub, st(x), T(bar), 1.0)

# ================================================================ reverb + mix
def make_ir(rt=2.9, length=3.6, predelay=0.022):
    n = int(length * SR); t = np.arange(n) / SR
    ir = np.zeros((n, 2))
    for c in range(2):
        nz = np.random.randn(n)
        lo = lowpass(nz, 500); mid = bandpass(nz, 500, 3200); hi = highpass(nz, 3200)
        ir[:, c] = lo * np.exp(-6.91 * t / (rt * 1.1)) + mid * np.exp(-6.91 * t / rt) + 0.55 * hi * np.exp(-6.91 * t / (rt * 0.42))
    ir *= np.minimum(t / 0.015, 1)[:, None]
    ir = np.vstack([np.zeros((int(predelay * SR), 2)), ir])
    ir /= np.sqrt((ir ** 2).sum(axis=0)).mean()
    return ir


IR = make_ir()


def rev(x, wet):
    y = np.stack([signal.fftconvolve(x[:, c], IR[:, c])[:len(x)] for c in (0, 1)], 1)
    return x + wet * y


def rms_db(x, t0=32.0, t1=48.0):
    seg = x[int(t0 * SR):int(t1 * SR)]
    return 20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12)


def pk_db(x):
    return 20 * np.log10(np.abs(x).max() + 1e-12)


layers = {
    'perc': (rev(stems['perc'], 0.16), -15.5),
    'low': (rev(stems['low'], 0.06), -20.5),
    'ost': (rev(stems['ost'], 0.12), -18.5),
    'pad': (rev(stems['pad'], 0.30), -19.5),
    'mel': (rev(stems['mel'], 0.22), -15.5),
    'spic': (rev(fx_spic, 0.10), -22.5),
    'sub': (fx_sub, -26.0),
}
mix = np.zeros((N, 2))
for name, (x, target) in layers.items():
    g = 10 ** ((target - rms_db(x)) / 20)
    print(f'{name:6s} rms(32-48s)={rms_db(x):6.1f} dB  peak={pk_db(x):6.1f} dB -> gain {20*np.log10(g):+5.1f} dB')
    mix += x * g
# FX by peak level
for name, x, target_pk, wet in [('boom', fx_boom, -6.5, 0.05), ('braam', fx_braam, -9.0, 0.18), ('rise', fx_rise, -11.0, 0.15),
                                ('whoosh', fx_whoosh, -15.0, 0.2), ('pop', fx_pop, -19.0, 0.25), ('revcym', fx_rev, -13.0, 0.15)]:
    x = rev(x, wet)
    g = 10 ** ((target_pk - pk_db(x)) / 20)
    print(f'{name:6s} peak={pk_db(x):6.1f} dB -> gain {20*np.log10(g):+5.1f} dB')
    mix += x * g

# pre-drop "breath": duck just before the big hits
duck = np.ones(N)
def add_duck(t_hit, depth_db, t_len):
    i0 = int((t_hit - t_len) * SR); i1 = int(t_hit * SR)
    u = np.linspace(0, 1, i1 - i0)
    duck[i0:i1] *= 10 ** (depth_db * np.sin(u * np.pi / 2) ** 2 / 20)
add_duck(8.0, -20, 0.24)
for th in [16, 24, 32, 40, 48]:
    add_duck(th, -7, 0.10)
add_duck(54.0, -10, 0.12)
mix *= duck[:, None]

mix = highpass(mix, 30, 2)
def shelf(x, fc, gain_db, kind):
    A = 10 ** (gain_db / 40); w0 = 2 * np.pi * fc / SR; al = np.sin(w0) / 2 * np.sqrt(2); c = np.cos(w0)
    if kind == 'high':
        b = [A*((A+1)+(A-1)*c+2*np.sqrt(A)*al), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-2*np.sqrt(A)*al)]
        a = [(A+1)-(A-1)*c+2*np.sqrt(A)*al, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-2*np.sqrt(A)*al]
    else:
        b = [A*((A+1)-(A-1)*c+2*np.sqrt(A)*al), 2*A*((A-1)-(A+1)*c), A*((A+1)-(A-1)*c-2*np.sqrt(A)*al)]
        a = [(A+1)+(A-1)*c+2*np.sqrt(A)*al, -2*((A-1)+(A+1)*c), (A+1)+(A-1)*c-2*np.sqrt(A)*al]
    return signal.lfilter(np.array(b) / a[0], np.array(a) / a[0], x, axis=0)
mix = shelf(mix, 70, -2.5, 'low')
mix = shelf(mix, 4200, 4.5, 'high')
mix = signal.sosfilt(signal.iirpeak(2600, 1.2, fs=SR).reshape(1, 6) if False else signal.butter(1, 18000, 'lowpass', fs=SR, output='sos'), mix, axis=0)
# level ride : keep the first themes strong, the build comes from the orchestration
shape = np.interp(tt_all, [0, 7.7, 8.0, 15.9, 16.0, 23.9, 24.0, 31.9, 32.0, 60], [1.0, 1.06, 1.33, 1.33, 1.19, 1.19, 1.09, 1.09, 1.0, 1.0])
mix *= shape[:, None]


def limiter(x, thresh=0.89, look=0.004, rel=0.12):
    env = np.abs(x).max(axis=1)
    g = np.minimum(1.0, thresh / np.maximum(env, 1e-9))
    w = int(look * SR) | 1
    g = minimum_filter1d(g, size=w, mode='nearest')
    g = uniform_filter1d(g, size=w, mode='nearest')
    # release smoothing (one-pole, only when gain rises)
    out = np.empty_like(g)
    a = np.exp(-1 / (rel * SR))
    cur = 1.0
    for i in range(len(g)):
        gi = g[i]
        cur = gi if gi < cur else a * cur + (1 - a) * gi
        out[i] = cur
    out = np.minimum(out, g)
    return x * out[:, None], out


def loud(path):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    tail = r[r.rfind('Summary:'):]
    I = float(tail.split('I:')[1].split('LUFS')[0])
    LRA = float(tail.split('LRA:')[1].split('LU')[0])
    TP = float(tail.split('Peak:')[1].split('dBFS')[0])
    return I, LRA, TP


target_lufs = -13.2
pre = 10 ** ((-12.0 - rms_db(mix, 8, 56)) / 20)
for it in range(5):
    z = mix * pre
    lo = signal.sosfiltfilt(signal.butter(2, 110, 'lowpass', fs=SR, output='sos'), z, axis=0)
    hi = z - lo
    lo = np.tanh(lo * 1.6) / 1.6                 # only the sub band is saturated
    y, gr = limiter(lo + hi)
    end = int(TOTAL * SR)
    y = y[:end].copy()
    fo = int(0.9 * SR)
    y[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    y[:int(0.01 * SR)] *= np.linspace(0, 1, int(0.01 * SR))[:, None]
    wavfile.write(os.path.join(OUT, 'music.wav'), SR, (y * 32767 * 0.94).astype(np.int16))
    I, LRA, TP = loud(os.path.join(OUT, 'music.wav'))
    print(f'iter {it}: pre={20*np.log10(pre):+.1f} dB  I={I:.1f} LUFS  LRA={LRA:.1f}  TP={TP:.1f} dBFS  maxGR={20*np.log10(gr.min()):.1f} dB')
    if abs(I - target_lufs) < 0.3:
        break
    pre *= 10 ** ((target_lufs - I) / 20)
np.save(os.path.join(OUT, 'gr.npy'), gr[::480])
print('done', len(y) / SR, 's')
