import random

import pygame

from settings import WIDTH, BEAT_DISTANCE, BEAT_TURN, beatFrames
from background import Background
from duet import Player
from effects import Effects
from hud import drawHud, drawState
from obstacle import Obstacle
from palette import blend, paletteFor
from patterns import buildWave
from scores import loadBest, saveScore


class Level:
    # Points per step, before the multiplier.
    scoreSpeed = 0.05
    minSavedScore = 15

    # A bar that passes this close to a ball's center raises the multiplier.
    grazeDistance = 20
    maxMultiplier = 5
    # Beats without a near miss until the multiplier is lost.
    comboBeats = 8

    # Lengths in steps.
    freezeTime = 16
    deathTime = 60
    resumeTime = 45
    bannerTime = 75
    fadeTime = 60

    def __init__(self, username, sounds, startWave=1) -> None:
        self.username = username
        self.sounds = sounds
        self.startWave = startWave
        self.effects = Effects()
        self.best = loadBest(startWave)
        self.paused = False
        # Set when the player asks for the menu.
        self.left = False
        # Splats left by crashes, by wave and bar. They outlast the attempt.
        self.paint = {}
        self.background = Background()
        self.palette = paletteFor(startWave)
        self.reset()

    def reset(self):
        self.score = 0
        self.multiplier = 1
        self.comboLeft = 0
        self.dead = 0
        self.countdown = 0
        self.beatBest = False
        self.player = Player()
        self.startWaveAt(self.startWave)
        self.banner, self.bannerLeft = f'Wave {self.wave}', self.bannerTime
        self.sounds.play('start')

    def startWaveAt(self, wave):
        self.wave = wave
        # The palette fades from the last one as fade goes from 0 to 1.
        self.fadeFrom, self.fade = self.palette, 0
        self.frames = beatFrames(wave)
        self.player.turnSpeed = BEAT_TURN/self.frames
        self.beat = 0
        # Beats that passed in the last step.
        self.beatStep = 0
        self.obstacleList = [Obstacle(bar, (wave, index)) for index, bar in enumerate(buildWave(wave))]
        self.lastBeat = max(obstacle.bar.beat for obstacle in self.obstacleList)

    @property
    def progress(self):
        """Share of the wave that is done, from 0 to 1."""
        return min(max(self.beat/self.lastBeat, 0), 1)

    def saveRun(self):
        score = int(self.score)
        if score >= self.minSavedScore:
            saveScore(self.username, score, self.wave, self.startWave)
            self.best = loadBest(self.startWave)

    def pause(self):
        self.paused = True
        self.sounds.hush()

    def handleEvent(self, event):
        key = event.key if event.type == pygame.KEYDOWN else None
        clicked = event.type == pygame.MOUSEBUTTONDOWN and event.button == 1

        if event.type == pygame.WINDOWFOCUSLOST:
            self.pause()
        elif key == pygame.K_m:
            self.sounds.muted = not self.sounds.muted
        elif key == pygame.K_ESCAPE and not self.paused:
            self.pause()
        elif event.type == pygame.KEYUP and event.key == pygame.K_q and self.paused:
            # Not on the press, because its letter would arrive in the menu's name field.
            self.leave()
        elif (key is not None and not (key == pygame.K_q and self.paused)) or clicked:
            if self.paused:
                self.paused = False
                self.countdown = 0 if self.dead else self.resumeTime
            elif self.dead > self.freezeTime:
                self.reset()

    def leave(self):
        """Stop the run, keeping its score. A crash has already saved it."""
        self.left = True
        self.sounds.hush()
        if not self.dead:
            self.saveRun()

    def announce(self, text, sound):
        self.banner, self.bannerLeft = text, self.bannerTime
        self.sounds.play(sound)

    def nextWave(self):
        self.startWaveAt(self.wave+1)
        self.announce(f'Wave {self.wave}', 'wave')
        self.effects.shockwave(self.player.center, self.palette.bar, WIDTH*0.7)

    def crash(self, ball, obstacle):
        self.dead = 1
        self.beatStep = self.player.turn = 0
        self.player.hidden = ball
        self.player.trail.clear()

        pos, color = self.player.balls()[ball], self.player.colors[ball]
        if obstacle.key:
            self.paint.setdefault(obstacle.key, []).append((*obstacle.toLocal(pos), color, random.random()))
        self.effects.burst(pos, color, 70, 11)
        self.effects.shockwave(pos, color, 170)
        self.effects.shake = 14
        self.sounds.hush()
        self.sounds.play('crash')
        self.saveRun()

    def updateDead(self):
        """Hold still for the impact, then rewind to the start."""
        self.dead += 1
        if self.dead > self.deathTime:
            self.reset()
        elif self.dead > self.freezeTime:
            self.player.hidden = None
            self.player.rewind()
            self.moveBars(-1.6*(self.dead-self.freezeTime)/BEAT_DISTANCE)

    def moveBars(self, beats):
        self.beatStep = beats
        self.beat += beats
        for obstacle in self.obstacleList:
            obstacle.update(self.beat)

    def checkObstacles(self):
        """Handle crashes and near misses. Return whether the player crashed."""
        balls = self.player.balls()
        for obstacle in self.obstacleList:
            if not obstacle.onScreen():
                continue
            distances = [obstacle.distance(ball) for ball in balls]
            distance = min(distances)
            ball = distances.index(distance)
            if distance < self.player.hitRadius:
                self.crash(ball, obstacle)
                return True

            obstacle.closest = min(obstacle.closest, distance)
            # Wait until the bar moves away, so a crash never counts as a near miss.
            if not obstacle.grazed and obstacle.closest < self.grazeDistance and distance > obstacle.closest+2:
                obstacle.grazed = True
                self.graze(balls[ball])
        return False

    def graze(self, pos):
        self.sounds.play('graze', self.multiplier-1)
        self.multiplier = min(self.multiplier+1, self.maxMultiplier)
        self.comboLeft = 1
        self.effects.burst(pos, self.palette.bar, 6+4*self.multiplier, 5)

    def update(self, direction):
        """Advance the game by one step. direction is 1 (left), -1 (right) or 0."""
        if self.countdown:
            self.countdown -= 1
            self.beatStep = self.player.turn = 0
            return

        if self.fade < 1:
            self.fade = min(1, self.fade+1/self.fadeTime)
            self.palette = blend(self.fadeFrom, paletteFor(self.wave), self.fade)
        self.effects.update()
        if self.dead:
            self.updateDead()
            return

        self.score += self.scoreSpeed*self.multiplier
        # Share of the combo time that is left.
        self.comboLeft = max(0, self.comboLeft-1/(self.comboBeats*self.frames))
        if not self.comboLeft:
            self.multiplier = 1
        self.bannerLeft = max(0, self.bannerLeft-1)
        if self.best and not self.beatBest and int(self.score) > self.best[0]:
            self.beatBest = True
            self.announce('New best!', 'best')

        self.background.update(self.player.trailSpeed/4)
        self.player.update(direction, BEAT_DISTANCE/self.frames)
        self.moveBars(1/self.frames)
        self.sounds.step(self.beat, self.wave, self.multiplier)
        if self.checkObstacles():
            return
        if all(obstacle.offScreen() for obstacle in self.obstacleList):
            self.nextWave()

    def draw(self, view, ahead):
        """Draw the game a fraction of a step ahead, for smooth motion at any refresh rate without added delay."""
        shake = 0 if self.paused else self.effects.shake*view.scale
        view.shake = random.uniform(-shake, shake), random.uniform(-shake, shake)

        view.window.fill(self.palette.background)
        beat = self.beat+self.beatStep*ahead
        self.background.draw(view, 0 if self.dead or self.countdown else ahead*self.player.trailSpeed/4, self.palette, beat)
        drawHud(view, self)
        self.player.draw(view, ahead, self.palette)
        for obstacle in self.obstacleList:
            if obstacle.onScreen():
                obstacle.draw(view, beat, self.palette, self.paint.get(obstacle.key, ()))
        self.effects.draw(view, self.palette)
        drawState(view, self)
