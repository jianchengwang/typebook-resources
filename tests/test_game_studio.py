"""Play the shipped puzzles and reject broken games before rebuilding the catalog."""
from collections import deque
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from rebuild_skills import validate
from skill_examples import SavedPage, validate_demo


def shortest_route(board):
    """Track collected stars as well as position so a return trip can cross the same tile."""
    tiles = {(x, y): c for y, line in enumerate(board) for x, c in enumerate(line) if c != '#'}
    start = next(p for p, tile in tiles.items() if tile == 'S')
    stars = frozenset(p for p, tile in tiles.items() if tile == '*')
    queue = deque([(start, stars, 0)])
    seen = {(start, stars)}
    while queue:
        point, remaining, moves = queue.popleft()
        if tiles[point] == 'G' and not remaining:
            return moves
        x, y = point
        for neighbor in [(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)]:
            if neighbor not in tiles or (remaining and tiles[neighbor] == 'G'):
                continue
            state = (neighbor, remaining - {neighbor})
            if state not in seen:
                seen.add(state)
                queue.append((*state, moves + 1))


class GameStudioTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT / 'skills/app-studio'
        cls.spec = json.loads((folder / 'skill.json').read_text())
        cls.guide = (folder / 'SKILL.md').read_text()
        cls.activities = {a['id']: a for a in cls.spec['activities']}

    def test_web_game_development_examples(self):
        folder = ROOT / 'skills/develop-web-game'
        pack = json.loads((folder / 'skill.json').read_text())
        self.assertEqual(pack['command'], folder.name)
        demos = {a['id']: a for a in pack['activities']}
        self.assertEqual(list(demos), ['free', 'sniper', 'snake', 'web'])
        for key, limit in [('snake', 10), ('sniper', 24)]:
            source = demos[key]['demo_i18n']['en']
            invalid = dict(source, words=[dict(w) for w in source['words']])
            word = 'x' * (limit + 1)
            invalid['words'][0].update(word=word, example='Try ' + word + '.')
            with self.assertRaises(ValueError):
                validate_demo(demos[key], 'en', invalid)
        for demo in demos['web']['demo_i18n'].values():
            page = SavedPage()
            page.feed(demo['html'])
            self.assertEqual(page.state, {'lamps':'000', 'moves':0})
            for start in ('000', '100', '011'):
                self.assertEqual(page.transitions['lamps='+start],
                                 [({'lamps':format(int(start,2)^mask,'03b')},{'moves':1}) for mask in (4,3)])

    def test_seven_localized_data_only_games(self):
        self.assertEqual((self.spec['id'], self.spec['command']), ('app-studio', 'app'))
        self.assertEqual(self.spec['title_i18n'], {'en': 'App studio', 'zh-CN': '应用工坊', 'ja': 'アプリ工房'})
        self.assertEqual(list(self.activities), ['build', 'cafe', 'free', 'quest', 'quiz', 'match', 'defend', 'spell', 'listen', 'web'])
        self.assertEqual([a.get('sizes') for a in self.activities.values()],
                         [None, None, None, None, [3, 5, 8], [3, 4, 6], [5, 8, 12], [5, 8, 12], [5, 8, 12], None])
        for key, activity in self.activities.items():
            if key in {'build','cafe','web'}:
                continue
            self.assertEqual(activity['output'], 'game')
            self.assertEqual({*activity['demo_i18n']}, {'en', 'zh-CN', 'ja'})
            for locale, game in activity['demo_i18n'].items():
                self.assertEqual(game['mode'], 'grid' if key == 'free' else key)
                self.assertNotRegex(json.dumps(game), r'<script|https?://|javascript:')
                for invalid in [{'script': 'run()'}, {'url': 'file:///demo'}, {'mode': 'free'},
                                {'theme': 'invalid'}, {'title': 'x' * 101}]:
                    with self.subTest(mode=key, lang=locale, invalid=invalid), self.assertRaises(ValueError):
                        validate_demo(activity, locale, {**game, **invalid})

    def test_beacon_bay_switches_and_shortest_solution_in_every_language(self):
        activity = self.activities['web']
        for lang, demo in activity['demo_i18n'].items():
            page = SavedPage()
            page.feed(demo['html'])
            self.assertEqual(page.state, {"lamps": "101", "moves": 0})
            self.assertEqual(len(page.views), 8)
            self.assertNotIn("lamps=111", page.transitions)
            for mask in range(7):
                buttons = page.transitions["lamps=" + format(mask, "03b")]
                self.assertEqual(buttons, [({"lamps": format(mask ^ switch, "03b")}, {"moves": 1})
                                           for switch in [6, 7, 3]])
            layer = {page.state["lamps"]}
            for step in range(3):
                self.assertNotIn("111", layer)
                layer = {patch["lamps"] for current in layer
                         for patch, cost in page.transitions["lamps=" + current]}
            self.assertIn("111", layer)
            broken = dict(demo, html=demo["html"].replace('data-tb="checkpoint"', 'data-tb="copy"'))
            with self.assertRaises(ValueError):
                validate_demo(activity, lang, broken)

    def test_tracker_and_coach_require_the_full_workflow(self):
        for key, token in [('build', 'data-bind="d7"'), ('cafe', 'data-tb="type"')]:
            item = self.activities[key]
            for locale, demo in item['demo_i18n'].items():
                validate_demo(item, locale, demo)
                with self.assertRaises(ValueError):
                    validate_demo(item, locale, dict(demo, html=demo['html'].replace(token, 'disabled', 1)))

    def test_activity_specific_size_controls(self):
        for index, sizes in [(0, [3]), (1, [4]), (2, [1]), (2, [21]), (3, [2]), (3, [9]), (4, [41])]:
            spec = copy.deepcopy(self.spec)
            spec['activities'][index+2]['sizes'] = sizes
            with self.subTest(index=index, sizes=sizes), self.assertRaises(ValueError):
                validate(spec, self.guide, spec['id'])

    def test_star_hunt_can_meet_the_move_challenge(self):
        for locale, game in self.activities['free']['demo_i18n'].items():
            with self.subTest(locale=locale):
                self.assertEqual(game['theme'], 'space')
                self.assertIn('25', game['goal'])
                self.assertEqual(''.join(game['board']).count('*'), 4)
                self.assertEqual(shortest_route(game['board']), 25)

    def test_grid_needs_reachable_stars_and_finish(self):
        activity = self.activities['free']
        game = activity['demo_i18n']['en']
        for board in [
            ['S..G', '.*..', '....'],                 # too short
            ['S..G', '.*..', '....', '...'],          # ragged
            ['S..G', '..X.', '.*..', '....'],         # unavailable tile
            ['S..G', '....', '....', '....'],         # no stars
            ['S..G', '****', '****', '...*'],         # too many stars
            ['S..G', '.S..', '.*..', '....'],         # duplicate start
            ['S..G', '....', '.*..', '...G'],         # duplicate finish
            ['S..G', '..#.', '.#*#', '..#.'],         # only diagonal access to a star
            ['S.*.', '####', '...G', '....'],         # isolated station
        ]:
            with self.subTest(board=board), self.assertRaises(ValueError):
                validate_demo(activity, 'en', {**game, 'board': board})

    def test_both_viewpoints_can_solve_the_moon_whale_story(self):
        for locale, game in self.activities['quest']['demo_i18n'].items():
            scenes = {s['id']: s for s in game['scenes']}

            def play(*buttons):
                scene = game['scenes'][0]
                for index in buttons:
                    scene = scenes[scene['choices'][index]['to']]
                return scene['ending']

            with self.subTest(locale=locale):
                self.assertEqual(play(0, 1, 1), 'win')
                self.assertEqual(play(1, 2, 1), 'win')
                self.assertEqual(play(0, 0), 'retry')
                self.assertEqual(play(1, 2, 0), 'retry')

    def test_story_rejects_missing_or_duplicate_links_and_trapped_branches(self):
        activity = self.activities['quest']

        def trap(scenes):
            scenes[0]['choices'].append({'label': 'Wait', 'to': 'loop'})
            scenes.append({'id': 'loop', 'text': 'Wait', 'choices': [{'label': 'Wait', 'to': 'loop'}]})

        for mutate in [
            lambda s: s[0]['choices'][0].update(to='missing'),
            lambda s: s[0]['choices'][0].update(label=s[0]['choices'][1]['label']),
            lambda s: s[0]['choices'][0].update(label='x' * 81),
            lambda s: s[1].update(id='start'),
            lambda s: s[0].update(id='!bad'),
            lambda s: s[0].update(text='x' * 401),
            lambda s: s[-1].update(ending='retry'),
            lambda s: s[-1].update(choices=[]),
            lambda s: s.append({'id': 'hidden', 'text': 'Orphan', 'ending': 'retry'}),
            trap,
        ]:
            demo = copy.deepcopy(activity['demo_i18n']['en'])
            mutate(demo['scenes'])
            with self.subTest(line=mutate.__code__.co_firstlineno), self.assertRaises(ValueError):
                validate_demo(activity, 'en', demo)

    def test_shadow_predictions_and_unique_solar_system_pairs(self):
        for locale in ('en', 'zh-CN', 'ja'):
            questions = self.activities['quiz']['demo_i18n'][locale]['questions']
            self.assertEqual([q['options'].index(q['answer']) for q in questions], [1, 0, 2, 1, 0])
            pairs = self.activities['match']['demo_i18n'][locale]['pairs']
            self.assertEqual(len(pairs), 4)
            self.assertEqual(pairs[-1]['left'], {'en': 'Jupiter', 'zh-CN': '木星', 'ja': '木星'}[locale])

    def test_unanswerable_quizzes_and_ambiguous_pairs_rejected(self):
        for key, field, changes in [
            ('quiz', 'questions', [{'answer': 'No such option'}, {'options': ['Yes', 'Yes']},
                                   {'why': ''}, {'prompt': 'x' * 261}]),
            ('match', 'pairs', [{'left': 'Earth'}, {'right': 'Our home planet'}, {'right': 'x' * 51}]),
        ]:
            for change in changes:
                demo = copy.deepcopy(self.activities[key]['demo_i18n']['en'])
                demo[field][0].update(change)
                with self.subTest(activity=key, change=change), self.assertRaises(ValueError):
                    validate_demo(self.activities[key], 'en', demo)
