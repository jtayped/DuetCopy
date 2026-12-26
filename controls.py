import pygame

KEYS = {pygame.K_a: 1, pygame.K_LEFT: 1, pygame.K_d: -1, pygame.K_RIGHT: -1}


class Controls:
    """Turns keys, clicks and touches into a direction: 1 (left), -1 (right) or 0."""

    def __init__(self) -> None:
        # Held inputs, oldest first. The newest one wins.
        self.held = {}
        self.tap = 0

    def press(self, source, direction):
        self.held.pop(source, None)
        self.held[source] = direction
        self.tap = direction

    def handleEvent(self, event, view):
        if event.type == pygame.KEYDOWN and event.key in KEYS:
            self.press(event.key, KEYS[event.key])
        elif event.type == pygame.KEYUP:
            self.held.pop(event.key, None)
        # SDL also reports touches as mouse clicks.
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.press('mouse', 1 if event.pos[0] < view.windowSize[0]/2 else -1)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.held.pop('mouse', None)
        elif event.type == pygame.WINDOWFOCUSLOST:
            self.held.clear()
            self.tap = 0

    def direction(self):
        """Read once per game step. A tap shorter than a step still counts for one."""
        tap, self.tap = self.tap, 0
        return next(reversed(self.held.values()), tap)
