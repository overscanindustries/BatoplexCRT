"""The pixel scenes: Night City events, Flying Objects, the art."""
import os
import random
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("BATOPLEX_HOME", tempfile.mkdtemp())
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame  # noqa: E402

from batoplex import config, saver, saveropts, savers, tokens  # noqa: E402


def make(kind, seed=1, **opts):
    st = config.Settings(os.path.join(tempfile.mkdtemp(), "s.json"))
    # The old wide-tank simulations still exercise shared movement code directly.
    wide = kind == "aquarium" and "tank" in opts
    if kind == "aquarium":
        st["saver_opts"] = {kind: opts}
    else:
        for k, v in opts.items():
            saveropts.put(st, kind, k, v)
    app = types.SimpleNamespace(settings=st, images=None, src_gen=1, sources=None,
                                secrets=types.SimpleNamespace(get=lambda k, d=None: d),
                                saver=None)
    t = [0.0]
    sv = saver.Screensaver(app, clock=lambda: t[0] / 1000, rng=random.Random(seed),
                           ms=lambda: t[0], kind=kind)
    if wide:
        from batoplex.savers import aquarium
        sv.rng = random.Random(seed)
        sv.impl = aquarium.Saver(sv, opts)
    app.saver = sv
    return sv, t


class TestScenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_art_sheets_load(self):
        from batoplex.savers import aquarium as aq
        for name, n in (("toaster", 4), ("tv", 4), ("toast", 1), ("decor", 5),
                        ("land1", 5), ("land2", 5), ("vehicles", 5), ("fish_clown", 4), ("fish_tetra", 4),
                        ("fish_angel", 4), ("puffball", 1), ("jelly", 1), ("frog", 4), ("critters", 5),
                        ("reefdecor", 6), ("big", 2), ("plants", 5), ("seaturtle", 4),
                        ("slider", 4), ("turn_seaturtle", 2), ("turn_slider", 2), ("wall_reef", 1),
                        ("wall_fresh", 1)) + tuple(("fish_" + k, 4) for k in aq.SPECIES if k != "jelly"):
            frames = savers.sheet(name, n)
            self.assertEqual(len(frames), n, name)
            for f in frames:
                self.assertGreater(f.get_bounding_rect().w, 4, name)    # each cell drew
        old, savers.ART_DIR = savers.ART_DIR, tempfile.mkdtemp()
        savers._sheets.clear()
        try:
            for kind in ("flying", "aquarium", "city"):          # an install with no art/
                sv, t = make(kind)
                for _ in range(20):
                    t[0] += tokens.FIELD_MS
                    sv.update()
                sv.draw(pygame.Surface((641, 480)))
        finally:
            savers.ART_DIR = old
            savers._sheets.clear()

    def test_city_events_one_at_a_time_and_each_ends(self):
        sv, t = make("city", 4)
        c = sv.impl
        seen, starts = set(), []
        for f in range(60 * 60 * 12):                       # 12 minutes at 60 fields
            was = c.event
            t[0] += tokens.FIELD_MS
            sv.update()
            if c.event is not None and was is None:
                starts.append(t[0] / 1000.0)
                seen.add(c.event["kind"])
        self.assertGreaterEqual(len(starts), 3)
        gaps = [b - a for a, b in zip(starts, starts[1:])]
        self.assertTrue(all(gap >= 120 for gap in gaps), gaps)
        for kind in ("ufo", "blimp", "train", "fireworks"):
            c.event, c.sparks = None, []
            c.start_event(kind)
            for _ in range(60 * 90):                        # each ends within 90 s
                t[0] += tokens.FIELD_MS
                sv.update()
                if c.event is None:
                    break
            self.assertIsNone(c.event, kind)

    def test_flying_objects_kinds_and_respawn(self):
        sv, t = make("flying", 2, objects="tvs")
        f = sv.impl
        self.assertEqual({o.kind for o in f.objs}, {"tv"})
        for _ in range(60 * 60):
            t[0] += tokens.FIELD_MS
            sv.update()
            for o in f.objs:
                w, h = f._size(o.kind)
                self.assertTrue(-w - 8 <= o.x <= f.W + 24 and -h - 24 <= o.y <= f.H + 8)
        sv, t = make("flying", 2)
        self.assertEqual({o.kind for o in sv.impl.objs} - {"toaster", "toast"}, set())


