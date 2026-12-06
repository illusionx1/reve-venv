"""End-to-end test: runs the REAL game loop in a REAL window and drives it with real mouse/keyboard
events posted to the event queue (dragging disks, clicking buttons, pressing keys).

Run:  python test_realwindow.py          (a window opens briefly; screenshots go to ./screenshots)
Headless Linux:  xvfb-run -a python test_realwindow.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

import gui
from engine import peg_stacks, tops

SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screenshots")
os.makedirs(SHOTS, exist_ok=True)
LOG = []


def log(msg):
    LOG.append(msg)
    print(msg, flush=True)


class Driver:
    """Advances a scripted scenario one step per frame from inside the real main loop."""

    def __init__(self, app):
        self.app = app
        self.gen = self.scenario()
        self.frames = 0
        self.wait = 0
        self.t_start = time.perf_counter()
        self.frame_times = []
        self.failures = []

    # -- helpers that post REAL events through pygame's queue ---------------
    def post(self, t, **kw):
        pygame.event.post(pygame.event.Event(t, **kw))

    def key(self, k, mod=0):
        self.post(pygame.KEYDOWN, key=k, mod=mod, unicode="", scancode=0)

    def click(self, pos):
        self.post(pygame.MOUSEBUTTONDOWN, pos=pos, button=1)
        self.post(pygame.MOUSEBUTTONUP, pos=pos, button=1)

    def disk_pos(self, peg):
        a = self.app
        st = peg_stacks(a.game.state)[peg]
        d = st[-1]
        return a.disk_rect(peg, len(st) - 1, d).center

    def drag(self, src, dst):
        x, y = self.disk_pos(src)
        self.post(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1)
        self.post(pygame.MOUSEMOTION, pos=(x + 30, y - 80), rel=(30, -80), buttons=(1, 0, 0))
        self.post(pygame.MOUSEMOTION, pos=(gui.PEG_X[dst - 1], 300), rel=(0, 0), buttons=(1, 0, 0))
        self.post(pygame.MOUSEBUTTONUP, pos=(gui.PEG_X[dst - 1], 300), button=1)

    def shot(self, name):
        pygame.image.save(self.app.screen, os.path.join(SHOTS, name))

    def check(self, cond, msg):
        if cond:
            log(f"  PASS  {msg}")
        else:
            log(f"  FAIL  {msg}")
            self.failures.append(msg)

    def idle(self, frames=2):
        for _ in range(frames):
            yield

    def until(self, cond, limit=20000):
        i = 0
        while not cond() and i < limit:
            i += 1
            yield
        return i < limit

    # -- scenario ------------------------------------------------------------
    def scenario(self):
        a = self.app
        yield from self.idle(3)
        log("[1] Manual play with real mouse drags (n = 4)")
        self.check(a.game.n == 4 and a.game.moves_made == 0, "starts at n=4 with 0 moves")
        self.drag(1, 2); yield from self.idle()
        self.check(a.game.moves_made == 1 and a.game.state[0] == 2, "drag disk 1 peg1 -> peg2 accepted")
        self.drag(1, 2); yield from self.idle()                       # disk 2 onto disk 1
        self.check(a.game.moves_made == 1 and "Illegal" in a.msg, "illegal drag rejected with message")
        yield from self.until(lambda: a.snap is None)
        self.check(a.snap is None and a.game.moves_made == 1, "rejected disk slid back, state unchanged")
        self.key(pygame.K_u); yield from self.idle()
        self.check(a.game.moves_made == 0, "U key undoes the move")

        log("[2] Hint button + solving by following hints with real drags (optimal = 9)")
        for _ in range(20):
            if a.game.solved:
                break
            self.key(pygame.K_h); yield from self.idle()
            d, s, t = a.hint
            self.drag(s, t); yield from self.idle()
        self.check(a.game.solved and a.game.moves_made == 9, f"solved in {a.game.moves_made} moves (optimal 9)")
        self.check(a.hints_used == 9, f"hint counter = {a.hints_used}")
        yield from self.idle(2); self.shot("1_win_by_hints_n4.png")

        log("[3] Changing disks with Up arrow, click-click moving")
        self.key(pygame.K_r); yield from self.idle()
        self.key(pygame.K_UP); yield from self.idle()
        self.check(a.game.n == 5 and a.par == 13, "Up arrow -> n=5, optimal 13")
        x, y = self.disk_pos(1)
        self.click((x, y)); yield from self.idle()
        self.check(a.selected == 1, "click selects top disk of peg 1")
        self.click((gui.PEG_X[2], 300)); yield from self.idle()
        self.check(a.game.moves_made == 1 and a.game.state[0] == 3, "second click moves it to peg 3")
        yield from self.idle(2); self.shot("2_click_click_n5.png")

        log("[4] Solver animation at 16x with real button clicks (n = 8)")
        self.key(pygame.K_r); yield from self.idle()
        for _ in range(3):
            self.key(pygame.K_UP); yield from self.idle()
        self.check(a.game.n == 8 and a.par == 33, "n=8, optimal 33")
        plus = [b for b in a.buttons if b.rect.topleft == (900, 645)][0]
        for _ in range(4):
            self.click(plus.rect.center); yield from self.idle()
        self.check(gui.SPEEDS[a.speed_i] == 16, "speed buttons reach 16x")
        alg1 = [b for b in a.buttons if b.rect.topleft == (30, 645)][0]
        self.click(alg1.rect.center); yield from self.idle()
        self.check(a.solver is not None and a.solver["name"].startswith("Alg 1"), "Alg 1 button starts solver")
        t0 = time.perf_counter()
        mid = False
        while not a.game.solved:
            if not mid and a.solver["idx"] == 16 and a.solver["anim"] and a.solver["anim"]["t"] > 0.4:
                self.shot("3_alg1_midanimation_n8.png"); mid = True
            yield
            if time.perf_counter() - t0 > 60:
                break
        self.check(a.game.solved and a.game.moves_made == 33, f"Alg 1 animated to goal in {a.game.moves_made} moves")
        log(f"        wall time at 16x: {time.perf_counter() - t0:.1f}s")
        yield from self.idle(2); self.shot("4_alg1_solved_n8.png")
        self.drag(4, 1); yield from self.idle()
        self.check(a.game.moves_made == 33, "board is locked after solving (drags ignored)")

        log("[5] Alg 2 (BFS) via key 2, pause / step / resume")
        self.key(pygame.K_2); yield from self.idle(3)
        self.check(a.solver and a.solver["name"].startswith("Alg 2") and len(a.solver["moves"]) == 33,
                   "key 2 resets and computes BFS solution (33 moves)")
        self.key(pygame.K_SPACE); yield from self.idle()
        self.check(not a.solver["playing"], "Space pauses")
        yield from self.until(lambda: a.solver["anim"] is None)
        before = a.solver["idx"]
        self.key(pygame.K_RIGHT); yield from self.until(lambda: a.solver["idx"] == before + 1)
        self.check(a.solver["idx"] == before + 1 and not a.solver["playing"], "Right arrow advances exactly one step")
        self.key(pygame.K_SPACE)
        yield from self.until(lambda: a.game.solved)
        self.check(a.game.solved and a.game.moves_made == 33, "Alg 2 animation finishes at the goal in 33 moves")
        self.shot("5_alg2_solved_n8.png")

        log("[6] Compare screen")
        self.key(pygame.K_r); yield from self.idle()
        self.key(pygame.K_c); yield from self.idle(3)
        self.check(a.compare_open and a.compare_rows is not None, "C opens compare screen")
        self.check([r["a1"] for r in a.compare_rows] == [r["a2"] for r in a.compare_rows] == [5, 9, 13, 17, 25, 33],
                   "compare table: both algorithms 5, 9, 13, 17, 25, 33")
        yield from self.idle(2); self.shot("6_compare_screen.png")
        self.drag(1, 2); yield from self.idle()
        self.check(a.game.moves_made == 0, "board input is blocked while compare is open")
        self.click(a.close_btn.rect.center); yield from self.idle()
        self.check(not a.compare_open, "Close button closes compare screen")

        log("[7] Undo shortcuts, reset, quit")
        self.drag(1, 2); yield from self.idle()
        self.key(pygame.K_z, mod=pygame.KMOD_CTRL); yield from self.idle()
        self.check(a.game.moves_made == 0, "Ctrl+Z undoes")
        self.key(pygame.K_ESCAPE)


def main():
    app = gui.App(4)
    drv = Driver(app)
    running = True
    last = time.perf_counter()
    while running:
        dt = app.clock.tick(gui.FPS) / 1000
        for e in pygame.event.get():
            running = app.handle(e) and running
        try:
            next(drv.gen)
        except StopIteration:
            running = False
        app.update(dt)
        app.draw(dt)
        if app.compare_open:
            app.draw_compare()
        pygame.display.flip()
        now = time.perf_counter()
        drv.frame_times.append(now - last)
        last = now
    pygame.quit()
    ft = sorted(drv.frame_times)
    log(f"\nFrames: {len(ft)}, median frame {ft[len(ft) // 2] * 1000:.1f} ms, "
        f"p99 {ft[int(len(ft) * 0.99)] * 1000:.1f} ms, worst {ft[-1] * 1000:.0f} ms (worst = BFS / table build pauses)")
    n_pass = sum(1 for l in LOG if l.strip().startswith("PASS"))
    log(f"Result: {n_pass} passed, {len(drv.failures)} failed")
    sys.exit(1 if drv.failures else 0)


if __name__ == "__main__":
    main()
