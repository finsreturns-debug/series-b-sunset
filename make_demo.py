import math, random, struct, wave, os
random.seed(7)

SR = 22050
BPM = 132
BEAT = 60.0 / BPM
BAR = 4 * BEAT
TICKS = 480

# chord -> (guitar root midi, bass root midi)
CH = {
    "Em": (52, 28),   # E3 / E1
    "C":  (48, 24),
    "Am": (45, 21),
    "B7": (47, 23),
    "G":  (43, 19),
    "D":  (50, 26),
}
# chord tones (midi) for melody-safe targets
CHT = {
    "Em": [52,55,59,64,67,71,76], "C": [48,52,55,60,64,67,72],
    "Am": [45,48,52,57,60,64,69], "B7": [47,51,54,59,63,66,71],
    "G":  [43,47,50,55,59,62,67], "D":  [50,54,57,62,66,69,74],
}

SONG = [
    ("intro",   ["Em","Em","C","B7","Em","Em","C","B7"], "intro"),
    ("verse1",  ["Em","C","Am","B7"]*2, "verse"),
    ("chorus1", ["C","G","D","Em"]*2, "chorus"),
    ("verse2",  ["Em","C","Am","B7"]*2, "verse"),
    ("chorus2", ["C","G","D","Em"]*2, "chorus"),
    ("bridge",  ["Am","Am","Em","Em","C","D","B7","B7"], "bridge"),
    ("solo",    ["C","G","D","Em"]*3, "solo"),
    ("chorus3", ["C","G","D","Em"]*4, "chorus"),
    ("outro",   ["Em","C","B7","Em"], "outro"),
    ("end",     ["Em"], "end"),
]

VERSE = {
 0: [(0,0.5,71),(0.5,0.5,69),(1,1.0,67),(2,0.5,69),(2.5,0.5,71),(3,1.0,76)],
 1: [(0,1.5,74),(1.5,0.5,72),(2,0.5,71),(2.5,0.5,69),(3,1.0,67)],
 2: [(0,0.5,69),(0.5,0.5,71),(1,1.0,72),(2,1.0,74),(3,1.0,72)],
 3: [(0,1.0,71),(1,0.5,75),(1.5,0.5,78),(2,2.0,76)],
}
CHORUS = {
 0: [(0,0.5,72),(0.5,0.5,72),(1,1.0,74),(2,0.5,72),(2.5,0.5,71),(3,1.0,69)],
 1: [(0,0.5,71),(0.5,0.5,71),(1,1.0,74),(2,2.0,71)],
 2: [(0,0.5,74),(0.5,0.5,74),(1,1.0,76),(2,0.5,74),(2.5,0.5,72),(3,1.0,71)],
 3: [(0,2.0,71),(2,1.0,69),(3,1.0,67)],
}
BRIDGE = {
 0: [(0,2.0,69),(2,1.5,71)], 1: [(0,2.0,72),(2,1.5,71)],
 2: [(0,2.0,67),(2,1.5,64)], 3: [(0,3.0,64)],
 4: [(0,3.0,72)], 5: [(0,3.0,74)],
 6: [(0,2.0,71),(2,1.5,75)], 7: [(0,3.0,71)],
}
SOLO_PAT = [
 [(0,0.5,76),(0.5,0.5,79),(1,0.5,81),(1.5,0.5,79),(2,1.0,76),(3,0.5,74),(3.5,0.5,76)],
 [(0,0.5,74),(0.5,0.5,72),(1,1.0,71),(2,0.5,72),(2.5,0.5,74),(3,1.0,79)],
 [(0,0.5,76),(0.5,0.5,74),(1,0.5,72),(1.5,0.5,71),(2,1.0,74),(3,1.0,79)],
 [(0,2.0,81),(2,0.5,79),(2.5,0.5,76),(3,1.0,74)],
]
OUTRO = {
 0: [(0,1.0,76),(1,1.0,74),(2,1.0,71),(3,1.0,67)],
 1: [(0,2.0,72),(2,1.0,71),(3,1.0,69)],
 2: [(0,2.0,71),(2,1.0,75),(3,1.0,78)],
 3: [(0,4.0,76)],
}

def melody(style, b, chord):
    if style == "verse":  return VERSE.get(b % 4, [])
    if style == "chorus": return CHORUS.get(b % 4, [])
    if style == "bridge": return BRIDGE.get(b, [])
    if style == "solo":   return SOLO_PAT[b % 4]
    if style == "outro":  return OUTRO.get(b, [])
    if style == "intro":  return VERSE.get(b % 4, []) if b >= 4 else []
    if style == "end":    return [(0,4.0,76)]
    return []

# ---------- build event model ----------
bars = []          # (section, style, chord, bar_index_in_section)
for name, chords, style in SONG:
    for i, c in enumerate(chords):
        bars.append((name, style, c, i))

NOTE = []   # (start_beat_abs, dur_beats, midi, instr, vel)
DRUM = []   # (start_beat_abs, kind, vel)

