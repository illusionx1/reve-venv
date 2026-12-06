"""Phases 3-5: Pygame GUI for Reve's Puzzle (play, solver animation, hints, compare screen).

Run:  python gui.py        (or  python gui.py 8  to start with 8 disks)
Play:   drag a top disk to another peg (or click a peg, then click the target).
        U / Ctrl+Z = undo, R = reset, Up / Down = more / fewer disks (3-8), Esc = quit.
Solver: press 1 (Alg 1, decrease-and-conquer) or 2 (Alg 2, BFS) or use the buttons.
        Space = play/pause, Right arrow = single step, speed buttons = 0.5x ... 16x.
        R resets and goes back to play mode.
Hint:   H shows the next best move (from the BFS distance table) for your current position.
Compare: C opens a screen that runs both algorithms for n = 3..8 and shows moves, time and work.
"""
import colorsys
import sys
import time

import pygame

from engine import Game, peg_stacks, tops, goal_state
from alg1_decrease_conquer import solve_alg1
import math

from alg2_bfs import build_distance_table, bfs_solve, bfs_solve_stats, best_hint

W, H = 1000, 730
FPS = 60
MIN_N, MAX_N = 3, 8

BG = (18, 22, 33)
PANEL = (28, 34, 50)
TEXT = (232, 236, 245)
MUTED = (140, 150, 175)
PEG = (88, 98, 125)
BASE = (58, 66, 90)
GOAL = (80, 200, 140)
BAD = (235, 80, 90)
ACCENT = (110, 140, 255)

PEG_X = [130 + i * 247 for i in range(4)]       # x centre of pegs 1..4
BASE_Y = 540                                      # top of the base plate
DISK_H = 28
PEG_H = 300
SPEEDS = [0.5, 1, 2, 4, 8, 16]
MOVE_SECONDS = 0.7                                # one animated move at 1x speed
LIFT_Y = BASE_Y - PEG_H - 24                      # height disks are lifted to


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def disk_color(d, n):
    hue = 0.58 - 0.58 * (d - 1) / max(n - 1, 1)   # blue (small) -> red (big)
    r, g, b = colorsys.hsv_to_rgb(hue % 1.0, 0.62, 0.95)
    return int(r * 255), int(g * 255), int(b * 255)


def disk_width(d, n):
    lo, hi = 56, 210
    return int(lo + (hi - lo) * (d - 1) / max(n - 1, 1))


class Button:
    def __init__(self, rect, label, action, small=False):
        self.rect, self.label, self.action, self.small = pygame.Rect(rect), label, action, small

    def draw(self, surf, font, mouse, small_font=None):
        if self.small and small_font:
            font = small_font
        hot = self.rect.collidepoint(mouse)
        pygame.draw.rect(surf, (52, 62, 92) if hot else (38, 46, 70), self.rect, border_radius=8)
        pygame.draw.rect(surf, ACCENT if hot else (60, 70, 100), self.rect, 1, border_radius=8)
        label = self.label() if callable(self.label) else self.label
        img = font.render(label, True, TEXT)
        surf.blit(img, img.get_rect(center=self.rect.center))


