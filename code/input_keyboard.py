"""
input_keyboard.py - the keyboard pretends to be the 5 buttons (laptop).

    for event in keyboard_events():   # "capture", "pause", "back", "repeat", "speed", "quit"
        ...

Keys work without Enter (Linux/macOS terminal). Run in a real terminal,
not in the "Run" panel of an IDE.
"""
import sys

KEYS = {"c": "capture", "p": "pause", "b": "back", "r": "repeat", "s": "speed", "q": "quit"}


def keyboard_events(keys=KEYS):
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)                    # one key at a time, no Enter
        while True:
            ch = sys.stdin.read(1)
            if ch in keys:
                yield keys[ch]
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
