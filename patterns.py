import math, random
from dataclasses import dataclass, replace

from obstacle import Bar


@dataclass(frozen=True)
class Pattern:
    name: str
    # 1 is the easiest, 5 the hardest.
    difficulty: int
    # The first bar of a pattern arrives at beat 0.
    bars: tuple
    # Whether turning left without a stop passes every bar, if the ring is upright on the beat.
    # Such patterns can follow each other in one long hold.
    hold: bool = True

    @property
    def beats(self):
        return max(bar.beat for bar in self.bars)


# Beats before the first bar of a wave arrives. Long enough for it to start above the screen.
LEAD = 5
# A wave ends with the first pattern that reaches this many beats.
WAVE_BEATS = 28
# Chance that a pattern goes on in the direction of the one before it.
FLOW = 0.7


def left(beat, **values):
    """A bar over the left half and the middle. It is passed turning left."""
    return Bar(beat, **{'x': -105, 'width': 270, **values})


def right(beat, **values):
    return left(beat, **values).mirrored()


def middle(beat, **values):
    """A bar in the middle. It is passed turning either way."""
    return Bar(beat, **{'x': 0, 'width': 135, **values})


def gate(beat, start=220):
    """Two bars that leave a gap in the middle. Another start makes them slide to it late."""
    late = {} if start == 220 else {'switchTo': 220}
    bar = Bar(beat, start, 200, **late)
    return bar.mirrored(), bar


def mill(beat, **values):
    """A spinner in the middle that turns along with a left hold and is upright on the beat."""
    return Bar(beat, **{'x': 0, 'width': 160, 'angle': 90, 'spin': -90, **values})


def wheel(beat, **values):
    """A spinner on the left, flat on the beat."""
    return Bar(beat, **{'x': -90, 'width': 200, 'spin': -90, **values})