total_beat = 0.0
for idx, (name, style, chord, b) in enumerate(bars):
    g, bmid = CH[chord]
    if style == "intro":
        # arpeggio 8ths: root, 5th, oct, 5th
        seq = [g, g+7, g+12, g+7]
        for k in range(8):
            NOTE.append((total_beat + k*0.5, 0.45, seq[k % 4], "gtr", 55))
        if b >= 4:
            DRUM.append((total_beat, "kick", 90))
            DRUM.append((total_beat + 2*BEAT/1 if False else total_beat + 2, "snare", 70))
        if b >= 6:
            for k in range(8):
                DRUM.append((total_beat + k*0.5, "hat", 45))
    elif style in ("verse",):
        for k in range(8):
            NOTE.append((total_beat + k*0.5, 0.22, g, "gtr", 70))
            NOTE.append((total_beat + k*0.5, 0.22, g+7, "gtr", 62))
        for k in range(8):
            NOTE.append((total_beat + k*0.5, 0.45, bmid if k % 4 else bmid, "bass", 95))
        DRUM += [(total_beat, "kick", 105), (total_beat+2, "kick", 95),
                 (total_beat+1, "snare", 100), (total_beat+3, "snare", 100)]
        for k in range(8): DRUM.append((total_beat + k*0.5, "hat", 45))
    elif style in ("chorus",):
        NOTE.append((total_beat, 3.9, g, "gtr", 88))
        NOTE.append((total_beat, 3.9, g+7, "gtr", 80))
        NOTE.append((total_beat, 3.9, g+12, "gtr", 70))
        for k in range(4): DRUM.append((total_beat + k*0.5, "hat", 40))
        for k in range(4): DRUM.append((total_beat + k*0.5+0.25, "hat", 34))
        DRUM += [(total_beat, "kick", 112), (total_beat+2, "kick", 100),
                 (total_beat+1, "snare", 108), (total_beat+3, "snare", 108)]
        for k in range(8):
            NOTE.append((total_beat + k*0.5, 0.45, bmid if k % 8 < 6 else bmid+7, "bass", 100))
    elif style == "bridge":
        NOTE.append((total_beat, 3.8, g, "gtr", 60))
        NOTE.append((total_beat, 3.8, g+7, "gtr", 55))
        for k in range(4): NOTE.append((total_beat + k*0.5, 0.45, bmid, "bass", 85))
        DRUM += [(total_beat, "kick", 100), (total_beat+2, "snare", 95)]
        for k in range(4): DRUM.append((total_beat + k*0.25, "hat", 30))
    elif style == "solo":
        NOTE.append((total_beat, 3.8, g, "gtr", 82))
        NOTE.append((total_beat, 3.8, g+7, "gtr", 74))
        for k in range(8): NOTE.append((total_beat + k*0.5, 0.45, bmid, "bass", 100))
        DRUM += [(total_beat, "kick", 112), (total_beat+2, "kick", 100),
                 (total_beat+1, "snare", 108), (total_beat+3, "snare", 108)]
        for k in range(8): DRUM.append((total_beat + k*0.5, "hat", 42))
    elif style == "outro":
        for k in range(8):
            NOTE.append((total_beat + k*0.5, 0.45, [g, g+7, g+12, g+7][k % 4], "gtr", 60))
            NOTE.append((total_beat + k*0.5, 0.45, bmid, "bass", 85))
        DRUM += [(total_beat, "kick", 105), (total_beat+2, "snare", 95)]
        for k in range(8): DRUM.append((total_beat + k*0.5, "hat", 35))
    elif style == "end":
        NOTE.append((total_beat, 7.5, g, "gtr", 95))
        NOTE.append((total_beat, 7.5, g+7, "gtr", 85))
        NOTE.append((total_beat, 7.5, g+12, "gtr", 75))
        NOTE.append((total_beat, 7.5, bmid, "bass", 110))
        DRUM.append((total_beat, "crash", 110))
        DRUM.append((total_beat, "kick", 115))
    if style in ("chorus", "solo"):
        if b == 0: DRUM.append((total_beat, "crash", 95))
    for st, du, p in melody(style, b, chord):
        NOTE.append((total_beat + st, du, p, "lead", 90))
    total_beat += 4.0

TOTAL_BEATS = total_beat
DUR = TOTAL_BEATS * BEAT
print("bars", len(bars), "beats", TOTAL_BEATS, "duration %.1fs" % DUR)

# ---------- MIDI ----------
def vlq(n):
    out = [n & 0x7F]; n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80); n >>= 7
    return bytes(reversed(out))

def track_chunk(events):
    data = b""; last = 0
    for tick, msg in sorted(events, key=lambda e: (e[0], e[1][0])):
        data += vlq(tick - last) + msg; last = tick
    data += vlq(0) + b"\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + data

tracks = []
# tempo track
us = int(round(60_000_000 / BPM))
tempo = [(0, b"\xff\x51\x03" + us.to_bytes(3, "big")), (0, b"\xff\x58\x04\x04\x02\x18\x08")]
tracks.append(track_chunk(tempo))

