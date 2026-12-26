import random

import pygame

from palette import mix
from settings import WIDTH, HEIGHT


class Background:
    """Large pale discs that ripple on the beat, and dust. Near things are bigger and pass faster.

    Everything is round or hair-thin, so that nothing looks like a bar.
    """
    # From far to near, which is also the drawing order.
    discDepths = 0.2, 0.35, 0.55, 0.75, 1
    nDust = 26
    # How far a ripple spreads, as a share of the disc's radius.
    ripple = 0.35

    def __init__(self) -> None:
        # One disc per slice of the screen, so they start spread out.
        slices = random.sample(range(len(self.discDepths)), len(self.discDepths))
        # Lists of x, y and depth.
        self.discs = [[random.uniform(0, WIDTH), (i+random.random())*HEIGHT/len(slices), depth]
                      for i, depth in zip(slices, self.discDepths)]
        self.dust = [[random.uniform(0, WIDTH), random.uniform(0, HEIGHT), random.random()] for _ in range(self.nDust)]

    @staticmethod
    def radius(depth):
        return 40+170*depth

    @staticmethod
    def discSpeed(depth):
        return 0.25+0.65*depth

    @staticmethod
    def dustSpeed(depth):
        return 0.8+1.4*depth

    def update(self, pace):
        for disc in self.discs:
            reach = self.radius(disc[2])*(1+self.ripple)
            disc[1] += self.discSpeed(disc[2])*pace
            if disc[1]-reach > HEIGHT:
                disc[:2] = random.uniform(0, WIDTH), -reach-random.uniform(0, 200)
        for mote in self.dust:
            mote[1] += self.dustSpeed(mote[2])*pace
            if mote[1] > HEIGHT:
                mote[:2] = random.uniform(0, WIDTH), -30

    def draw(self, view, ahead, palette, beat):
        phase = beat % 1
        # Discs may reach into the empty sides of a wide window.
        left, top = view.offset
        for x, y, depth in self.discs:
            x, y = view.point(x, y+self.discSpeed(depth)*ahead)
            center, radius = (left+x, top+y), self.radius(depth)*view.scale
            color = mix(palette.background, palette.shape, 0.3+0.7*depth)
            pygame.draw.aacircle(view.window, mix(color, palette.background, phase), center,
                                 radius*(1+self.ripple*phase**0.6), max(1, round(1.5*view.scale)))
            pygame.draw.circle(view.window, color, center, radius)
        for x, y, depth in self.dust:
            x, y = view.point(x, y+self.dustSpeed(depth)*ahead)
            color = mix(palette.shape, palette.dim, 0.1+0.35*depth)
            view.screen.fill(color, (x, y, max(1, round(view.scale)), (4+18*depth)*view.scale))
