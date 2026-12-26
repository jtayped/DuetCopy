import os, random, tempfile, unittest
from pathlib import Path
from unittest import mock

os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'

import pygame

import main, scores
from controls import Controls
from duet import Player
from level import Level
from obstacle import Bar, Obstacle
from palette import PALETTES, paletteFor
from sounds import Sounds
from settings import BEAT_DISTANCE, CENTER
from startMenu import Menu
from view import View


def barAt(x, y, width, beat=0):
    """A bar with its middle at x, y at the given beat."""
    return Obstacle(Bar(beat-(y-CENTER[1])/BEAT_DISTANCE, x-CENTER[0], width), ('test', 0))


class GameTest(unittest.TestCase):
    def setUp(self):
        pygame.display.init()
        pygame.font.init()
        self.addCleanup(pygame.quit)

        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(scores, 'SCORES', Path(folder.name)/'scores.csv')
        patch.start()
        self.addCleanup(patch.stop)

    def testMenu(self):
        menu, view = Menu(), View(pygame.display.set_mode((800, 600)))
        click = pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(400, 600*0.67))
        enter = pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN)

        for event in click, enter:
            menu.handleEvent(event, view)
            self.assertFalse(menu.done)

        menu.handleEvent(pygame.Event(pygame.TEXTINPUT, text='an1na'), view)
        menu.handleEvent(pygame.Event(pygame.TEXTINPUT, text='a'), view)
        menu.handleEvent(pygame.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE), view)
        self.assertEqual(menu.username, 'anna')
        menu.handleEvent(click, view)
        self.assertTrue(menu.done)

    def testCollisionFollowsTheTurnedBar(self):
        bar = barAt(125, 100, 50)
        self.assertAlmostEqual(bar.distance((90, 100)), 10)
        self.assertEqual(bar.distance((120, 103)), 0)
        turned = Obstacle(Bar(0, 0, 100, angle=90))
        x, y = CENTER
        self.assertEqual(turned.distance((x, y-45)), 0)
        self.assertAlmostEqual(turned.distance((x+45, y)), 41)
        tilted = Obstacle(Bar(0, 0, 100, angle=45))
        self.assertAlmostEqual(tilted.distance((x+30, y-30)), 0)
        self.assertGreater(tilted.distance((x+30, y+30)), 30)

    def testLateBarSettlesBeforeArrival(self):
        bar = Bar(5, -100, 200, switchTo=100)
        self.assertEqual([bar.place(beat)[0]-CENTER[0] for beat in (0, 3, 3.5, 5)], [-100, -100, 100, 100])
        self.assertEqual(bar.mirrored().place(5)[0], CENTER[0]-100)

    def testLeftTurnsCounterclockwise(self):
        player = Player()
        blue, red = player.balls()
        player.update(1, 4)
        newBlue, newRed = player.balls()
        self.assertGreater(newBlue[1], blue[1])
        self.assertLess(newRed[1], red[1])

    def testTrailLeavesAlongTheRotation(self):
        player = Player()
        for _ in range(5):
            player.update(1, 4)
        (_, _, _, blueSpeed), (_, _, _, redSpeed) = player.trail[0]
        self.assertGreater(blueSpeed, 2)
        self.assertLess(redSpeed, -2)

    def testCrashSavesAndRestarts(self):
        level = Level('anna', Sounds())
        level.score = 42
        x, y = level.player.balls()[0]
        level.obstacleList = [barAt(x, y, 40)]
        level.update(0)
        self.assertTrue(level.dead)
        self.assertEqual(level.best[0], 42)

        level.handleEvent(pygame.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
        self.assertTrue(level.dead, 'a press during the impact must not skip it')
        for _ in range(Level.deathTime):
            level.update(0)
        self.assertEqual((level.dead, level.score, level.beat), (0, 0, 0))
        self.assertEqual(len(level.paint['test', 0]), 1)
        self.assertEqual(len(scores.SCORES.read_text(encoding='utf-8').splitlines()), 2)

    def testNearMissCountsOnce(self):
        level = Level('anna', Sounds())
        x, y = level.player.balls()[0]
        level.obstacleList = [barAt(x+36, y-60, 40), barAt(x, y-900, 40)]
        with mock.patch.object(level.sounds, 'play') as play:
            for _ in range(40):
                level.update(0)
        self.assertFalse(level.dead)
        self.assertEqual(play.call_args_list, [mock.call('graze', 0)])
        self.assertEqual(level.multiplier, 2)
        level.comboLeft = 0.0001
        level.update(0)
        self.assertEqual(level.multiplier, 1)

    def testControls(self):
        controls, view = Controls(), View(pygame.display.set_mode((800, 600)))

        def send(type, **values):
            controls.handleEvent(pygame.Event(type, **values), view)

        send(pygame.KEYDOWN, key=pygame.K_LEFT)
        send(pygame.KEYDOWN, key=pygame.K_d)
        self.assertEqual(controls.direction(), -1)
        send(pygame.KEYUP, key=pygame.K_d)
        self.assertEqual(controls.direction(), 1)
        send(pygame.KEYUP, key=pygame.K_LEFT)
        self.assertEqual(controls.direction(), 0)

        send(pygame.MOUSEBUTTONDOWN, button=1, pos=(700, 10))
        send(pygame.MOUSEBUTTONUP, button=1, pos=(700, 10))
        self.assertEqual([controls.direction(), controls.direction()], [-1, 0])

        send(pygame.KEYDOWN, key=pygame.K_a)
        send(pygame.WINDOWFOCUSLOST)
        self.assertEqual(controls.direction(), 0)

    def testResumeCountsDown(self):
        level = Level('anna', Sounds())
        escape = pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        level.handleEvent(escape)
        self.assertTrue(level.paused)
        level.handleEvent(escape)
        self.assertFalse(level.paused)
        for _ in range(Level.resumeTime):
            level.update(1)
        self.assertEqual((level.score, level.player.angle), (0, 0))
        level.update(1)
        self.assertGreater(level.player.angle, 0)

    def testLeavingSavesTheRunUnderItsStartWave(self):
        level = Level('anna', Sounds(), 3)
        self.assertEqual(level.wave, 3)
        level.score = 30
        level.handleEvent(pygame.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
        level.handleEvent(pygame.Event(pygame.KEYDOWN, key=pygame.K_q))
        self.assertEqual((level.paused, level.left), (True, False), 'the letter must not reach the menu')
        level.handleEvent(pygame.Event(pygame.KEYUP, key=pygame.K_q))
        self.assertTrue(level.left)
        self.assertIsNone(scores.loadBest())
        self.assertEqual(scores.loadBest(3)[0], 30)

        menu = Menu()
        for _ in range(5):
            menu.changeWave(1)
        self.assertEqual(menu.wave, 3)

    def testClickingTheArrowsChangesTheWave(self):
        scores.saveScore('anna', 20, 3)
        menu, view = Menu(), View(pygame.display.set_mode((800, 600)))
        waves = []
        for change in 1, 1, 1, -1:
            x, y = menu.arrows[change].center
            pos = view.offset[0]+x*view.scale, view.offset[1]+y*view.scale
            menu.handleEvent(pygame.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos), view)
            waves.append(menu.wave)
        self.assertEqual((waves, menu.done), ([2, 3, 3, 2], False))

    def testPaletteFadesToTheNextWave(self):
        level = Level('anna', Sounds())
        level.nextWave()
        self.assertEqual(level.palette, paletteFor(1))
        for _ in range(Level.fadeTime//2):
            level.update(0)
        self.assertNotIn(level.palette, (paletteFor(1), paletteFor(2)))
        for _ in range(Level.fadeTime):
            level.update(0)
        self.assertEqual(level.palette, paletteFor(2))

    def testPalettesAreReadable(self):
        def contrast(first, second):
            channels = [[v/3294 if v <= 10 else ((v/255+0.055)/1.055)**2.4 for v in color] for color in (first, second)]
            low, high = sorted(0.2126*r+0.7152*g+0.0722*b for r, g, b in channels)
            return (high+0.05)/(low+0.05)

        for palette in PALETTES:
            for behind in palette.background, palette.shape:
                self.assertGreater(contrast(palette.bar, behind), 7)
                self.assertGreater(contrast(palette.dim, behind), 4.5)
                for ball in Player.colors:
                    self.assertGreater(contrast(ball, behind), 3)

    def testPaintStaysOnTheTurnedBar(self):
        view = View(pygame.display.set_mode((540, 1080)))
        blue, black = Player.colors[0], pygame.Color('black')
        bar = Obstacle(Bar(0, 0, 200, 60, angle=30))
        images = []
        for _ in range(2):
            view.screen.fill(black)
            bar.draw(view, 0, PALETTES[0], [(40, -35, blue, 0.5)])
            images.append(view.screen.copy())
        self.assertEqual(images[0].get_buffer().raw, images[1].get_buffer().raw)
        painted = pygame.mask.from_threshold(images[0], blue, (40, 40, 40))
        self.assertGreater(painted.count(), 300)
        for x in range(150, 390, 3):
            for y in range(780, 1040, 3):
                if painted.get_at((x, y)):
                    self.assertLess(bar.distance((x, y)), 1.5)

    def testLongRunAtSeveralWindowSizes(self):
        random.seed(1)
        level = Level('anna', Sounds())
        with mock.patch.object(Obstacle, 'distance', return_value=1000):
            for size in (320, 480), (1920, 1080), (540, 1080):
                view = View(pygame.display.set_mode(size))
                for step in range(2500):
                    level.update(random.choice((-1, 0, 1)))
                    if step % 50 == 0:
                        level.draw(view, random.random())
        self.assertGreater(level.wave, 3)

    def testMainLoopPlaysPausesAndQuits(self):
        frames = 0
        paused = []
        flip = pygame.display.flip
        update = Level.update
        updates = []

        def onFlip():
            nonlocal frames
            flip()
            frames += 1
            if frames == 2:
                pygame.event.post(pygame.Event(pygame.TEXTINPUT, text='anna'))
                pygame.event.post(pygame.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
            elif frames == 20:
                pygame.event.post(pygame.Event(pygame.WINDOWFOCUSLOST))
            elif frames == 22:
                paused.append(len(updates))
            elif frames == 30:
                paused.append(len(updates))
                pygame.event.post(pygame.Event(pygame.QUIT))

        def countUpdate(level, turn):
            updates.append(turn)
            update(level, turn)

        with mock.patch.object(pygame.display, 'flip', onFlip), mock.patch.object(Level, 'update', countUpdate):
            main.main()
        self.assertGreater(paused[0], 5)
        self.assertEqual(paused[0], paused[1])


if __name__ == '__main__':
    unittest.main()
