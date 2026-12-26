import cmath, math, random, sys
from array import array
from functools import partial, reduce
from itertools import accumulate, cycle, repeat
from operator import add, mul

import pygame

RATE = 22050

# Music pitches are semitones above A, and chord roots are degrees of the natural minor scale.
SCALE = 0, 2, 3, 5, 7, 8, 10
KEYS = 0, 3, -2, 5
# Four chords of two bars each.
CHORDS = (0, 5, 3, 4), (0, 6, 5, 4), (0, 2, 6, 3)

# One character per sixteenth, '.' for a rest. Bass digits are scale degrees above the root,
# the others pick a note of TRIAD.
BASS = '0.....0...0.....', '0..0..0...0...4.', '..0...0...0...7.'
FAST_BASS = '.000.000.000.070', '0.00.00.0.00.04.', '.0.00.0..0.00.7.'
# The arpeggios of 12 drift against the bar of 16.
ARPS = '0.....2...1...3.', '0..2..1..3..', '0.2.1.3.2.4.1.3.', '3..1..2..4..'
BELLS = {3: '......3.......2.', 4: '..4...3...4...2.', 5: '2.4..3..4.2..3.4'}
TRIAD = 0, 2, 4, 7, 9

# Hz of A, seconds, peak volume, decay per second and loudness of each harmonic.
TONES = {
    'bass': (55, 0.3, 0.2, 7, (1, 0.7, 0.4, 0.2)),
    'arp': (220, 0.45, 0.09, 8, (1, 0.35, 0.2, 0.08)),
    'bell': (440, 0.6, 0.06, 6, (1, 0, 0, 0.35)),
    'graze': (880, 0.14, 0.16, 18, (1, 0.25)),
}
# Channels per voice, enough for each note to finish before its channel comes up again.
CHANNELS = {'kick': 1, 'bass': 3, 'arp': 6, 'pad': 2, 'hat': 1, 'clap': 1, 'bell': 6}
EFFECT_CHANNELS = 8
# Minor pentatonic, so any two grazes sound good together.
GRAZES = 0, 3, 5, 7, 10, 12, 15, 17, 19


def synth(notes, volume, noise=0):
    """Build a sound from (start Hz, end Hz, seconds) notes, each fading out."""
    samples = array('h')
    for start, end, seconds in notes:
        count = int(RATE*seconds)
        phase = 0
        for i in range(count):
            t = i/count
            phase += 2*math.pi*(start+(end-start)*t)/RATE
            wave = math.sin(phase)*(1-noise) + random.uniform(-1, 1)*noise
            attack = min(1, i/60)
            samples.append(int(32767*volume*wave*attack*(1-t)**2))
    return pygame.mixer.Sound(buffer=samples.tobytes())


def ringing(partials, count):
    """Return samples of a sum of sines that die away, from (Hz, loudness, decay per second) partials."""
    waves = []
    for frequency, level, decay in partials:
        # Turning a complex number takes a fraction of the time of a sin() and exp() per sample.
        turn = cmath.exp(complex(-decay, 2*math.pi*frequency)/RATE)
        waves.append(accumulate(repeat(turn, count-1), mul, initial=complex(level)))
    return [z.imag for z in reduce(partial(map, add), waves)]


def finish(samples, volume, attack=0.003, release=0.03):
    """Build a sound with a peak volume and faded ends."""
    attack, release = int(RATE*attack), int(RATE*release)
    for i in range(attack):
        samples[i] *= i/attack
    for i in range(release):
        samples[-1-i] *= i/release
    scale = 32767*volume/max(max(samples), -min(samples))
    return pygame.mixer.Sound(buffer=array('h', [int(sample*scale) for sample in samples]).tobytes())


def makeNote(voice, pitch):
    if voice in TONES:
        base, seconds, volume, decay, harmonics = TONES[voice]
        partials = [(base*2**(pitch/12)*number, level, decay*(1+number)/2)
                    for number, level in enumerate(harmonics, 1) if level]
        return finish(ringing(partials, int(RATE*seconds)), volume)

    if voice == 'pad':
        # One second of whole Hz loops without a seam. The root falls between two of them,
        # which average to its pitch and beat against each other slowly.
        root = 110*2**(pitch/12)
        low = int(root)
        partials = (low, 1-root+low, 0), (low+1, root-low, 0), (round(root*1.5), 0.4, 0), (round(root*2), 0.2, 0)
        return finish(ringing(partials, RATE), 0.08, 0, 0)

    if voice == 'kick':
        times = [i/RATE for i in range(int(RATE*0.24))]
        return finish([math.sin(2*math.pi*(48*t+3*(1-math.exp(-35*t))))*math.exp(-11*t) for t in times], 0.32)

    # Hats and claps are noise. Taking differences leaves only its bright part.
    seconds, decay, volume = {'hat': ((0.04, 90, 0.025), (0.1, 35, 0.045))[pitch], 'clap': (0.16, 26, 0.07)}[voice]
    noise = random.Random(voice)
    values = [noise.uniform(-1, 1) for _ in range(int(RATE*seconds)+1)]
    blend = -1 if voice == 'hat' else -0.4
    return finish([(b+blend*a)*math.exp(-decay*i/RATE) for i, (a, b) in enumerate(zip(values, values[1:]))], volume, 0.001)