class App:
    def __init__(self, n=4):
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("Reve's Puzzle - 4-Peg Tower of Hanoi")
        self.clock = pygame.time.Clock()
        self.f_big = pygame.font.SysFont("segoeui,helvetica,arial,dejavusans", 34, bold=True)
        self.f_mid = pygame.font.SysFont("segoeui,helvetica,arial,dejavusans", 22)
        self.f_sm = pygame.font.SysFont("segoeui,helvetica,arial,dejavusans", 17)
        self.tables = {}
        self.buttons = [
            Button((30, 590, 110, 40), "Undo (U)", self.undo),
            Button((150, 590, 110, 40), "Reset (R)", self.reset),
            Button((270, 590, 110, 40), "Hint (H)", self.show_hint),
            Button((500, 30, 125, 36), "Compare (C)", self.open_compare, True),
            Button((730, 590, 40, 40), "-", lambda: self.set_n(self.game.n - 1)),
            Button((900, 590, 40, 40), "+", lambda: self.set_n(self.game.n + 1)),
            Button((30, 645, 260, 40), "1:  Alg 1 - Decrease & Conquer", lambda: self.start_solver(1), True),
            Button((300, 645, 130, 40), "2:  Alg 2 - BFS", lambda: self.start_solver(2), True),
            Button((440, 645, 135, 40), lambda: "Pause (Space)" if self.solver and self.solver["playing"]
                   else "Play (Space)", self.toggle_play, True),
            Button((585, 645, 100, 40), "Step (>)", self.step, True),
            Button((730, 645, 40, 40), "-", lambda: self.change_speed(-1)),
            Button((900, 645, 40, 40), "+", lambda: self.change_speed(1)),
        ]
        self.solver = None        # active solver run, see start_solver()
        self.hint = None          # (disk, from_peg, to_peg) currently suggested
        self.hints_used = 0
        self.msg_color = BAD
        self.compare_open = False
        self.compare_rows = None
        self.close_btn = Button((W // 2 - 60, 678, 120, 38), "Close (Esc)", self.close_compare)
        self.speed_i = 1
        self.drag = None          # dict(disk, src, pos, offset)
        self.selected = None      # peg chosen by click-click
        self.snap = None          # dict(disk, frm(x,y), t) for rejected drops
        self.flash = 0.0
        self.msg = ""
        self.set_n(n)

    # ---- game control -------------------------------------------------
    def set_n(self, n):
        n = max(MIN_N, min(MAX_N, n))
        self.game = Game(n)
        if n not in self.tables:
            self.tables[n] = build_distance_table(n)
        self.par = self.tables[n][self.game.state]
        self.drag = self.selected = self.snap = None
        self.solver = None
        self.hint, self.hints_used = None, 0
        self.msg = ""

    def reset(self):
        self.game.reset()
        self.drag = self.selected = self.snap = None
        self.solver = None
        self.hint, self.hints_used = None, 0
        self.msg = ""

    def undo(self):
        if self.solver:
            return
        self.game.undo()
        self.hint = None
        self.msg = ""

    # ---- hints (Phase 5) ----------------------------------------------
    def show_hint(self):
        if self.solver or self.compare_open or self.game.solved:
            return
        m = best_hint(self.tables[self.game.n], self.game.state)
        if m:
            self.hint = m
            self.hints_used += 1
            self.msg_color = GOAL
            self.msg = f"Hint: move disk {m[0]} from peg {m[1]} to peg {m[2]}"

    # ---- compare screen (Phase 5) -------------------------------------
    def open_compare(self):
        self.compare_open = True
        self.drag = self.selected = None
        if self.compare_rows is None:
            self.draw(0.0)                                   # show the board, then a loading note
            note = self.f_big.render("Running both algorithms...", True, TEXT)
            self.screen.blit(note, note.get_rect(center=(W // 2, H // 2)))
            pygame.display.flip()
            self.compare_rows = self.run_compare()

    def close_compare(self):
        self.compare_open = False

    @staticmethod
    def run_compare():
        rows = []
        for n in range(MIN_N, MAX_N + 1):
            reps = 100
            t0 = time.perf_counter()
            for _ in range(reps):
                m1 = solve_alg1(n)
            a1_us = (time.perf_counter() - t0) / reps * 1e6
            t0 = time.perf_counter()
            m2, seen = bfs_solve_stats(n)
            bfs_ms = (time.perf_counter() - t0) * 1000
            rows.append(dict(n=n, three=2 ** n - 1, a1=len(m1), a1_us=a1_us,
                             a2=len(m2), a2_ms=bfs_ms, seen=seen, total=4 ** n))
        return rows

    # ---- solver animation (Phase 4) -----------------------------------
    def start_solver(self, which):
        """Reset the board, compute the full move list with the chosen algorithm, and animate it."""
        self.reset()
        n = self.game.n
        t0 = time.perf_counter()
        moves = solve_alg1(n) if which == 1 else bfs_solve(n)
        ms = (time.perf_counter() - t0) * 1000
        name = "Alg 1 (decrease-and-conquer)" if which == 1 else "Alg 2 (BFS)"
        self.solver = dict(name=name, moves=moves, idx=0, playing=True, anim=None,
                           info=f"computed {len(moves)} moves in {ms:.1f} ms")

    def toggle_play(self):
        sv = self.solver
        if sv and sv["idx"] < len(sv["moves"]):
            sv["playing"] = not sv["playing"]

    def step(self):
        sv = self.solver
        if sv and sv["anim"] is None and sv["idx"] < len(sv["moves"]):
            sv["playing"] = False
            self.begin_anim()

    def change_speed(self, d):
        self.speed_i = max(0, min(len(SPEEDS) - 1, self.speed_i + d))

    def begin_anim(self):
        sv = self.solver
        d, a, b = sv["moves"][sv["idx"]]
        st = peg_stacks(self.game.state)
        r0 = self.disk_rect(a, len(st[a]) - 1, d)
        r1 = self.disk_rect(b, len(st[b]), d)
        sv["anim"] = dict(move=(d, a, b), t=0.0, p0=r0.center, p1=r1.center)

    def update(self, dt):
        sv = self.solver
        if not sv:
            return
        if sv["anim"] is None and sv["playing"] and sv["idx"] < len(sv["moves"]):
            self.begin_anim()
        an = sv["anim"]
        if an:
            an["t"] += dt * SPEEDS[self.speed_i] / MOVE_SECONDS
            if an["t"] >= 1.0:
                d, a, b = an["move"]
                self.game.move(a, b)
                sv["idx"] += 1
                sv["anim"] = None
                if sv["idx"] >= len(sv["moves"]):
                    sv["playing"] = False

    def anim_center(self, an):
        """Disk path: lift, slide across, drop."""
        (x0, y0), (x1, y1), t = an["p0"], an["p1"], an["t"]
        if t < 0.25:
            u = smooth(t / 0.25)
            return x0, y0 + (LIFT_Y - y0) * u
        if t < 0.75:
            u = smooth((t - 0.25) / 0.5)
            return x0 + (x1 - x0) * u, LIFT_Y
        u = smooth((t - 0.75) / 0.25)
        return x1, LIFT_Y + (y1 - LIFT_Y) * u

    def try_move(self, src, dst):
        if src == dst:
            return True
        ok = self.game.move(src, dst)
        if not ok:
            self.flash, self.msg = 0.4, "Illegal: bigger disk can't go on smaller."
            self.msg_color = BAD
        else:
            self.msg = ""
            self.hint = None
        return ok

    # ---- geometry -----------------------------------------------------
    def disk_rect(self, peg, level, d):
        w = disk_width(d, self.game.n)
        return pygame.Rect(PEG_X[peg - 1] - w // 2, BASE_Y - (level + 1) * DISK_H, w, DISK_H - 3)

    def peg_at(self, x):
        best = min(range(4), key=lambda i: abs(PEG_X[i] - x))
        return best + 1 if abs(PEG_X[best] - x) < 123 else None

    # ---- events -------------------------------------------------------
    def handle(self, e):
        if e.type == pygame.QUIT:
            return False
        if self.compare_open:                               # compare screen swallows other input
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_c):
                self.close_compare()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.close_btn.rect.collidepoint(e.pos):
                self.close_compare()
            return True
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                return False
            if e.key == pygame.K_h:
                self.show_hint()
            elif e.key == pygame.K_c:
                self.open_compare()
            elif e.key == pygame.K_u or (e.key == pygame.K_z and e.mod & pygame.KMOD_CTRL):
                self.undo()
            elif e.key == pygame.K_r:
                self.reset()
            elif e.key == pygame.K_1:
                self.start_solver(1)
            elif e.key == pygame.K_2:
                self.start_solver(2)
            elif e.key == pygame.K_SPACE:
                self.toggle_play()
            elif e.key == pygame.K_RIGHT:
                self.step()
            elif e.key == pygame.K_UP:
                self.set_n(self.game.n + 1)
            elif e.key == pygame.K_DOWN:
                self.set_n(self.game.n - 1)
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(e.pos):
                    b.action()
                    return True
            if self.game.solved or self.solver:
                return True
            peg = self.peg_at(e.pos[0])
            if peg is None or e.pos[1] > BASE_Y + 20:
                return True
            if self.selected is not None:                  # second click of click-click
                self.try_move(self.selected, peg)
                self.selected = None
                return True
            d = tops(self.game.state).get(peg)
            if d is not None:
                level = len(peg_stacks(self.game.state)[peg]) - 1
                r = self.disk_rect(peg, level, d)
                self.drag = dict(disk=d, src=peg, pos=e.pos, down=e.pos,
                                 off=(e.pos[0] - r.centerx, e.pos[1] - r.centery), moved=False)
        elif e.type == pygame.MOUSEMOTION and self.drag:
            self.drag["pos"] = e.pos
            if abs(e.pos[0] - self.drag["down"][0]) + abs(e.pos[1] - self.drag["down"][1]) > 8:
                self.drag["moved"] = True
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
            dr, self.drag = self.drag, None
            dst = self.peg_at(e.pos[0])
            if not dr["moved"]:                            # plain click: select this peg
                self.selected = dr["src"]
            elif dst is None or not self.try_move(dr["src"], dst):
                level = len(peg_stacks(self.game.state)[dr["src"]]) - 1
                self.snap = dict(disk=dr["disk"], t=0.0,
                                 frm=(e.pos[0] - dr["off"][0], e.pos[1] - dr["off"][1]),
                                 to=self.disk_rect(dr["src"], level, dr["disk"]).center)
        return True

    # ---- drawing ------------------------------------------------------
    def draw_disk(self, center, d, hl=False):
        n = self.game.n
        w = disk_width(d, n)
        r = pygame.Rect(0, 0, w, DISK_H - 3)
        r.center = center
        col = disk_color(d, n)
        pygame.draw.rect(self.screen, (0, 0, 0), r.move(3, 4), border_radius=10)
        pygame.draw.rect(self.screen, col, r, border_radius=10)
        pygame.draw.rect(self.screen, tuple(min(255, c + 45) for c in col),
                         (r.x + 4, r.y + 3, r.w - 8, 5), border_radius=3)
        if hl:
            pygame.draw.rect(self.screen, TEXT, r, 2, border_radius=10)
        img = self.f_sm.render(str(d), True, (20, 24, 36))
        self.screen.blit(img, img.get_rect(center=r.center))

    def draw(self, dt):
        s = self.screen
        s.fill(BG)
        n = self.game.n
        # header
        s.blit(self.f_big.render("Reve's Puzzle", True, TEXT), (30, 22))
        s.blit(self.f_sm.render("4-peg Tower of Hanoi: move every disk from peg 1 to peg 4",
                                True, MUTED), (32, 66))
        # stats panel
        pygame.draw.rect(s, PANEL, (640, 18, 330, 80), border_radius=12)
        mv = self.game.moves_made
        s.blit(self.f_mid.render(f"Moves: {mv}", True, TEXT), (660, 30))
        s.blit(self.f_mid.render(f"Optimal (BFS): {self.par}", True, GOAL), (660, 62))
        left = self.tables[n][self.game.state]
        s.blit(self.f_sm.render(f"Fewest left: {left}", True, MUTED), (835, 34))
        s.blit(self.f_sm.render(f"Hints: {self.hints_used}", True, MUTED), (870, 66))
        # pegs
        for i, x in enumerate(PEG_X):
            if i == 3:
                pygame.draw.rect(s, (24, 52, 46), (x - 118, BASE_Y - PEG_H - 10, 236, PEG_H + 52),
                                 border_radius=14)
            if self.selected == i + 1:
                pygame.draw.rect(s, (40, 50, 85), (x - 118, BASE_Y - PEG_H - 10, 236, PEG_H + 52),
                                 border_radius=14)
            pygame.draw.rect(s, PEG, (x - 6, BASE_Y - PEG_H, 12, PEG_H), border_radius=6)
            pygame.draw.rect(s, BASE, (x - 112, BASE_Y, 224, 14), border_radius=7)
            label = f"Peg {i + 1}" + ("  (goal)" if i == 3 else "  (start)" if i == 0 else "")
            img = self.f_sm.render(label, True, GOAL if i == 3 else MUTED)
            s.blit(img, img.get_rect(center=(x, BASE_Y + 34)))
        # disks
        stacks = peg_stacks(self.game.state)
        for peg, stack in stacks.items():
            for level, d in enumerate(stack):
                if self.drag and self.drag["disk"] == d:
                    continue
                if self.snap and self.snap["disk"] == d:
                    continue
                if self.solver and self.solver["anim"] and self.solver["anim"]["move"][0] == d:
                    continue
                hl = self.selected == peg and level == len(stack) - 1
                self.draw_disk(self.disk_rect(peg, level, d).center, d, hl)
        if self.hint:                                       # ring on the disk + arrow over target peg
            d, a, b = self.hint
            stack = stacks[a]
            ring = self.disk_rect(a, len(stack) - 1, d).inflate(8, 6)
            pygame.draw.rect(s, GOAL, ring, 3, border_radius=12)
            bx = PEG_X[b - 1]
            pygame.draw.rect(s, GOAL, (bx - 118, BASE_Y - PEG_H - 10, 236, PEG_H + 52), 2, border_radius=14)
            pygame.draw.polygon(s, GOAL, [(bx - 14, BASE_Y - PEG_H - 36), (bx + 14, BASE_Y - PEG_H - 36),
                                          (bx, BASE_Y - PEG_H - 14)])
        if self.snap:                                       # rejected drop slides home
            self.snap["t"] += dt / 0.18
            t = min(self.snap["t"], 1.0)
            t = 1 - (1 - t) ** 3
            fx, fy = self.snap["frm"]
            tx, ty = self.snap["to"]
            self.draw_disk((fx + (tx - fx) * t, fy + (ty - fy) * t), self.snap["disk"])
            if self.snap["t"] >= 1.0:
                self.snap = None
        if self.solver and self.solver["anim"]:
            an = self.solver["anim"]
            self.draw_disk(self.anim_center(an), an["move"][0], True)
        if self.drag:
            ox, oy = self.drag["off"]
            self.draw_disk((self.drag["pos"][0] - ox, self.drag["pos"][1] - oy), self.drag["disk"], True)
        # feedback / controls
        if self.flash > 0:
            self.flash -= dt
        if self.msg:
            s.blit(self.f_sm.render(self.msg, True, self.msg_color), (395, 600))
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            b.draw(s, self.f_mid, mouse, self.f_sm)
        s.blit(self.f_mid.render(f"Disks: {n}", True, TEXT), (790, 598))
        s.blit(self.f_mid.render(f"Speed: {SPEEDS[self.speed_i]:g}x", True, TEXT), (775, 653))
        if self.solver:
            sv = self.solver
            txt = f"{sv['name']}: step {sv['idx']}/{len(sv['moves'])}, {sv['info']}"
            if sv["anim"]:
                d, a, b = sv["anim"]["move"]
                txt += f"  |  disk {d}: peg {a} -> peg {b}"
        else:
            txt = "Play yourself, or watch a solver: press 1 (Alg 1) or 2 (Alg 2)."
        s.blit(self.f_sm.render(txt, True, ACCENT if self.solver else MUTED), (32, 698))
        # win banner
        if self.game.solved:
            box = pygame.Rect(W // 2 - 260, 190, 520, 130)
            pygame.draw.rect(s, (22, 30, 48), box, border_radius=16)
            pygame.draw.rect(s, GOAL, box, 2, border_radius=16)
            opt = self.game.moves_made == self.par
            title = "Solved - optimal!" if opt else "Solved!"
            img = self.f_big.render(title, True, GOAL)
            s.blit(img, img.get_rect(center=(W // 2, 228)))
            sub = f"{self.game.moves_made} moves (fewest possible: {self.par})"
            img = self.f_mid.render(sub, True, TEXT)
            s.blit(img, img.get_rect(center=(W // 2, 270)))
            img = self.f_sm.render("Press R to play again or Up/Down to change disks", True, MUTED)
            s.blit(img, img.get_rect(center=(W // 2, 300)))

    def draw_compare(self):
        s = self.screen
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((14, 17, 27, 255))
        s.blit(veil, (0, 0))
        s.blit(self.f_big.render("Alg 1 vs Alg 2", True, TEXT), (50, 24))
        s.blit(self.f_sm.render("Both are run live for n = 3..8. Alg 1 = decrease-and-conquer, "
                                "Alg 2 = brute-force BFS.", True, MUTED), (52, 66))
        cols = [("n", 50), ("3-peg min", 100), ("Alg 1 moves", 210), ("Alg 1 time", 340),
                ("Alg 2 moves", 470), ("Alg 2 time", 600), ("BFS states seen", 730)]
        y = 100
        pygame.draw.rect(s, PANEL, (40, y, 920, 34), border_radius=8)
        for label, x in cols:
            s.blit(self.f_sm.render(label, True, ACCENT), (x, y + 8))
        rows = self.compare_rows or []
        for i, r in enumerate(rows):
            yy = y + 40 + i * 30
            if i % 2 == 0:
                pygame.draw.rect(s, (22, 28, 42), (40, yy - 2, 920, 28), border_radius=6)
            t1 = f"{r['a1_us']:.0f} us" if r["a1_us"] < 1000 else f"{r['a1_us'] / 1000:.2f} ms"
            t2 = f"{r['a2_ms']:.1f} ms"
            vals = [str(r["n"]), str(r["three"]), str(r["a1"]), t1, str(r["a2"]), t2,
                    f"{r['seen']:,} / {r['total']:,}"]
            for (label, x), v in zip(cols, vals):
                s.blit(self.f_sm.render(v, True, TEXT), (x, yy + 3))
        # grouped bar chart, log scale: Alg 1 work (moves) vs Alg 2 work (states discovered)
        cx, cy, cw, ch = 90, 388, 840, 185
        s.blit(self.f_mid.render("Work done (log scale): Alg 1 moves vs Alg 2 states discovered", True, TEXT),
               (50, 342))
        top = 5                                                   # 10^5 = 100,000
        for k in range(top + 1):
            gy = cy + ch - ch * k / top
            pygame.draw.line(s, (40, 48, 70), (cx, gy), (cx + cw, gy))
            lab = "1" if k == 0 else f"1e{k}"
            s.blit(self.f_sm.render(lab, True, MUTED), (cx - 40, gy - 9))
        if rows:
            gw = cw / len(rows)
            for i, r in enumerate(rows):
                gx = cx + i * gw + gw / 2
                for j, (val, col) in enumerate(((r["a1"], GOAL), (r["seen"], (235, 150, 90)))):
                    hgt = ch * math.log10(max(val, 1)) / top
                    bar = pygame.Rect(gx - 44 + j * 46, cy + ch - hgt, 42, hgt)
                    pygame.draw.rect(s, col, bar, border_radius=5)
                    v = self.f_sm.render(f"{val:,}", True, TEXT)
                    s.blit(v, v.get_rect(center=(bar.centerx, bar.y - 10)))
                lab = self.f_sm.render(f"n = {r['n']}", True, TEXT)
                s.blit(lab, lab.get_rect(center=(gx, cy + ch + 16)))
        pygame.draw.rect(s, GOAL, (cx + 230, 618, 14, 14), border_radius=3)
        s.blit(self.f_sm.render("Alg 1 (moves made)", True, TEXT), (cx + 252, 616))
        pygame.draw.rect(s, (235, 150, 90), (cx + 470, 618, 14, 14), border_radius=3)
        s.blit(self.f_sm.render("Alg 2 (states discovered)", True, TEXT), (cx + 492, 616))
        s.blit(self.f_sm.render("Same optimal answer up to n = 8, but BFS work grows like 4^n "
                                "while Alg 1 grows like 2^(n/2).", True, MUTED), (50, 644))
        self.close_btn.draw(s, self.f_sm, pygame.mouse.get_pos())

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000
            for e in pygame.event.get():
                running = self.handle(e) and running
            self.update(dt)
            self.draw(dt)
            if self.compare_open:
                self.draw_compare()
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App(int(sys.argv[1]) if len(sys.argv) > 1 else 4).run()