def note_track(ch, prog, notes):
    ev = [(0, bytes([0xC0 | ch, prog]))]
    for t, d, p, v in notes:
        a = int(round(t * TICKS)); b2 = int(round((t + d) * TICKS))
        ev.append((a, bytes([0x90 | ch, p, v])))
        ev.append((b2, bytes([0x80 | ch, p, 0])))
    return track_chunk(ev)

tracks.append(note_track(1, 34, [(t, d, p, v) for (t, d, p, i, v) in NOTE if i == "bass"]))
tracks.append(note_track(2, 30, [(t, d, p, v) for (t, d, p, i, v) in NOTE if i == "gtr"]))
tracks.append(note_track(3, 29, [(t, d, p, v) for (t, d, p, i, v) in NOTE if i == "lead"]))
# drums ch 9: 36 kick, 38 snare, 42 hat, 49 crash
dmap = {"kick": 36, "snare": 38, "hat": 42, "crash": 49}
dev = []
for t, kind, v in DRUM:
    a = int(round(t * TICKS))
    dev.append((a, bytes([0x99, dmap[kind], v])))
    dev.append((a + 40, bytes([0x89, dmap[kind], 0])))
tracks.append(track_chunk(dev))

mid = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), TICKS) + b"".join(tracks)
open("/home/maison/dossiers/equipe-gains/livraisons/tsk-rb1r2q5s/series-b-sunset.mid", "wb").write(mid)
print("midi bytes", len(mid))

# ---------- WAV render ----------
N = int(DUR * SR) + SR
buf = [0.0] * N

def env(i, n, a=0.01, r=0.05):
    A = max(1, int(a * SR)); R = max(1, int(r * SR))
    if i < A: return i / A
    if i > n - R: return max(0.0, (n - i) / R)
    return 1.0

def add(start_beat, dur_beats, freq, amp, kind):
    st = int(start_beat * BEAT * SR); n = int(dur_beats * BEAT * SR)
    if st >= N: return
    n = min(n, N - st)
    ph = 0.0; inc = freq / SR
    if kind == "bass":
        for i in range(n):
            ph += inc
            x = (ph % 1.0)
            s = (2*x-1) * 0.6 + math.sin(2*math.pi*ph)*0.4
            buf[st+i] += amp * s * env(i, n, 0.005, 0.03)
    elif kind == "gtr":
        for i in range(n):
            ph += inc
            x = (ph % 1.0) * 2 - 1
            s = x*0.7 + math.sin(2*math.pi*ph*2)*0.2 + math.sin(2*math.pi*ph*3)*0.1
            s = s / (1 + abs(s)) * 1.6
            buf[st+i] += amp * s * env(i, n, 0.004, 0.04)
    elif kind == "lead":
        for i in range(n):
            vib = 1 + 0.006 * math.sin(2*math.pi*5.2*i/SR)
            ph += inc * vib
            x = (ph % 1.0) * 2 - 1
            s = x*0.55 + math.sin(2*math.pi*ph)*0.45
            buf[st+i] += amp * s * env(i, n, 0.012, 0.06)
    elif kind == "kick":
        n = min(int(0.30*SR), N-st); ph = 0.0
        for i in range(n):
            f = 120 * math.exp(-i/(0.045*SR)) + 45
            ph += f/SR
            s = math.sin(2*math.pi*ph) * math.exp(-i/(0.10*SR))
            buf[st+i] += amp * s
    elif kind == "snare":
        n = min(int(0.20*SR), N-st); ph = 0.0
        for i in range(n):
            ph += 185/SR
            noise = random.uniform(-1, 1)
            s = 0.55*noise + 0.45*math.sin(2*math.pi*ph)
            buf[st+i] += amp * s * math.exp(-i/(0.055*SR))
    elif kind == "hat":
        n = min(int(0.06*SR), N-st); prev = 0.0
        for i in range(n):
            noise = random.uniform(-1, 1)
            hp = noise - prev; prev = noise
            buf[st+i] += amp * hp * math.exp(-i/(0.015*SR))
    elif kind == "crash":
        n = min(int(1.6*SR), N-st); prev = 0.0
        for i in range(n):
            noise = random.uniform(-1, 1)
            hp = noise - prev; prev = noise
            buf[st+i] += amp * hp * math.exp(-i/(0.35*SR))

GAIN = {"bass": 0.16, "gtr": 0.11, "lead": 0.15, "kick": 0.42, "snare": 0.22, "hat": 0.09, "crash": 0.20}
for t, d, p, ins, v in NOTE:
    add(t, d, 440.0 * 2**((p-69)/12), GAIN[ins] * (v/100.0), ins)
for t, kind, v in DRUM:
    add(t, 0.2, 60, GAIN[kind] * (v/100.0), kind)

peak = max(abs(x) for x in buf) or 1.0
k = 0.95 / peak
out = bytearray()
for x in buf:
    s = x * k
    s = s / (1 + abs(s) * 0.15)
    out += struct.pack("<h", int(max(-1, min(1, s)) * 32000))
w = wave.open("/home/maison/dossiers/equipe-gains/livraisons/tsk-rb1r2q5s/series-b-sunset-demo.wav", "wb")
w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(bytes(out)); w.close()
print("wav %.1f MB" % (len(out)/1e6))
