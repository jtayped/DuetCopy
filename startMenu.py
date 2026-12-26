from functools import lru_cache

import pygame

from background import Background
from duet import Player
from palette import blend, mix, paletteFor
from scores import lastUsername, loadBest, reachedWave
from settings import WIDTH, HEIGHT, FPS


@lru_cache(4)
def wordmark(scale, color):
    """Return an image of the word duet, with letters made of circles and straight strokes."""
    # Drawn larger and scaled down, for smooth edges.
    zoom = 4*scale
    # Radius of the round letters, width of the strokes and pitch of the letters.
    r, w, pitch = 19, 5, 51
    width, height = 3*pitch+20, 3.5*r
    y = height-r
    image = pygame.Surface((round(width*zoom), round(height*zoom)), pygame.SRCALPHA)
    image.fill((*color, 0))

    def arc(x, **quarters):
        pygame.draw.circle(image, color, ((x+r)*zoom, y*zoom), r*zoom, round(w*zoom), **quarters)

    def stroke(left, top, width, height):
        image.fill(color, (left*zoom, top*zoom, width*zoom, height*zoom))

    # d
    arc(0)
    stroke(2*r-w, 0, w, height)
    # u
    arc(pitch, draw_bottom_left=True, draw_bottom_right=True)
    stroke(pitch, y-r, w, r)
    stroke(pitch+2*r-w, y-r, w, 2*r)
    # e
    arc(2*pitch, draw_top_left=True, draw_top_right=True, draw_bottom_left=True)
    stroke(2*pitch+w/2, y-w/2, 2*r-w/2, w)
    # t
    stroke(3*pitch+7, y-1.7*r, w, 2.7*r)
    stroke(3*pitch, y-r, 20, w)
    return pygame.transform.smoothscale(image, (round(width*scale), round(height*scale))).convert_alpha()


class Menu:
    minLength, maxLength = 3, 10
    button = pygame.Rect(WIDTH/2-95, HEIGHT*0.67-32, 190, 64)
    waveY = 575
    # Areas that change the wave, larger than the arrows drawn in them.
    arrows = {-1: pygame.Rect(WIDTH/2-150, waveY-40, 80, 80), 1: pygame.Rect(WIDTH/2+70, waveY-40, 80, 80)}

    def __init__(self) -> None:
        self.username = self.letters(lastUsername())[:self.maxLength]
        # Runs can start from any wave reached before.
        self.waves = reachedWave()
        self.wave = 1
        self.done = False

        self.best = loadBest(self.wave)
        self.palette = self.fadeFrom = paletteFor(self.wave)
        self.fade = 1
        self.background = Background()
        # The logo is a real player that never stops turning.
        self.logo = Player(turnSpeed=1.4)
        self.logo.center = WIDTH/2, 250
        self.steps = self.now()

    @staticmethod
    def now():
        """Return the time in game steps."""
        return pygame.time.get_ticks()*FPS/1000

    @staticmethod
    def letters(text):
        return ''.join(filter(str.isalpha, text))

    def valid(self):
        return len(self.username) >= self.minLength

    def changeWave(self, change):
        wave = min(max(self.wave+change, 1), self.waves)
        if wave != self.wave:
            self.wave = wave
            self.best = loadBest(wave)
            self.fadeFrom, self.fade = self.palette, 0

    def handleEvent(self, event, view):
        if event.type == pygame.TEXTINPUT:
            self.username = (self.username+self.letters(event.text))[:self.maxLength]
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                self.username = self.username[:-1]
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.changeWave(1 if event.key == pygame.K_RIGHT else -1)
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.done = self.valid()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = view.toWorld(event.pos)
            self.done = self.valid() and self.button.collidepoint(pos)
            for change, area in self.arrows.items():
                if area.collidepoint(pos):
                    self.changeWave(change)

    def animate(self):
        # Skips ahead after a stall.
        self.steps = max(self.steps, self.now()-10)
        while self.steps+1 <= self.now():
            self.steps += 1
            self.logo.update(1, 3)
            self.background.update(0.6)
            if self.fade < 1:
                self.fade = min(1, self.fade+1/30)
                self.palette = blend(self.fadeFrom, paletteFor(self.wave), self.fade)

    def draw(self, view):
        self.animate()
        palette, mouse = self.palette, view.toWorld(pygame.mouse.get_pos())
        view.window.fill(palette.background)
        self.background.draw(view, 0, palette, self.steps/60)
        self.logo.draw(view, 0, palette)
        title = wordmark(view.scale, palette.text)
        view.screen.blit(title, title.get_rect(center=view.point(self.logo.center[0], self.logo.center[1]-8)))

        self.drawName(view)
        if self.waves > 1:
            self.drawWave(view, mouse)
        elif self.best:
            view.write(f'Best {self.best[0]}', 30, 'center', WIDTH/2, self.waveY, palette.dim)

        if self.valid():
            hovered = self.button.collidepoint(mouse)
            pygame.draw.rect(view.screen, 'white' if hovered else palette.bar, view.rect(self.button))
            view.write('Start', 38, 'center', *self.button.center, palette.background, 1)
        else:
            pygame.draw.rect(view.screen, palette.dim, view.rect(self.button), max(1, round(2*view.scale)))
            view.write(f'{self.minLength} letters or more', 28, 'center', *self.button.center, palette.dim)

        y = HEIGHT*0.82
        for line in 'Hold A or D, the arrow keys,', 'or a side of the window to turn.', 'Esc pauses.':
            y = view.write(line, 30, 'midtop', WIDTH/2, y, palette.dim) + 6

    def drawName(self, view):
        palette, y = self.palette, 478
        text, color = (self.username, palette.text) if self.username else ('Your name', palette.dim)
        view.write(text, 48, 'midbottom', WIDTH/2, y, color)
        if pygame.time.get_ticks() % 1000 < 550:
            half = view.text(text, 48, color, 0).get_width()/view.scale/2
            left = WIDTH/2+half+4 if self.username else WIDTH/2-half-8
            pygame.draw.rect(view.screen, palette.text, view.rect(pygame.FRect(left, y-37, 2, 34)))
        line = pygame.FRect(WIDTH/2-130, y+4, 260, 2)
        pygame.draw.rect(view.screen, mix(palette.background, palette.dim, 0.5), view.rect(line))

    def drawWave(self, view, mouse):
        palette = self.palette
        view.write(f'Wave {self.wave}', 40, 'center', WIDTH/2, self.waveY, palette.text)
        best = f'Best {self.best[0]} by {self.best[1]}' if self.best else 'No best score yet'
        view.write(best, 28, 'midtop', WIDTH/2, self.waveY+24, palette.dim)
        for change, area in self.arrows.items():
            if 1 <= self.wave+change <= self.waves:
                x, y = area.center
                color = palette.text if area.collidepoint(mouse) else palette.dim
                points = [view.point(x+8*change, y), view.point(x-5*change, y-10), view.point(x-5*change, y+10)]
                pygame.draw.polygon(view.screen, color, points)
                view.outline(color, points)