def semitones(degree):
    return 12*(degree//7)+SCALE[degree % 7]


def score(wave, sixteenth, multiplier):
    """Yield the (voice, pitch) notes of the music at a sixteenth of a wave."""
    bar, place = divmod(sixteenth, 16)
    key = KEYS[(wave-1) % len(KEYS)]
    root = CHORDS[(wave-1) % len(CHORDS)][bar//2 % 4]
    # Keeps the chords above the bass close together.
    high = root-7 if root > 3 else root
    # The second half of a wave brings in the next wave's layer.
    energy = wave+(bar >= 4)

    if place % 4 == 0:
        yield 'kick', 0
    if place == 0:
        yield 'pad', key+semitones(high)

    arp = ARPS[(wave-1) % len(ARPS)]
    if bar >= 2 or wave > 1:
        note = arp[sixteenth % len(arp)]
        if note != '.':
            yield 'arp', key+semitones(high+TRIAD[int(note)])
    if bar == 0:
        return

    note = (FAST_BASS if energy >= 5 else BASS)[(wave-1) % len(BASS)][place]
    if note != '.':
        yield 'bass', key+semitones(root+int(note))
    if energy >= 2 and place % 4 == 2:
        yield 'hat', 1
    elif energy >= 4:
        yield 'hat', 0
    if energy >= 3 and place % 8 == 4:
        yield 'clap', 0
    if energy >= 6:
        # The arpeggio answers itself an octave up.
        note = arp[(sixteenth-3) % len(arp)]
        if note != '.':
            yield 'arp', 12+key+semitones(high+TRIAD[int(note)])
    if multiplier >= 3:
        note = BELLS[min(multiplier, 5)][place]
        if note != '.':
            yield 'bell', key+semitones(high+TRIAD[int(note)])


class Sounds:
    def __init__(self) -> None:
        self._muted = False
        self.sounds = {}
        # Every note of the music by (voice, pitch), and the channels each voice takes in turn.
        self.notes = {}
        self.channels = {}
        self.wave, self.beat, self.sixteenth = 1, 0, -1
        try:
            # allowedchanges=0 keeps the format that synth() writes.
            pygame.mixer.init(RATE, -16, 1, 256, allowedchanges=0)
            # Every key meets every chord cycle within 12 waves, and all layers are in by wave 6.
            needed = {note for wave in range(1, 19) for sixteenth in range(128)
                      for multiplier in (1, 3, 4, 5) for note in score(wave, sixteenth, multiplier)}
            needed |= {('graze', key+pitch) for key in KEYS for pitch in GRAZES}
            self.notes = {note: makeNote(*note) for note in needed}
            # The jingles use only C, D, F and G, which every key of the music has.
            self.sounds = {
                'start': synth([(330, 440, 0.08), (440, 660, 0.14)], 0.25),
                'crash': synth([(190, 45, 0.45)], 0.6, noise=0.35),
                'wave': synth([(392, 392, 0.09), (523, 523, 0.09), (784, 784, 0.25)], 0.25),
                'best': synth([(587, 587, 0.08), (784, 784, 0.08), (1047, 1047, 0.3)], 0.25),
            }
            reserved = sum(CHANNELS.values())
            pygame.mixer.set_num_channels(reserved+EFFECT_CHANNELS)
            pygame.mixer.set_reserved(reserved)
            free = iter(range(reserved))
            self.channels = {voice: cycle([pygame.mixer.Channel(next(free)) for _ in range(count)])
                             for voice, count in CHANNELS.items()}
            self.pad = next(self.channels['pad'])
        except (pygame.error, NotImplementedError) as error:
            print(f'Playing without sound: {error}', file=sys.stderr)

    @property
    def muted(self):
        return self._muted

    @muted.setter
    def muted(self, muted):
        self._muted = muted
        if muted and self.channels:
            self.fade(pygame.mixer.get_num_channels())

    def play(self, name, pitch=0):
        """Play an effect. For 'graze', pitch 0 to 8 climbs the scale of the music."""
        if self.muted or not self.channels:
            return
        if name == 'graze':
            key = KEYS[(self.wave-1) % len(KEYS)]
            self.notes['graze', key+GRAZES[max(0, min(pitch, 8))]].play()
        elif name in self.sounds:
            self.sounds[name].play()

    def step(self, beat, wave, multiplier):
        """Play the music of the sixteenth that starts at or just before a beat, once."""
        # The margin absorbs the rounding of a beat that is a sum of fractions.
        sixteenth = int(beat*4+1e-6)
        crossed = sixteenth != self.sixteenth or wave != self.wave or beat < self.beat
        self.wave, self.beat, self.sixteenth = wave, beat, sixteenth
        if crossed and self.channels and not self.muted:
            for voice, pitch in score(wave, sixteenth, multiplier):
                self.strike(voice, pitch)

    def strike(self, voice, pitch):
        channel, note = next(self.channels[voice]), self.notes[voice, pitch]
        if voice == 'pad':
            self.pad.fadeout(400)
            self.pad = channel
            # Four loops outlast the slowest bar, and end by themselves if the run stops.
            channel.play(note, loops=3, fade_ms=500)
        else:
            channel.play(note)

    def hush(self):
        """Fade out the music, but not the effects."""
        if self.channels:
            self.fade(sum(CHANNELS.values()))

    def fade(self, count):
        for channel in map(pygame.mixer.Channel, range(count)):
            channel.fadeout(60)
            # SDL ignores the fadeout of a pad that is still at the silent start of its fade-in.
            if channel.get_volume() == 0:
                channel.stop()
