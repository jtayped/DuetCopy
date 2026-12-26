import math

import pygame

from palette import mix
from settings import WIDTH, HEIGHT, CENTER

MARGIN = 24
MIDDLE = HEIGHT*0.4


def drawHud(view, level):
    """Draw what is shown during play. It belongs behind the bars."""
    palette = level.palette
    view.write(str(int(level.score)), 60, 'midtop', WIDTH/2, MARGIN-4, mix(palette.dim, palette.text, 0.4))

    bottom = view.write(f'Wave {level.wave}', 30, 'topleft', MARGIN, MARGIN, palette.dim)
    line = pygame.FRect(MARGIN, bottom+6, 90, 3)
    pygame.draw.rect(view.screen, mix(palette.background, palette.dim, 0.35), view.rect(line))
    line.w *= level.progress
    pygame.draw.rect(view.screen, palette.text, view.rect(line))

    if level.beatBest:
        view.write('New best', 30, 'topright', WIDTH-MARGIN, MARGIN, palette.text)
    elif level.best:
        view.write(f'Best {level.best[0]}', 30, 'topright', WIDTH-MARGIN, MARGIN, palette.dim)

    if level.multiplier > 1 and not level.countdown:
        drawMultiplier(view, level)
    if level.bannerLeft:
        # Fades in and out.
        share = min(level.bannerLeft/20, (level.bannerTime-level.bannerLeft)/10, 1)
        view.write(level.banner, 64, 'center', WIDTH/2, MIDDLE, mix(palette.background, palette.dim, share), 5)


def drawMultiplier(view, level):
    """Write the multiplier inside the ring, among one dot for each beat it has left."""
    x, y = CENTER
    view.write(f'×{level.multiplier}', 48, 'center', x, y, level.palette.text)
    blits = []
    for dot in range(level.comboBeats):
        # The last dot shrinks. Its size is rounded to keep the cache of ball images small.
        size = round(min(level.comboLeft*level.comboBeats-dot, 1)*6)/2
        if size > 0:
            angle = math.tau*dot/level.comboBeats
            blits.append(view.ballBlit(level.palette.dim, size, x-math.sin(angle)*48, y-math.cos(angle)*48))
    view.screen.fblits(blits)


def drawState(view, level):
    """Draw the states that interrupt play, over everything else."""
    palette = level.palette
    if level.paused:
        view.veil(palette.background, 0.88)
        y = view.write('Paused', 76, 'midbottom', WIDTH/2, MIDDLE, palette.text, 5) + 40
        sound = 'Sound is off' if level.sounds.muted else 'Sound is on'
        for key, action in ('Any key', 'Resume'), ('M', sound), ('Q', 'Menu'):
            view.write(key, 32, 'topright', WIDTH/2-14, y, palette.text)
            y = view.write(action, 32, 'topleft', WIDTH/2+14, y, palette.dim) + 16
    elif level.countdown:
        view.write(str(math.ceil(level.countdown*3/level.resumeTime)), 110, 'center', *CENTER, palette.text)
    elif level.dead > level.freezeTime:
        share = min((level.dead-level.freezeTime)/12, 1)
        view.veil(palette.background, 0.82*share)
        y = view.write(str(int(level.score)), 150, 'midbottom', WIDTH/2, MIDDLE, palette.text)
        view.write('New best' if level.beatBest else 'Try again', 36, 'midtop', WIDTH/2, y, palette.dim)