class TestAquarium(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def run_for(self, sv, t, seconds, each=None):
        for f in range(int(seconds * 60)):
            t[0] += tokens.FIELD_MS
            sv.update()
            if each:
                each(f)

    def test_classic_keeps_all_fish_inside_the_glass(self):
        a = make("aquarium", 19, pan="fast")[0].impl
        self.assertTrue(a.classic)
        self.assertEqual(len(a.fish), 7)
        self.assertEqual((a.far, a.turtles, a.frogs, a.walkers), ([], [], [], []))
        self.assertEqual(set(a.rare_list()), {"air", "feed", "bubbles", "ride", "moon"})
        a.start_event("feed")
        seen = 0
        for i in range(1800):
            a.step(1 / 30, i / 30)
            if i % 30 == 0:
                a.render(a.canvas)
            seen = max(seen, len(a.meals))
            self.assertEqual((a.view, a.view_v, a.glide), (0, 0, None))
            for f in a.fish:
                self.assertTrue(f.body.w / 2 <= f.x <= a.W - f.body.w / 2)
                self.assertGreaterEqual(f.vx * f.face, -1e-6)
        self.assertEqual(seen, 2)
        self.assertEqual((a.flakes, a.meals), ([], {}))
        f = next(f for f in a.fish if f.name == "cory")
        f.x = 16
        a._show("air")
        self.assertIsNone(a.glide)

    def test_classic_shrimp_and_snail_are_optional(self):
        a = make("aquarium", 5)[0].impl
        self.assertEqual(len(a.colony.shrimp), 2)
        self.assertEqual(len(a.colony.grazers), 2)
        self.assertIsNotNone(a.colony.snail)
        shrimp_only = make("aquarium", 5, shrimp="only")[0].impl
        self.assertIsNone(shrimp_only.colony.snail)
        self.assertEqual(len(shrimp_only.colony.grazers), 2)
        self.assertIsNone(make("aquarium", 5, shrimp=False)[0].impl.colony)
        self.assertIsNone(make("aquarium", 5, tank="fresh", shrimp=True)[0].impl.colony)

    def test_classic_tank_details_survive_scaling(self):
        from batoplex.savers import planted
        for name in ("cherry", "blue", "foot", "diffuser", "tube", "bubble", "gravel"):
            sprite, = savers.sheet("classic_" + name, 1)
            self.assertGreater(sprite.get_bounding_rect().width, 5, name)
        bed = planted.gravel(320, 36)
        self.assertEqual(bed.get_at((160, 0)).a, 0)
        self.assertTrue(all(bed.get_at((x, 35)).a == 255 for x in range(320)))
        air = planted.AirStone(12, 210)
        for radius, rim in air.bubbles.items():
            center = rim.get_at((radius, radius)).a
            self.assertLess(center, max(rim.get_at((radius, y)).a for y in range(radius)))

    def test_shrimp_keep_their_colors_and_stripe_in_motion(self):
        from batoplex.savers import invertebrates as inv
        colony = make("aquarium", 5)[0].impl.colony
        for art, palette in ((colony.cherry, inv.CHERRY), (colony.blue, inv.BLUE)):
            for frames in (art.frames, art.kicks, art.small):
                for right, left in zip(frames[1], frames[-1]):
                    self.assertEqual(pygame.image.tobytes(left, "RGBA"),
                                     pygame.image.tobytes(pygame.transform.flip(right, True, False), "RGBA"))
                    for key in ("r", "h"):
                        marking = pygame.mask.from_threshold(right, palette[key], (1, 1, 1, 255))
                        self.assertGreater(marking.count(), 2)
        self.assertGreater(inv.CHERRY["r"][0], inv.CHERRY["r"][2])
        self.assertGreater(inv.BLUE["r"][2], inv.BLUE["r"][0])

    def test_classic_fish_lighting_preserves_source_and_transparency(self):
        from batoplex.savers import planted
        source = pygame.Surface((3, 1), pygame.SRCALPHA)
        source.set_at((0, 0), (17, 9, 25, 255))
        source.set_at((1, 0), (100, 90, 80, 133))
        original = pygame.image.tobytes(source, "RGBA")
        for name in saveropts.aq_choices("classic"):
            lit = planted.fish_colors(source, name)
            self.assertEqual(pygame.image.tobytes(source, "RGBA"), original)
            self.assertEqual(lit.get_at((0, 0)), source.get_at((0, 0)))
            self.assertGreater(lit.get_at((1, 0)).g, 90)
            self.assertEqual(lit.get_at((1, 0)).a, 133)
            self.assertEqual(lit.get_at((2, 0)).a, 0)

    def test_shrimp_rides_moving_shell_for_half_a_minute_at_every_pace(self):
        for activity in ("calm", "normal", "lively"):
            a = make("aquarium", 5, activity=activity)[0].impl
            a.rare_key = "air"
            self.assertTrue(a.rare(1))
            self.assertEqual(a.rare_key, "ride")
            c = a.colony
            g = c.grazers[0]
            aboard = []
            for _ in range(60 * 30):
                c.step(a.pace / 30, [], [], a.pace)
                if g.index == -1 and not g.duration:
                    x, y, _ = g.pose()
                    self.assertEqual(x, c.snail.x)
                    self.assertEqual(y, c.bed - 24)
                    aboard.append(x)
            self.assertGreaterEqual(len(aboard), 30 * 30)
            self.assertLessEqual(len(aboard), 45 * 30 + 1)
            self.assertGreater(max(aboard) - min(aboard), 5)
            self.assertNotEqual(g.index, -1)
        for option in (False, "only"):
            self.assertNotIn("ride", make("aquarium", 5, shrimp=option)[0].impl.rare_list())

    def test_mystery_snail_stays_on_gravel_during_turns(self):
        colony = make("aquarium", 3)[0].impl.colony
        canvas = pygame.Surface((320, 240), pygame.SRCALPHA)
        xs = set()
        for t in range(200):
            canvas.fill((0, 0, 0, 0))
            colony.snail.step(t)
            colony.snail.step(t)
            colony.snail.draw(canvas, colony.bed, t)
            bounds = canvas.get_bounding_rect()
            self.assertEqual(bounds.bottom, colony.bed + 7)
            self.assertGreaterEqual(bounds.top, colony.bed - 28)
            xs.add(bounds.centerx)
        self.assertGreater(len(xs), 25)

    def test_grazers_move_between_perches_and_settle(self):
        colony = make("aquarium", 3)[0].impl.colony
        visited = [set(), set()]
        for _ in range(1800):
            colony.step(1 / 30, [], [])
            for grazer, sites in zip(colony.grazers, visited):
                if not grazer.duration:
                    sites.add(grazer.index)
        self.assertTrue(all(len(sites) > 1 for sites in visited))

    def test_shrimp_leave_floating_food_and_turn_to_reach_sunken_food(self):
        a = make("aquarium", 5)[0].impl
        colony = a.colony
        left, right = colony.shrimp
        floating = [left.x, 77, 0, 0]
        flakes = [floating, [left.x - 27, colony.bed - 2, 0, 0]]
        colony.step(0.05, [], flakes)
        self.assertGreater(left.turn, 0)
        for _ in range(100):
            colony.step(0.05, [], flakes)
            for shrimp in (left, right):
                self.assertTrue(shrimp.lo <= shrimp.x <= shrimp.hi)
        self.assertEqual(flakes, [floating])
        self.assertEqual(left.face, -1)
        self.assertEqual(left.nibble, 0)

    def test_shrimp_tail_flick_and_landing(self):
        colony = make("aquarium", 5)[0].impl.colony
        left = colony.shrimp[0]
        x = left.x
        fish = types.SimpleNamespace(x=x + 15, y=colony.bed - 10)
        colony.step(0.05, [fish], [])
        colony.step(0.25, [fish], [])
        self.assertLess(left.x, x)
        self.assertGreater(left.height, 10)
        colony.step(0.65, [fish], [])
        self.assertEqual(left.height, 0)
        self.assertEqual(left.x, x - 22)

    def test_shrimp_can_share_the_middle_without_crossing(self):
        colony = make("aquarium", 3)[0].impl.colony
        left, right = colony.shrimp
        left.x, right.x = 133, 187
        flakes = [[160, colony.bed, 0, 0]]
        for _ in range(450):
            colony.step(1 / 30, [], flakes)
            self.assertGreater(right.x - left.x, 19)
        self.assertFalse(flakes)

    def test_classic_cory_passes_through_the_arch_then_leaves(self):
        from batoplex.savers import planted
        a = make("aquarium", 16)[0].impl
        f = next(f for f in a.fish if f.name == "cory")
        f.x, f.y, f.face = 160, 201, 1
        a.time = 1
        for _ in range(20):
            a._aim(f)
            if f.mode == "gate":
                break
        self.assertEqual(f.mode, "gate")
        seen = False
        for _ in range(30 * 25):
            a.step(1 / 30, a.time)
            if abs(f.x - planted.CASTLE_X - 32) < 1:
                a.render(a.canvas)
                self.assertEqual(a.gate.get_at((32, 50)).a, 0)
                self.assertEqual(a.gate.get_at((16, 50)).a, 255)
                seen = True
            if f.mode != "gate":
                break
        self.assertTrue(seen)
        self.assertIsNone(f.mode)
        self.assertGreater(f.x - f.body.w / 2, planted.CASTLE_X + a.gate.get_width())
        self.assertGreater(a.gate_at, a.time)

    def test_tetras_change_the_front_swimmer_without_swimming_backwards(self):
        sv, _ = make("aquarium", 16)
        saveropts.put_aq_species(sv.app.settings, "classic", ["tetra"])
        a = saver.Screensaver(sv.app, clock=lambda: 0, rng=random.Random(16), ms=lambda: 0,
                              kind="aquarium").impl
        front = {-1: set(), 1: set()}
        for _ in range(1800):
            a.step(1 / 30, a.time)
            direction = a.lead.face
            front[direction].add(max(a.fish, key=lambda f: direction * f.x))
            for f in a.fish:
                self.assertGreaterEqual(f.vx * f.face, -1e-6)
        self.assertGreater(max(map(len, front.values())), 1)

    def test_classic_art_has_transparent_edges_and_fits_the_gate(self):
        from batoplex.savers import planted
        for name in ("sword", "fern", "anubias", "wood", "grass", "shell", "stones", "castle"):
            sprite, = savers.sheet("classic_" + name, 1)
            self.assertGreater(sprite.get_bounding_rect().width, 20, name)
            self.assertEqual(sprite.get_at((0, 0)).a, 0, name)
        self.assertGreater(planted.castle().get_at((32, 50)).a, 200)
        self.assertEqual(planted.gate().get_at((32, 50)).a, 0)

    def test_classic_breathing_moves_only_the_gills(self):
        from batoplex.savers import planted
        for name in planted.FINS:
            for direction, frames in planted.breathing(name).items():
                self.assertTrue(any(frame.get_bounding_rect().width for frame in frames), name)
                for frame in frames:
                    x = 0 if direction == -1 else frame.get_width() - 9
                    muzzle = frame.subsurface((x, 0, 9, frame.get_height()))
                    self.assertEqual(muzzle.get_bounding_rect().width, 0, name)

    def test_classic_strokes_keep_each_head_still(self):
        from batoplex.savers import aquarium as aq
        sv, _ = make("aquarium", 5)
        saveropts.put_aq_species(sv.app.settings, "classic", saveropts.aq_choices("classic"))
        a = saver.Screensaver(sv.app, clock=lambda: 0, rng=random.Random(2), ms=lambda: 0,
                              kind="aquarium").impl
        self.assertEqual(set(a.art), set(saveropts.aq_choices("classic")))
        for name, layers in a.art.items():
            body = layers[0]
            side, quarter, front = aq.sheet("classic_" + name, 3)
            self.assertGreater(quarter.get_bounding_rect().width, 4, name)
            self.assertGreater(front.get_bounding_rect().width, 4, name)
            self.assertEqual(side.get_bounding_rect().size, aq.sheet("fish_" + name, 4)[0].get_bounding_rect().size)
            if name == "tetra":
                side = aq.scaled(side, 1.1)
            self.assertEqual((body.w, body.h), side.get_bounding_rect().size)
            for face, frames in body.swim.items():
                w, h = side.get_size()
                head = (0 if face < 0 else w - w // 3, 0, w // 3, h)
                self.assertEqual(len({pygame.image.tobytes(f.subsurface(head), "RGBA")
                                      for f in frames}), 1, name)
                self.assertGreater(len({pygame.image.tobytes(f, "RGBA") for f in frames}), 2, name)

    def test_classic_pauses_at_glass_then_completes_the_turn(self):
        a = make("aquarium", 5)[0].impl
        f = next(f for f in a.fish if f.name == "goldfish")
        f.x, f.y, f.face, f.f0, f.turn = 140, 100, 1, 1, 0.49
        a.look_at = 0
        a._fish_step(f, 1 / 30)
        self.assertGreater(f.look, 0)
        self.assertEqual((f.turn, f.vx), (0.5, 0))
        for _ in range(75):
            a._fish_step(f, 1 / 30)
            self.assertGreaterEqual(f.face * f.vx, -1e-6)
        self.assertIsNone(f.turn)
        self.assertEqual(f.face, -1)

    def test_classic_turn_brakes_progressively(self):
        a = make("aquarium", 5)[0].impl
        f = next(f for f in a.fish if f.name == "goldfish")
        f.turn, f.face, f.f0, f.v = 0, 1, 1, 18
        speeds = [f.v]
        for _ in range(12):
            f.steer(1 / 30)
            speeds.append(f.vx)
        self.assertEqual(speeds, sorted(speeds, reverse=True))
        self.assertLess(max(a - b for a, b in zip(speeds, speeds[1:])), 3)

    def test_classic_pitch_follows_the_swim_path_in_both_directions(self):
        from batoplex.savers import aquarium as aq
        a = make("aquarium", 5)[0].impl
        for face in (-1, 1):
            for direction in (-1, 1):
                f = aq.Fish(a, "goldfish", 150, 105, face)
                a.fish = [f]
                f.tx, f.ty, f.timer = f.x + face * 90, f.y + direction * 50, 10
                for _ in range(30):
                    a._fish_step(f, 1 / 30)
                self.assertLess(f.trim * direction, 0)
                self.assertLess(abs(f.trim), 0.3)
                calls = []
                canvas = types.SimpleNamespace(blit=lambda *args: calls.append(args))
                a._draw_fish(canvas, f, 0)
                body = [args for args in calls if len(args) == 3]
                self.assertEqual(sum(area[2] for _, _, area in body), body[0][0].get_width())
                slope = body[-1][1][1] - body[0][1][1]
                self.assertGreater(slope * face * direction, 0)

    def test_style_population_and_pace(self):
        from collections import Counter
        classic = Counter(goldfish=1, angel=1, discus=1, betta=1, cory=1, guppy=2)
        for style, pace, expected in (
                ("peaceful", 0.7, Counter(goldfish=1, angel=1, guppy=1, cory=1)),
                ("classic", 1.0, classic),
                ("lively", 1.35, classic + Counter(tetra=5, pleco=1))):
            a = make("aquarium", 2, style=style)[0].impl
            self.assertEqual(Counter(f.name for f in a.fish), expected)
            self.assertEqual(a.pace, pace)
            self.assertEqual((len(a.colony.shrimp), len(a.colony.grazers)), (2, 2))
            self.assertIsNotNone(a.colony.snail)

    def test_classic_stock_and_custom_species(self):
        sizes = [len(make("aquarium", 2, fish=n)[0].impl.fish) for n in ("few", "normal", "many")]
        self.assertEqual(sizes, [4, 7, 13])
        sv, _ = make("aquarium", 2)
        saveropts.put_aq_species(sv.app.settings, "classic", ["tetra", "pleco"])
        a = saver.Screensaver(sv.app, clock=lambda: 0, rng=random.Random(2), ms=lambda: 0,
                              kind="aquarium").impl
        self.assertEqual({f.name for f in a.fish}, {"tetra", "pleco"})
        self.assertEqual(len(a.fish), 6)

    def test_each_tank_has_its_own_animals(self):
        from batoplex.savers import aquarium as aq
        for tank, frogs, turtles in (("reef", 0, {"seaturtle"}), ("fresh", 2, {"slider"}),
                                     ("mixed", 2, {"seaturtle", "slider"})):
            sv, t = make("aquarium", 3, tank=tank)
            a = sv.impl
            kinds = {f.name for f in a.fish}
            self.assertTrue(all(aq.SPECIES[k][0] == tank for k in kinds) or tank == "mixed", kinds)
            self.assertGreaterEqual(len(kinds), 7, tank)
            self.assertEqual(len(a.frogs), frogs, tank)
            self.assertEqual({x.kind for x in a.turtles}, turtles, tank)
        few, _t = make("aquarium", 3, tank="reef", fish="few")
        many, _t = make("aquarium", 3, tank="reef", fish="many")
        self.assertLess(len(few.impl.fish), len(many.impl.fish))

    def test_animals_stay_in_the_water_and_frogs_and_turtles_breathe(self):
        from batoplex.savers import aquarium as aq
        sv, t = make("aquarium", 7, tank="mixed")
        a = sv.impl
        seen = {"air": set(), "turtle_air": set()}

        def check(_f):
            for f in a.fish:
                w, h = f.size()
                self.assertTrue(-1 <= f.x - w / 2 and f.x + w / 2 <= aq.TANK_W + 1, f.name)
                self.assertTrue(aq.SURF <= f.y <= aq.SAND_Y + 4, (f.name, f.y))
            for g in a.frogs:
                self.assertTrue(aq.SURF < g.y <= aq.SAND_Y and 0 < g.x < aq.TANK_W)
                if g.state == "air":
                    seen["air"].add(id(g))
            for x in a.turtles:
                self.assertTrue(aq.SURF < x.y <= aq.SAND_Y and 0 < x.x < aq.TANK_W)
                if x.state == "air":
                    seen["turtle_air"].add(x.kind)
        self.run_for(sv, t, 60 * 6, check)
        self.assertEqual(len(seen["air"]), 2)                   # each frog went up for air
        self.assertEqual(seen["turtle_air"], {"seaturtle", "slider"})
        self.assertTrue(all(0 <= w.x <= aq.TANK_W for w in a.walkers))

    def test_fish_never_swim_backwards_and_turn_through_the_three_quarter_view(self):
        sv, t = make("aquarium", 5, tank="mixed")
        a = sv.impl
        turned = set()

        def check(_f):
            for f in [x for x in a.fish if x.habit != "jelly"] + a.far + a.turtles:
                if f.turn is None:
                    self.assertGreaterEqual(f.vx * f.face, -1e-6, getattr(f, "name", "turtle"))
                else:
                    turned.add(id(f))
                    self.assertGreaterEqual(f.vx * f.f0 * (1 if f.turn < 0.5 else -1), -1e-6)
        self.run_for(sv, t, 60 * 3, check)
        self.assertGreater(len(turned), 5)
        b = a.art["goldfish"][0]
        self.assertTrue(b.q)
        self.assertIsNone(a.turtle_art["slider"].q)              # its turn art is another turtle

    def test_first_pan_has_no_startup_jump(self):
        a = make("aquarium", 5)[0].impl
        a.step(1 / 60, 0)
        self.assertLess(abs(a.view_v), 4)

    def test_swimming_fish_move_forward_on_screen(self):
        from batoplex.savers import aquarium as aq
        a = make("aquarium", 5, tank="mixed", activity="calm", pan="fast")[0].impl
        positions = []
        canvas = types.SimpleNamespace(blit=lambda img, pos: positions.append(pos[0]))
        for face, phase in ((1, 0.25), (-1, 0.75)):
            for layer, scale in ((0, 1), (2, aq.FAR_PAN)):
                a.phase = phase
                a._pan(0)
                f = aq.Fish(a, "discus", a.view * scale + 120, 110, face, layer)
                f.timer, f.tx = 10, f.x + face * 100
                positions.clear()
                for _ in range(120):
                    a._pan(1 / 30)
                    (a._deep_step if layer else a._fish_step)(f, 1 / 30)
                    a._draw_fish(canvas, f, a.view * scale)
                self.assertEqual(len(positions), 120)
                self.assertEqual(positions, sorted(positions, reverse=face < 0))

    def test_school_keeps_space_between_fish(self):
        a = make("aquarium", 5, tank="mixed", feed="off")[0].impl
        school = [f for f in a.fish if f.habit == "school"]
        crowded = samples = 0
        for i in range(1800):
            a.step(1 / 30, i / 30)
            if i % 10 == 0:
                for j, f in enumerate(school):
                    samples += 1
                    crowded += any(abs(f.x - g.x) < f.body.w / 2 and abs(f.y - g.y) < f.body.h / 2
                                   for g in school[:j])
        self.assertLess(crowded, samples * 0.1)

    def test_one_flake_does_not_pull_the_whole_school_to_one_point(self):
        a = make("aquarium", 5, tank="fresh")[0].impl
        school = [f for f in a.fish if f.habit == "school"]
        a.flakes = [[a.lead.x, a.lead.y - 30, 0.0, 0.0]]
        a.step(1 / 30, 0)
        self.assertGreater(len({(f.tx, f.ty) for f in school}), 1)

    def test_fish_turns_before_the_glass_even_during_a_pause(self):
        a = make("aquarium", 5, tank="fresh")[0].impl
        f = next(f for f in a.fish if f.name == "discus")
        f.face, f.x = -1, f.body.w / 2 + 6
        f.tx, f.ty, f.resting, f.timer = f.x, f.y, True, 10
        a._fish_step(f, 1 / 30)
        self.assertIsNotNone(f.turn)

    def test_turn_uses_front_view_at_midpoint(self):
        from batoplex.savers import aquarium as aq
        a = make("aquarium", 5, tank="mixed")[0].impl
        f = next(f for f in a.fish if f.name == "goldfish")
        f.turn = 0.5
        self.assertIs(a._turn_img(f.body, f), aq.sheet("fish_goldfish", 4)[3])

    def test_a_paused_fish_does_not_slide_back_on_the_screen_in_the_pan(self):
        for activity, pan in (("normal", "normal"), ("calm", "fast"), ("lively", "slow")):
            for name in ("clown", "lion"):
                sv, t = make("aquarium", 5, tank="reef", activity=activity, pan=pan)
                a = sv.impl
                self.run_for(sv, t, 2)
                f = [x for x in a.fish if x.name == name][0]
                a.event = None
                a.phase = 0.25                                   # the pan at its fastest, right
                a._pan(0.0)
                f.face, f.turn, f.x, f.y = 1, None, a.view + 100, 120.0
                f.tx, f.ty, f.timer, f.resting, f.mode = f.x, f.y, 30.0, True, None
                f.v = f.speed                                    # it swam here, then paused
                last, seen, t0 = [f.x - a.view], [], t[0]

                def check(_f):
                    x = f.x - a.view
                    self.assertIsNone(f.turn, (activity, name))   # a pause: no turn
                    if a.view_v > 1.0 and t[0] - t0 > 1500:       # (a slow fish eases up)
                        seen.append(1)
                        self.assertGreaterEqual(x, last[0] - 0.01, (activity, name))
                    last[0] = x
                self.run_for(sv, t, 5, check)
                self.assertGreater(len(seen), 60)

    def test_a_paused_fish_goes_to_a_flake(self):
        sv, t = make("aquarium", 5, tank="reef", activity="calm", pan="fast")
        a = sv.impl
        self.run_for(sv, t, 2)
        f = [x for x in a.fish if x.name == "clown"][0]
        a.event = None
        a.phase = 0.25                                           # the pan goes the way it faces
        a._pan(0.0)
        f.face, f.turn, f.x, f.y = 1, None, a.view + 160, 120.0
        f.tx, f.ty, f.timer, f.resting, f.mode = f.x, f.y, 5.0, True, None
        a.flakes = [[f.x - 60, 120.0, 0.0, 0.0]]
        self.run_for(sv, t, 3)
        self.assertEqual(f.face, -1)                             # it turned to the flake
        self.assertFalse(f.resting)

    def test_feed_time_brings_the_fish_and_the_flakes_go(self):
        sv, t = make("aquarium", 4, tank="fresh")
        a = sv.impl
        self.run_for(sv, t, 2)
        a.event = None
        a.start_event("feed")
        self.run_for(sv, t, 4)
        self.assertTrue(a.flakes)
        eaten = []
        n = [len(a.flakes)]

        def count(_f):
            if len(a.flakes) < n[0]:
                eaten.append(1)
            n[0] = len(a.flakes)
        self.run_for(sv, t, 60, count)
        self.assertTrue(eaten)
        self.assertEqual(a.flakes, [])                           # eaten, or gone in 40 s

    def test_puffer_puffs_and_shark_passes(self):
        sv, t = make("aquarium", 2, tank="reef")
        a = sv.impl
        puffer = [f for f in a.fish if f.habit == "puffer"][0]
        puffed = []
        self.run_for(sv, t, 150, lambda _f: puffed.append(puffer.puffed > 0) if _f % 30 == 0 else None)
        self.assertTrue(any(puffed) and not all(puffed))
        a.event = None
        a.start_event("shark")
        self.run_for(sv, t, 60)
        self.assertNotEqual((a.event or {}).get("kind"), "shark")   # it went across and out
        sv.draw(pygame.Surface((641, 480)))

    def test_options_species_and_one_event_at_a_time(self):
        sv, t = make("aquarium", 4, tank="mixed", frogs=0, turtles=False, crabs=False,
                     feed="off", big=False, bursts=False, moon="always")
        a = sv.impl
        self.assertEqual((a.frogs, a.turtles, a.walkers, a.ev_every), ([], [], [], {}))
        self.run_for(sv, t, 20)
        self.assertEqual((a.event, a.night), (None, 1.0))
        st = sv.app.settings
        saveropts.put_aq_species(st, "mixed", ["clown", "pleco", "goldfish", "jelly"])
        from batoplex.savers import aquarium
        b = aquarium.Saver(sv, st["saver_opts"]["aquarium"])
        self.assertEqual({f.name for f in b.fish}, {"clown", "pleco", "goldfish", "jelly"})
        self.assertEqual(sum(f.name == "pleco" for f in b.fish), 1)
        self.assertEqual({f.name for f in b.far}, {"goldfish"})   # cruisers only
        sv, t = make("aquarium", 6, tank="reef", feed="often")
        a = sv.impl
        starts, prev = [], [None]

        def watch(_f):
            if a.event is not None and prev[0] is None:
                starts.append(a.event["kind"])
            prev[0] = a.event
            self.assertTrue(all(v > -400 for v in a.due.values()))      # none waits for ever
        self.run_for(sv, t, 60 * 30, watch)
        self.assertGreaterEqual(starts.count("feed"), 9)                 # each 2 to 3 minutes
        self.assertTrue({"bubbles"} & set(starts) and {"shark", "manta"} & set(starts))

    def test_rare_moments_in_preview(self):
        sv, t = make("aquarium", 3, tank="fresh", feed="off")
        sv.preview = True
        a = sv.impl
        ks = a.rare_list()
        self.assertEqual(ks, ["bubbles", "chest", "frog_air", "frog_hang", "turtle", "air", "moon"])
        self.assertTrue(sv.rare(-1))                                     # LB first: the last
        self.assertEqual((a.rare_key, a.label[0]), ("moon", "Moonlight On"))
        self.assertTrue(sv.rare(1))                                      # RB wraps
        self.assertEqual(a.rare_key, "bubbles")
        self.assertEqual(a.event["kind"], "bubbles")
        self.run_for(sv, t, 1)
        g = a.frogs[0]
        g.x = a.view + a.W + 200 if a.view < 200 else a.view - 200      # out of view
        for f in a.frogs[1:]:
            f.x = g.x
        a.rare_key = "chest"
        sv.rare(1)
        self.assertIsNotNone(a.glide)
        before = a.view
        self.run_for(sv, t, 2.2)
        self.assertIsNone(a.glide)
        self.assertLess(abs(a.view + a.W / 2 - g.x), abs(before + a.W / 2 - g.x))
        v0 = a.view
        self.run_for(sv, t, 0.2)
        self.assertLess(abs(a.view - v0), 2)                             # the pan goes on, no jump
        seen = []
        self.run_for(sv, t, 25, lambda _f: seen.append(g.state))
        self.assertIn("air", seen)
        surf = pygame.Surface((641, 480))
        a.label = None
        sv.draw(surf)


class TestThreeD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_maze_reachable_walker_exits_and_ray_distance(self):
        from batoplex.savers import maze
        rng = random.Random(5)
        m = maze.make_maze(rng)
        n = maze.SIZE
        seen, todo = {(1, 1)}, [(1, 1)]
        while todo:
            x, y = todo.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if m[q[1]][q[0]] == 0 and q not in seen:
                    seen.add(q)
                    todo.append(q)
        self.assertTrue(all((2 * i + 1, 2 * j + 1) in seen for i in range(n) for j in range(n)))
        sv, t = make("maze", 5)
        z = sv.impl
        first = z.m
        for _ in range(60 * 60 * 20):                       # 20 minutes: it reaches the exit
            t[0] += tokens.FIELD_MS
            sv.update()
            if z.m is not first:
                break
        self.assertIsNot(z.m, first)
        z.m = [[1, 1, 1], [1, 0, 1], [1, 1, 1]]
        z.x, z.y = 1.5, 1.5
        for ang in (0.0, 1.5707963, 3.14159265):
            d, _side, _u = z.cast(ang)
            self.assertAlmostEqual(d, 0.5, places=3)

    def test_shuffle_changes_on_time_never_twice_and_set_never_empty(self):
        sv, t = make("shuffle", 3, every=5)
        seen = [sv.type]
        for _ in range(60 * 60 * 16):
            t[0] += tokens.FIELD_MS
            sv.update()
            if sv.type != seen[-1]:
                seen.append(sv.type)
        self.assertEqual(len(seen), 4)                          # 0, 5, 10, 15 minutes
        self.assertNotIn("shuffle", seen)
        st = sv.app.settings
        saveropts.put_extra(st, "shuffle", "set", [])
        self.assertTrue(saveropts.shuffle_set(st))
        saveropts.put_extra(st, "shuffle", "set", ["pong"])
        sv, t = make("shuffle", 3)
        sv.app.settings = st
        self.assertEqual(saveropts.shuffle_set(st), ["pong"])


if __name__ == "__main__":
    unittest.main()
