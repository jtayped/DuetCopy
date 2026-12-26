import math, random

import pygame

from palette import mix


def splat(width, height, x, y, color, seed):
    """Return the (color, points) shapes of a paint splat around x, y, in the bar's own axes."""
    rng = random.Random(seed)
    w, h = width/2, height/2
    x, y = min(max(x, -w), w), min(max(y, -h), h)
    shapes = []

    def blob(x, y, radiusX, radiusY, color, rough=0.0):
        waves = [(count, rough*size, rng.uniform(0, math.tau)) for count, size in ((3, 1), (5, 0.9), (9, 0.7))]
        points = []
        for i in range(40 if rough else 14):
            angle = math.tau*i/(40 if rough else 14)
            r = 1+sum(size*math.sin(count*angle+phase) for count, size, phase in waves)
            points.append((x+math.cos(angle)*radiusX*r, y+math.sin(angle)*radiusY*r))
        shapes.append((color, points))

    size = rng.uniform(21, 28)
    blob(x, y, size, size, color, 0.17)
    for _ in range(12):
        angle, reach = rng.uniform(0, math.tau), rng.uniform(1.2, 2.8)*size
        radius = rng.uniform(1.2, 5)*(1.5-reach/size/2.8)
        # Drops are pulled in on a thin bar, where most would miss it.
        dropX, dropY = x+math.cos(angle)*reach*min(1, w/40), y+math.sin(angle)*reach*min(1, h/40)
        if abs(dropX) < w+radius and abs(dropY) < h+radius:
            blob(dropX, dropY, radius, radius, color, 0.05)
    # Wet paint runs down a tall bar and catches the light.
    if h > size:
        for _ in range(3):
            length = rng.uniform(1.2, 2.4)*size
            runX, radius = x+rng.uniform(-0.7, 0.7)*size, rng.uniform(1.8, 3.2)
            shapes.append((color, [(runX-radius, y), (runX+radius, y),
                                   (runX+radius*0.7, y+length), (runX-radius*0.7, y+length)]))
            blob(runX, y+length, radius*1.3, radius*1.8, color)
    shine = mix(color, (255, 255, 255), 0.45)
    blob(x-size*0.3, max(y-size*0.4, -h+min(size*0.3, h*0.6)), size*0.3, min(size*0.1, h*0.22), shine)
    return shapes


class Effects:
    """Short-lived sparks, shock waves and screen shake."""

    def __init__(self) -> None:
        self.sparks = []
        self.waves = []
        self.shake = 0

    def burst(self, pos, color, count, speed):
        for _ in range(count):
            angle, velocity = random.uniform(0, math.tau), random.uniform(0.2, 1)*speed
            self.sparks.append([*pos, math.cos(angle)*velocity, math.sin(angle)*velocity, random.uniform(0.6, 1), color])

    def shockwave(self, pos, color, size):
        self.waves.append([pos, color, size, 0])

    def update(self):
        self.shake = self.shake*0.86 if self.shake > 0.3 else 0
        for spark in self.sparks:
            spark[0] += spark[2]
            spark[1] += spark[3]
            spark[2] *= 0.95
            spark[3] = spark[3]*0.95 + 0.12
            spark[4] -= 0.025
        self.sparks = [spark for spark in self.sparks if spark[4] > 0]
        for wave in self.waves:
            wave[3] += 1/30
        self.waves = [wave for wave in self.waves if wave[3] < 1]

    def draw(self, view, palette):
        for (x, y), color, size, age in self.waves:
            radius = size*(1-(1-age)**3)
            pygame.draw.aacircle(view.screen, mix(color, palette.background, age), view.point(x, y),
                                 max(1, radius*view.scale), max(1, round(4*(1-age)*view.scale)))
        # Radii are rounded so that the cache of ball images stays small.
        view.screen.fblits([view.ballBlit(color, math.ceil(life*10)/2, x, y) for x, y, _, _, life, color in self.sparks])
