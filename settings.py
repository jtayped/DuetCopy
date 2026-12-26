# The game world has a fixed size and speed; view.py scales it to the window.
WIDTH, HEIGHT = 540, 1080
# Center of the player's ring.
CENTER = WIDTH/2, HEIGHT/1.2+HEIGHT/100

# Game updates per second. Speeds are in world units per update.
FPS = 60

# Distance the obstacles fall in one beat. It is the same in every wave, so a
# pattern keeps its shape and only its tempo changes.
BEAT_DISTANCE = 190
# How far the player turns in one beat, in degrees. Exactly half a turn swaps the two balls, so a
# steady hold meets every beat in the same position.
BEAT_TURN = 180


def beatFrames(wave):
    """Return the length of a beat in updates: 80 beats per minute at first, 138 at most."""
    return max(26, round(45*0.92**(wave-1)))
