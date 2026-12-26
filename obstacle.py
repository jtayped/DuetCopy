import math
from dataclasses import dataclass, replace

import pygame

from settings import HEIGHT, CENTER, BEAT_DISTANCE


@dataclass(frozen=True)
class Bar:
    """A rectangle as written in a pattern.

    Its middle reaches the middle of the player's ring at `beat`. All motion is a function of
    the time left until then, so a bar looks the same on every attempt and can run backwards.
    """
    beat: float
    # Middle of the bar, in world units right of the ring's middle.
    x: float
    width: float
    height: float = 8
    # Counterclockwise angle in degrees on arrival, and degrees turned per beat.
    angle: float = 0
    spin: float = 0
    # Sideways sine motion: distance to each side, and beats for a full swing.
    slide: float = 0
    slideBeats: float = 4
    # Jump to this x, over the half beat that ends `switchBeats` before arrival.
    switchTo: float | None = None
    switchBeats: float = 1.5

    def mirrored(self):
        return replace(self, x=-self.x, angle=-self.angle, spin=-self.spin, slide=-self.slide,
                       switchTo=None if self.switchTo is None else -self.switchTo)

    def place(self, beat):
        """Return the x, y and angle in radians at a beat."""
        time = beat-self.beat
        x = self.x + self.slide*math.sin(math.tau*time/self.slideBeats)
        if self.switchTo is not None:
            done = min(max((time+self.switchBeats+0.5)*2, 0), 1)
            x += (self.switchTo-self.x)*done*done*(3-2*done)
        return CENTER[0]+x, CENTER[1]+time*BEAT_DISTANCE, math.radians(self.angle+self.spin*time)


class Obstacle:
    # Only the newest splats are drawn. They cover the older ones on a bar that is hit often.
    maxSplats = 12

    def __init__(self, bar, key=None) -> None:
        self.bar = bar
        # Identifies the bar across attempts.
        self.key = key
        self.reach = math.hypot(bar.width, bar.height)/2
        self.closest = math.inf
        self.grazed = False
        self.update(0)

    def update(self, beat):
        self.x, self.y, self.angle = self.bar.place(beat)

    def onScreen(self):
        return -self.reach < self.y < HEIGHT+self.reach

    def offScreen(self):
        return self.y-self.reach > HEIGHT

    def toLocal(self, pos):
        """Convert a world position to the bar's own axes, with its middle at 0, 0."""
        dx, dy = pos[0]-self.x, pos[1]-self.y
        cos, sin = math.cos(self.angle), math.sin(self.angle)
        return dx*cos-dy*sin, dx*sin+dy*cos

    def distance(self, center):
        x, y = self.toLocal(center)
        return math.hypot(max(abs(x)-self.bar.width/2, 0), max(abs(y)-self.bar.height/2, 0))

    def draw(self, view, beat, palette, paint=()):
        """paint holds (x, y, color, seed) splats in the bar's own axes."""
        x, y, angle = self.bar.place(beat)
        cos, sin = math.cos(angle), math.sin(angle)

        def corners(inset):
            """Return the corners in pixels, moved inwards by some pixels."""
            w, h = self.bar.width/2-inset/view.scale, self.bar.height/2-inset/view.scale
            return [view.point(x+dx*cos+dy*sin, y-dx*sin+dy*cos) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]

        pygame.draw.polygon(view.screen, palette.bar, corners(1))
        # A smooth line covers half a pixel on each side. The second one closes gaps to the rough edge of the fill.
        view.outline(palette.bar, corners(0.5))
        view.outline(palette.bar, corners(1))
        if paint:
            image = view.paint(self.bar.width, self.bar.height, tuple(paint[-self.maxSplats:]))
            if angle:
                image = pygame.transform.rotozoom(image, math.degrees(angle), 1)
            view.screen.blit(image, image.get_rect(center=view.point(x, y)), special_flags=pygame.BLEND_PREMULTIPLIED)
