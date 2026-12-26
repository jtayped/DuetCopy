import math
from functools import lru_cache

import pygame

from effects import splat
from palette import mix
from settings import WIDTH, HEIGHT


class View:
    """The largest centered area of the window with the world's proportions."""
    # Smaller text, in pixels, has uneven gaps between its letters.
    minFont = 14

    def __init__(self, window) -> None:
        self.window = window
        self.windowSize = window.get_size()

        area = pygame.Rect(0, 0, WIDTH, HEIGHT).fit(window.get_rect())
        self.screen = window.subsurface(area)
        self.offset = area.topleft
        self.scale = area.height/HEIGHT
        # Offset in pixels for everything except text.
        self.shake = 0, 0

        # Cached per view because the images depend on the scale.
        self.font = lru_cache(None)(self._font)
        self.text = lru_cache(64)(self._text)
        self.ball = lru_cache(1024)(self._ball)
        self.glow = lru_cache(None)(self._glow)
        self.paint = lru_cache(64)(self._paint)
        self.trailColors = lru_cache(256)(self._trailColors)

    def _font(self, size):
        return pygame.font.Font(None, max(self.minFont, round(size*self.scale)))

    def _text(self, text, size, color, spacing=0):
        font = self.font(size)
        if not spacing:
            return font.render(text, True, color).convert_alpha()
        letters = [font.render(letter, True, color) for letter in text]
        gap = round(spacing*self.scale)
        image = pygame.Surface((sum(letter.get_width()+gap for letter in letters)-gap, font.get_height()), pygame.SRCALPHA)
        x = 0
        for letter in letters:
            image.blit(letter, (x, 0))
            x += letter.get_width()+gap
        return image.convert_alpha()

    def _ball(self, color, radius):
        radius = max(radius*self.scale, 0.5)
        center = math.ceil(radius) + 1
        image = pygame.Surface((center*2, center*2), pygame.SRCALPHA)
        # The smooth edge blends with this color, which would leave a dark rim if it were black.
        image.fill((*color, 0))
        pygame.draw.aacircle(image, color, (center, center), radius)
        return image.convert_alpha()

    def _glow(self, color, radius):
        radius = max(1, round(radius*self.scale))
        image = pygame.Surface((radius*2, radius*2), pygame.SRCALPHA)
        for r in range(radius, 0, -1):
            pygame.draw.circle(image, (*color, round(90*(1-r/radius)**2)), (radius, radius), r)
        return image.convert_alpha()

    def _paint(self, width, height, splats):
        """Return the paint on a bar, clipped to it, for blitting with BLEND_PREMULTIPLIED."""
        # Drawn larger and scaled down, for smooth edges.
        zoom = 3*self.scale
        image = pygame.Surface((round(width*zoom), round(height*zoom)), pygame.SRCALPHA)
        # A clear border of one pixel keeps the paint inside the bar's own smooth edge.
        image.set_clip(image.get_rect().inflate(-6, -6))
        for x, y, color, seed in splats:
            for shade, points in splat(width, height, x, y, color, seed):
                pygame.draw.polygon(image, shade, [((x+width/2)*zoom, (y+height/2)*zoom) for x, y in points])
        # Premultiplied, because scaling and rotating would otherwise mix black into the edges.
        size = max(1, round(width*self.scale)), max(1, round(height*self.scale))
        return pygame.transform.smoothscale(image.premul_alpha(), size)

    def _trailColors(self, colors, age, length, background):
        return [mix(color, background, 0.25+0.65*age/length) for color in colors]

    def rect(self, rect, dy=0):
        s = self.scale
        shakeX, shakeY = self.shake
        return pygame.Rect(round(rect.x*s+shakeX), round((rect.y+dy)*s+shakeY), max(1, round(rect.w*s)), max(1, round(rect.h*s)))

    def point(self, x, y):
        return x*self.scale+self.shake[0], y*self.scale+self.shake[1]

    def ballBlit(self, color, radius, x, y):
        return self._centered(self.ball(color, radius), x, y)

    def glowBlit(self, color, radius, x, y):
        return self._centered(self.glow(color, radius), x, y)

    def _centered(self, image, x, y):
        half = image.get_width()/2
        return image, (round(x*self.scale-half+self.shake[0]), round(y*self.scale-half+self.shake[1]))

    def write(self, text, size, anchor, x, y, color, spacing=0):
        """Draw text and return the y of its bottom edge, in world units."""
        image = self.text(text, size, color, spacing)
        rect = image.get_rect(**{anchor: (round(x*self.scale), round(y*self.scale))})
        self.screen.blit(image, rect)
        return rect.bottom/self.scale

    def outline(self, color, points):
        """Draw a smooth line around a shape given in pixels."""
        # Smooth lines count from the middle of a pixel, not from its corner.
        pygame.draw.aalines(self.screen, color, True, [(x-0.5, y-0.5) for x, y in points])

    def veil(self, color, share):
        """Fade everything drawn so far towards a color, by a share from 0 to 1."""
        # Two fills are faster than blitting a transparent surface.
        self.window.fill((round(255*(1-share)),)*3, special_flags=pygame.BLEND_RGB_MULT)
        self.window.fill(mix((0, 0, 0), color, share), special_flags=pygame.BLEND_RGB_ADD)

    def toWorld(self, pos):
        return (pos[0]-self.offset[0])/self.scale, (pos[1]-self.offset[1])/self.scale
