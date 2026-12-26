import os, unittest
from unittest import mock

os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame

import sounds
from settings import beatFrames
from sounds import CHANNELS, KEYS, SCALE, Sounds, score


class SoundsTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(pygame.quit)
        self.sounds = Sounds()
        self.addCleanup(mock.patch.stopall)
        # The real score, remembering every sixteenth it was asked for.
        self.score = mock.patch.object(sounds, 'score', wraps=score).start()

    def played(self):
        calls = [call.args[:2] for call in self.score.call_args_list]
        self.score.reset_mock()
        return calls

    def testEachSixteenthPlaysOnce(self):
        for wave in 1, 4, 9:
            frames, beat = beatFrames(wave), 0
            for update in range(40*frames):
                self.sounds.step(beat, wave, 1)
                # On the beat itself, not an update later.
                self.assertEqual(self.score.call_count, update*4//frames+1)
                beat += 1/frames
            self.assertEqual(self.played(), [(wave, sixteenth) for sixteenth in range(160)])

    def testNoBacklog(self):
        self.sounds.step(30, 1, 1)
        self.sounds.step(0.02, 1, 1)
        self.sounds.step(0.01, 1, 1)
        self.sounds.step(0.02, 2, 1)
        self.sounds.step(5, 2, 1)
        self.assertEqual(self.played(), [(1, 120), (1, 0), (1, 0), (2, 0), (2, 20)])

    def testHushSilencesTheMusicOnly(self):
        self.sounds.step(8, 5, 5)
        self.sounds.play('crash')
        self.sounds.hush()
        pygame.time.wait(200)
        busy = [number for number in range(pygame.mixer.get_num_channels()) if pygame.mixer.Channel(number).get_busy()]
        self.assertEqual(busy, [sum(CHANNELS.values())])
        self.sounds.step(8.25, 5, 5)
        self.assertEqual(len(self.played()), 2)

    def testMutedPlaysNothing(self):
        self.sounds.step(8, 5, 5)
        self.sounds.play('crash')
        self.sounds.muted = True
        self.played()
        pygame.time.wait(200)
        self.sounds.step(9, 5, 5)
        self.sounds.play('graze', 3)
        self.assertFalse(pygame.mixer.get_busy())
        self.sounds.muted = False
        self.sounds.step(9.01, 5, 5)
        self.assertEqual(self.played(), [])
        self.sounds.step(9.25, 5, 5)
        self.assertEqual(self.played(), [(5, 37)])

    def testNotesAreReadyAndInKey(self):
        for wave in range(1, 61):
            scale = {(KEYS[(wave-1) % 4]+pitch) % 12 for pitch in SCALE}
            for sixteenth in range(200):
                for multiplier in range(1, 6):
                    for voice, pitch in score(wave, sixteenth, multiplier):
                        self.assertIn((voice, pitch), self.sounds.notes)
                        if voice not in ('kick', 'hat', 'clap'):
                            self.assertIn(pitch % 12, scale)
            self.sounds.step(0, wave, 1)
            for pitch in range(-1, 10):
                self.sounds.play('graze', pitch)

    def testWithoutMixer(self):
        pygame.mixer.quit()
        with mock.patch.object(pygame.mixer, 'init', side_effect=pygame.error('no device')), mock.patch('builtins.print'):
            silent = Sounds()
        silent.step(0, 1, 5)
        silent.play('graze', 8)
        silent.play('crash')
        silent.hush()
        silent.muted = True
        self.assertTrue(silent.muted)


if __name__ == '__main__':
    unittest.main()
