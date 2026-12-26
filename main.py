import time

import pygame

from settings import WIDTH, HEIGHT, FPS
from controls import Controls
from level import Level
from sounds import Sounds
from startMenu import Menu
from view import View


def openWindow():
    desktopWidth, desktopHeight = pygame.display.get_desktop_sizes()[0]
    height = int(min(desktopHeight*0.85, desktopWidth*HEIGHT/WIDTH))
    size = height*WIDTH//HEIGHT, height
    try:
        return pygame.display.set_mode(size, pygame.RESIZABLE, vsync=1)
    except pygame.error:
        # Some drivers refuse vsync.
        return pygame.display.set_mode(size, pygame.RESIZABLE)


def main():
    pygame.display.init()
    pygame.font.init()

    pygame.display.set_caption('Duet')
    view = View(openWindow())
    clock = pygame.time.Clock()
    maxFps = pygame.display.get_current_refresh_rate() or FPS
    refresh = 1/maxFps if pygame.display.is_vsync() else 0

    menu, level = Menu(), None
    controls, sounds = Controls(), Sounds()
    pending = 0
    last = time.perf_counter()
    # Lets Backspace repeat in the menu.
    pygame.key.set_repeat(350, 35)

    while True:
        clock.tick(maxFps)
        now = time.perf_counter()
        # Capped so a long stall slows the game instead of skipping ahead.
        elapsed = min(now-last, 0.1)
        last = now
        # With vsync, frames land on refreshes and small timing errors would only add stutter.
        if abs(elapsed-refresh) < 0.003:
            elapsed = refresh

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                if level and not level.dead:
                    level.saveRun()
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif level:
                controls.handleEvent(event, view)
                level.handleEvent(event)
                if level.left:
                    menu, level = Menu(), None
                    pygame.key.set_repeat(350, 35)
            else:
                menu.handleEvent(event, view)
                if menu.done:
                    level = Level(menu.username, sounds, menu.wave)
                    pygame.key.set_repeat()

        window = pygame.display.get_surface()
        if window.get_size() != view.windowSize:
            view = View(window)

        if level:
            if not level.paused:
                pending += elapsed*FPS
                # The margin absorbs rounding when the refresh rate equals FPS.
                while pending >= 1-1e-6:
                    level.update(controls.direction())
                    pending -= 1
            level.draw(view, max(pending, 0))
        else:
            menu.draw(view)
        pygame.display.flip()


if __name__ == '__main__':
    try:
        main()
    finally:
        pygame.quit()
