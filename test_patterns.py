import math, unittest
from dataclasses import replace
from unittest import mock

from duet import Player
from level import Level
from obstacle import Bar, Obstacle
from patterns import PATTERNS, buildWave
from settings import BEAT_TURN, CENTER, beatFrames


def survives(bars, frames, margin=5):
    """Whether some way of turning gets past every bar, starting level.

    Follows every reachable angle at once. The player keeps `margin` extra distance, which leaves
    room for easing and human timing.
    """
    count = round(360*frames/BEAT_TURN)
    orbit = Player.orbit
    spots = []
    for i in range(count):
        dx, dy = orbit*math.cos(math.tau*i/count), orbit*math.sin(math.tau*i/count)
        spots.append(((CENTER[0]-dx, CENTER[1]+dy), (CENTER[0]+dx, CENTER[1]-dy)))

    obstacles = [Obstacle(bar) for bar in bars]
    limit = Player.hitRadius+margin
    angles = {0}
    for step in range(math.ceil((max(bar.beat for bar in bars)+3)*frames)):
        angles = {(angle+turn) % count for angle in angles for turn in (-1, 0, 1)}
        for obstacle in obstacles:
            obstacle.update(step/frames)
            if abs(obstacle.y-CENTER[1]) < orbit+limit+obstacle.reach:
                angles = {angle for angle in angles
                          if all(obstacle.distance(ball) >= limit for ball in spots[angle])}
        if not angles:
            return False
    return True


def oneHold(bars, frames, wait):
    """Whether one press after some updates, held to the end, passes every bar in the real game."""
    level = Level('anna', mock.Mock())
    level.frames, level.player.turnSpeed = frames, BEAT_TURN/frames
    level.obstacleList = [Obstacle(replace(bar, beat=bar.beat+5)) for bar in bars]
    last = max(bar.beat for bar in bars)+6
    with mock.patch('level.saveScore'):
        for step in range(math.ceil(last*frames)):
            level.update(int(step >= wait))
            if level.dead:
                return False
    return True


class PatternTest(unittest.TestCase):
    def testTheSolverSpotsAnImpossibleBar(self):
        self.assertFalse(survives([Bar(5, 0, 500)], 45))
        self.assertTrue(survives([Bar(5, 0, 135)], 45))

    def testEveryPatternCanBeSurvived(self):
        for pattern in PATTERNS:
            for mirror in False, True:
                with self.subTest(pattern=pattern.name, mirror=mirror):
                    bars = [bar.mirrored() if mirror else bar for bar in pattern.bars]
                    bars = [replace(bar, beat=bar.beat+5) for bar in bars]
                    self.assertTrue(survives(bars, 26))

    def testOneWellTimedHoldPassesAHoldPattern(self):
        self.assertEqual(BEAT_TURN, 180)
        for pattern in PATTERNS:
            if pattern.hold:
                for frames in 45, 26:
                    # Presses over the beat before the pattern. Half a turn later is the same again.
                    passed = sum(oneHold(pattern.bars, frames, 3*frames+wait) for wait in range(0, frames, 3))
                    with self.subTest(pattern=pattern.name, frames=frames):
                        self.assertGreaterEqual(passed*3/frames, 0.2)

    def testWavesHaveLongHolds(self):
        for wave in range(1, 13):
            # A bar with its middle on one side has to be passed turning that way.
            longest = run = side = 0
            for bar in buildWave(wave):
                turn = -1 if (bar.x if bar.switchTo is None else bar.switchTo) < 0 else 1
                if bar.x and abs(bar.x) != 220 and bar.switchTo != 220*turn:
                    run = 0 if side and turn != side else run
                    side = turn
                run += 1
                longest = max(longest, run)
            with self.subTest(wave=wave):
                self.assertGreaterEqual(longest, 6)

    def testEveryWaveCanBeSurvived(self):
        for wave in range(1, 13):
            with self.subTest(wave=wave):
                self.assertTrue(survives(buildWave(wave), beatFrames(wave)))

    def testNoPatternIsSurvivedByStandingStill(self):
        for pattern in PATTERNS:
            safe = set(range(0, 180, 2))
            for obstacle in map(Obstacle, pattern.bars):
                for step in range(-60, 61):
                    obstacle.update(obstacle.bar.beat+step/30)
                    safe = {angle for angle in safe
                            if all(obstacle.distance(ball) >= Player.hitRadius for ball in Player().balls(angle))}
            with self.subTest(pattern=pattern.name):
                self.assertFalse(safe)

    def testMovingBarsWaitForTheirDifficulty(self):
        for pattern in PATTERNS:
            for bar in pattern.bars:
                with self.subTest(pattern=pattern.name, beat=bar.beat):
                    lowest = 4 if bar.switchTo is not None else 3 if bar.spin else 2 if bar.slide or bar.height > 8 else 1
                    self.assertGreaterEqual(pattern.difficulty, lowest)
                    self.assertGreaterEqual(bar.switchBeats, 1)

    def testWavesRepeatExactly(self):
        self.assertEqual(buildWave(3), buildWave(3))
        self.assertNotEqual(buildWave(3), buildWave(4))


if __name__ == '__main__':
    unittest.main()