# Bars arrive on whole beats, half a turn apart, so the right timing carries over from bar to bar.
# Patterns with hold=False ask for a change of direction, a stop or a new timing.
PATTERNS = (
    Pattern('one side', 1, (left(0), left(1), left(2), left(3))),
    Pattern('middle', 1, (middle(0), middle(1), left(2), middle(3))),
    Pattern('side and middle', 1, (left(0), middle(1), left(2), middle(3))),
    Pattern('stepping stones', 1, (
        left(0, x=-110, width=90), middle(1), left(2, x=-110, width=90), left(3))),
    Pattern('gates', 1, (*gate(0), middle(1), *gate(2), left(3))),
    Pattern('long steps', 1, (left(0), left(1), middle(2), left(4), middle(5))),
    Pattern('turn back', 1, (left(0), left(1), left(2), right(4), right(5), right(6)), hold=False),

    Pattern('thick steps', 2, (
        left(0, x=-150, width=180, height=36), middle(1), left(2, x=-150, width=180, height=36), middle(3))),
    Pattern('blocks', 2, (middle(0, width=90, height=36), left(1), middle(2, width=90, height=36), left(3))),
    Pattern('swaying side', 2, (left(0, slide=45), left(1, slide=-45), left(2, slide=45), left(3, slide=-45))),
    Pattern('drift', 2, (left(0, slide=45), middle(1), left(2, slide=-45), *gate(3))),
    Pattern('ladder', 2, (left(0, angle=12), left(1, angle=-12), left(2, angle=12), middle(3))),
    Pattern('quick turn', 2, (left(0), left(1), middle(2), right(3), right(4)), hold=False),
    Pattern('corridor', 2, (
        middle(0), Bar(2, -170, 200, 200), Bar(2, 170, 200, 200), middle(4), middle(5)), hold=False),

    Pattern('partner', 3, (mill(0), mill(1), left(2), mill(3))),
    Pattern('mill and step', 3, (mill(0), left(1), mill(2), left(3))),
    Pattern('wheels', 3, (wheel(0), wheel(1), wheel(2), middle(3))),
    Pattern('slow wheels', 3, (wheel(0, spin=-45), middle(1), wheel(2, spin=-45), left(3))),
    Pattern('against the grain', 3, (mill(0, angle=0, spin=45), left(1), mill(2, angle=0, spin=45), middle(3))),
    Pattern('partner turns back', 3, (
        mill(0), mill(1), left(2), mill(4).mirrored(), mill(5).mirrored(), right(6)), hold=False),
    Pattern('skipped half beat', 3, (left(0), left(1), left(3.5), left(4.5), left(5.5)), hold=False),

    Pattern('false alarm', 4, (left(0), left(1), left(2, x=105, switchTo=-105), left(3))),
    Pattern('all change', 4, tuple(left(beat, x=105, switchTo=-105) for beat in range(4))),
    Pattern('opening doors', 4, (left(0), *gate(1, 140), middle(2), *gate(3, 140))),
    Pattern('mill and feint', 4, (mill(0), left(1, x=105, switchTo=-105), mill(2), left(3, x=105, switchTo=-105))),
    Pattern('late steps', 4, (
        middle(0), left(1, x=60, width=90, switchTo=-110), middle(2), left(3, x=60, width=90, switchTo=-110))),
    Pattern('real alarm', 4, (left(0), left(1), right(3, x=-105, switchTo=105), right(4)), hold=False),
    Pattern('late pillar', 4, (
        left(0), left(1), Bar(3, 170, 90, 150, switchTo=0, switchBeats=2), left(5), left(6)), hold=False),

    Pattern('wandering wheels', 5, (
        wheel(0, x=90, switchTo=-90), middle(1), wheel(2, x=90, switchTo=-90), left(3))),
    Pattern('heartbeat', 5, (middle(0), *gate(1, 140), mill(2), *gate(3, 140), left(4))),
    Pattern('full house', 5, (
        mill(0), left(1, x=105, switchTo=-105), wheel(2), middle(3, width=90, height=36), left(4, slide=45))),
    Pattern('nerve', 5, (left(0), left(1, x=105, switchTo=-105), left(2), left(3, x=105, switchTo=-105),
                         left(4, x=105, switchTo=-105, switchBeats=1), left(5))),
    Pattern('back and forth', 5, (
        left(0), left(1), right(2), right(3), left(4), left(5)), hold=False),
    Pattern('mill switch', 5, (mill(0), left(1), mill(2).mirrored(), right(3)), hold=False),
    Pattern('syncopation', 5, (left(0), left(1), left(2.5), left(3.5), left(5), left(6)), hold=False),
)


def buildWave(wave):
    """Return the bars of a wave. The same wave is the same on every attempt, so it can be learned."""
    rng = random.Random(wave)
    hardest = min(wave, 5)
    pool = [pattern for pattern in PATTERNS if max(1, hardest-2) <= pattern.difficulty <= hardest]
    # Every wave has at least one pattern of its hardest difficulty.
    picked = [rng.choice([pattern for pattern in pool if pattern.difficulty == hardest])]
    others = rng.sample([pattern for pattern in pool if pattern not in picked], len(pool)-1)
    while others and sum(pattern.beats+1 for pattern in picked) < WAVE_BEATS:
        picked.append(others.pop())

    bars, beat, mirror, previous = [], LEAD, rng.random() < 0.5, None
    for pattern in sorted(picked, key=lambda pattern: pattern.difficulty):
        if previous:
            turned = rng.random() > FLOW
            mirror ^= turned
            # One beat keeps a hold going. A change gets one more, which leaves the timing as it is.
            beat = math.ceil(beat+previous.beats) + (1 if previous.hold and pattern.hold and not turned else 2)
        for bar in sorted(pattern.bars, key=lambda bar: bar.beat):
            bar = bar.mirrored() if mirror else bar
            bars.append(replace(bar, beat=beat+bar.beat))
        previous = pattern
    return bars
