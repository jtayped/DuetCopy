import math, random
from collections import deque

import pygame

from palette import mix
from settings import WIDTH, HEIGHT, CENTER

BLUE = (50, 120, 255)
RED = (255, 55, 65)


class Player:
    radius = HEIGHT/100
    # Slightly smaller than the drawn ball, so a crash never looks unfair.
    hitRadius = radius*0.85
    center = CENTER
    orbit = WIDTH/2-WIDTH/3.5
    colors = BLUE, RED

    trailShrink = 0.225
    trailLength = int(radius/trailShrink)
    # Share of the ball's velocity that a particle leaves with.
    trailInherit = 0.6
    trailSpread = 0.35
    # Share of its speed relative to the air that a particle keeps each step.
    trailDrag = 0.9

    # Share of the gap to the wanted turning speed that closes each step.
    startEase = 0.5
    stopEase = 0.65

    def __init__(self, turnSpeed=4) -> None:
        self.angle = 0
        self.turn = 0
        # Degrees per update.
        self.turnSpeed = turnSpeed
        self.hidden = None

        # Particles as (x, y, x velocity, y velocity) for each ball, newest
        # first. Size and position follow from these and the particle's age.
        self.trail = deque(maxlen=self.trailLength)
        self.trailSpeed = 4

    def balls(self, angle=None):
        """Return the centers of the blue and the red ball."""
        radians = math.radians(self.angle if angle is None else angle)
        x, y = self.center
        dx, dy = self.orbit*math.cos(radians), self.orbit*math.sin(radians)
        return (x-dx, y+dy), (x+dx, y-dy)

    def update(self, direction, fallSpeed):
        before = self.balls()
        self.trailSpeed += (fallSpeed-self.trailSpeed)*0.05

        ease = self.startEase if direction else self.stopEase
        self.turn += (direction*self.turnSpeed-self.turn)*ease
        if not direction and abs(self.turn) < 0.05:
            self.turn = 0
        self.angle = (self.angle+self.turn) % 360

        self.trail.appendleft([
            (x, y, (newX-x)*self.trailInherit+random.gauss(0, self.trailSpread),
             (newY-y)*self.trailInherit+random.gauss(0, self.trailSpread))
            for (x, y), (newX, newY) in zip(before, self.balls())
        ])

    def rewind(self):
        """Swing back towards the starting position the short way round."""
        self.turn = -((self.angle+180) % 360-180)*0.18
        self.angle = (self.angle+self.turn) % 360

    def draw(self, view, ahead, palette):
        pygame.draw.aacircle(view.screen, mix(palette.background, palette.dim, 0.5), view.point(*self.center),
                             self.orbit*view.scale, max(1, round(1.5*view.scale)))

        blits = []
        for age in range(len(self.trail)-1, -1, -1):
            radius = self.radius - self.trailShrink*(age+1)
            # Drag turns the starting velocity into the speed of the falling air.
            time = age+1+ahead
            glide = (1-self.trailDrag**time)/(1-self.trailDrag)
            fall = self.trailSpeed*(time-glide*0.5)
            colors = view.trailColors(self.colors, age, self.trailLength, palette.background)
            for (x, y, speedX, speedY), color in zip(self.trail[age], colors):
                blits.append(view.ballBlit(color, radius, x+speedX*glide, y+speedY*glide+fall))

        for ball, ((x, y), color) in enumerate(zip(self.balls(self.angle+self.turn*ahead), self.colors)):
            if ball != self.hidden:
                blits.append(view.glowBlit(color, self.radius*3, x, y))
                blits.append(view.ballBlit(color, self.radius, x, y))
        view.screen.fblits(blits)
