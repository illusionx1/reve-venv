"""Headless GUI tests (no window needed).  Run: python test_gui.py"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

import gui

KEY = lambda k, mod=0: pygame.event.Event(pygame.KEYDOWN, key=k, mod=mod)
MOUSE = lambda t, pos: pygame.event.Event(t, pos=pos, button=1)
OPTIMAL = {3: 5, 4: 9, 5: 13, 6: 17, 7: 25, 8: 33}


def test_drag_and_illegal():
    a = gui.App(5)
    top1 = gui.BASE_Y - 5 * gui.DISK_H + 10
    a.handle(MOUSE(pygame.MOUSEBUTTONDOWN, (gui.PEG_X[0], top1)))
    a.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=(gui.PEG_X[1], 300)))
    a.handle(MOUSE(pygame.MOUSEBUTTONUP, (gui.PEG_X[1], 300)))
    assert a.game.moves_made == 1
    a.try_move(1, 2)                                   # disk 2 onto disk 1: illegal
    assert a.game.moves_made == 1 and "Illegal" in a.msg
    a.undo()
    assert a.game.moves_made == 0


def test_solvers_all_n():
    a = gui.App(4)
    for n, want in OPTIMAL.items():
        for which in (1, 2):
            a.set_n(n)
            a.start_solver(which)
            while not a.game.solved:
                a.update(0.05)
            assert a.game.moves_made == want == a.par, (n, which)


def test_hints_follow_optimal():
    a = gui.App(6)
    steps = 0
    while not a.game.solved:
        a.show_hint()
        d, x, y = a.hint
        assert a.game.move(x, y)
        a.hint = None
        steps += 1
    assert steps == 17


def test_compare_screen():
    a = gui.App(4)
    a.handle(KEY(pygame.K_c))
    assert a.compare_open
    assert [r["a1"] for r in a.compare_rows] == [r["a2"] for r in a.compare_rows] == list(OPTIMAL.values())
    a.draw(0)
    a.draw_compare()
    a.handle(KEY(pygame.K_ESCAPE))
    assert not a.compare_open


def test_pause_and_step():
    a = gui.App(4)
    a.start_solver(1)
    a.toggle_play()
    a.step()
    for _ in range(100):
        a.update(0.05)
    assert a.solver["idx"] == 1 and not a.solver["playing"]
    a.handle(KEY(pygame.K_r))
    assert a.solver is None and a.game.moves_made == 0


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("PASS", name)
