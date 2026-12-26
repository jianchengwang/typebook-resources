"""Offline checks for official, ready-to-play examples. Keep unsupported fields out of published demos."""
from html.parser import HTMLParser
import json
import re

from import_hf_readers import require


def text(value, limit):
    return (isinstance(value, str) and 0 < len(value) <= limit and value.strip() == value
            and not re.search(r"[\x00-\x09\x0b-\x1f\u202a-\u202e\u2066-\u2069]", value))


def row(item, **fields):
    require(isinstance(item, dict) and set(item) == set(fields)
            and all(text(item[k], limit) for k, limit in fields.items()), "Invalid example text fields")


def items(values, low, high):
    require(isinstance(values, list) and low <= len(values) <= high, "Invalid example item count")
    return values


def question(item):
    require(isinstance(item, dict), "Missing question")
    data = dict(item)
    kind = data.pop("kind", "")
    if kind == "choice":
        options = items(data.pop("options", None), 2, 5)
        require(all(text(s, 200) for s in options) and len(set(options)) == len(options)
                and data.pop("answer", None) in options, "Choice must have one matching answer")
    elif kind == "fill":
        answers = items(data.pop("answers", None), 1, 5)
        require(all(text(s, 160) and any(c.isalnum() for c in s) for s in answers), "Missing fill answer")
    elif kind == "order":
        tokens = items(data.pop("order", None), 2, 14)
        require(all(text(s, 80) for s in tokens) and len(set(tokens)) >= 2, "Invalid ordering task")
    else:
        raise ValueError("Unknown practice type")
    row(data, prompt=360, hint=200, why=480)


NAME = r"[a-z][a-zA-Z0-9_]{0,23}"
SLOT = re.compile(r"\{(" + NAME + r")(?:\.(" + NAME + r"))?\}")


def literal(value, limit):
    return text(value, limit) and not re.search(r"[{}]", value)


def identifier(name):
    return re.fullmatch(NAME, name) and name not in ("constructor", "prototype")


def control_fields(options):
    """Every option must supply the same fields to the text below it."""
    items(options, 2, 8)
    plain = isinstance(options[0], str)
    fields = None
    widths = {}
    labels = set()
    for option in options:
        require(isinstance(option, str) if plain else isinstance(option, dict), "Mixed option formats")
        option = {"label": option} if plain else option
        require(literal(option.get("label"), 60) and len(option) <= 6 and option["label"] not in labels,
                "Invalid or repeated option label")
        require(all(identifier(name) and literal(value, 240) for name, value in option.items()),
                "Expected short, flat string fields")
        require(fields is None or fields == set(option), "Inconsistent option fields")
        labels.add(option["label"])
        fields = set(option)
        for key, value in option.items():
            widths[key] = max(widths.get(key, 0), len(value.encode("utf-16-le")) // 2)
    return widths


def explore(example):
    require(set(example) == {"type", "title", "blocks"} and literal(example["title"], 80), "Invalid explore lesson")
    size = len(json.dumps(example, ensure_ascii=False, separators=(",", ":")).encode("utf-16-le")) // 2
    require(size <= 12000, "Oversized explore lesson")
    controls, used = {}, set()

    def leaf(block):
        require(isinstance(block, dict) and block.get("type") in ("text", "example", "reveal"),
                "Expected a text, example or reveal block")
        if "listenFirst" in block:
            require(block["type"] == "example" and block["listenFirst"] is True, "Invalid listening example")
            block = {key: value for key, value in block.items() if key != "listenFirst"}
        row(block, type=7, text=400, **({"label": 80} if block["type"] == "reveal" else {}))
        def longest(match):
            key, field = match[1], match[2] or "label"
            require(key in controls and field in controls[key], "Unknown control or option field")
            used.add(key)
            return "x" * controls[key][field]

        for source in (block["text"], block.get("label", "")):
            expanded = SLOT.sub(longest, source)
            require(not re.search(r"[{}]", expanded), "Malformed lesson placeholder")
            require(len(expanded.encode("utf-16-le")) <= 2000, "Oversized lesson text")

    blocks = items(example["blocks"], 1, 16)
    count = len(blocks)
    for block in blocks:
        require(isinstance(block, dict), "Invalid lesson block")
        if block.get("type") in ("slider", "tabs"):
            require(set(block) == {"type", "id", "label", "options"} and literal(block["label"], 80)
                    and text(block["id"], 24) and identifier(block["id"])
                    and block["id"] not in controls and len(controls) < 4, "Invalid lesson control")
            controls[block["id"]] = control_fields(block["options"])
        elif block.get("type") == "columns":
            require(set(block) == {"type", "items"}, "Unexpected columns field")
            for item in items(block["items"], 2, 3):
                count += 1
                leaf(item)
        else:
            leaf(block)
    require(count <= 16 and controls and used == set(controls), "Too many blocks or unused control")


# The free-creation sample is a grid. New requests can use any supported mode.
GAME_SIZES = {"free": (0, 0), "quest": (0, 0), "quiz": (2, 20), "match": (3, 8),
              "defend": (2, 40), "spell": (2, 40), "listen": (2, 40), "snake": (2, 40), "sniper": (2, 40)}


def reachable(seeds, neighbors):
    seen = set(seeds)
    pending = list(seen)
    while pending:
        for node in neighbors(pending.pop()):
            if node not in seen:
                seen.add(node)
                pending.append(node)
    return seen


def grid(board):
    items(board, 4, 10)
    require(all(isinstance(s, str) and re.fullmatch(r"[#.SG*]{4,10}", s)
                and len(s) == len(board[0]) for s in board), "Invalid grid shape or cell")
    cells = {(x, y): c for y, line in enumerate(board) for x, c in enumerate(line) if c != "#"}
    start = {p for p, c in cells.items() if c == "S"}
    finish = {p for p, c in cells.items() if c == "G"}
    stars = {p for p, c in cells.items() if c == "*"}
    require(len(start) == len(finish) == 1 and 1 <= len(stars) <= 8, "Invalid grid targets")

    def neighbors(point):
        x, y = point
        for cell in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if cell in cells:
                yield cell

    require((stars | finish) <= reachable(start, neighbors), "Unreachable star or finish")


def quest(scenes):
    forward, endings = {}, {}
    for scene in items(scenes, 2, 32):
        require(isinstance(scene, dict) and text(scene.get("id"), 24) and text(scene.get("text"), 400)
                and re.fullmatch(r"[a-z][a-z0-9-]*", scene["id"]) and scene["id"] not in forward,
                "Invalid or duplicate scene")
        key = scene["id"]
        destinations = forward[key] = set()
        if "ending" in scene:
            require(set(scene) == {"id", "text", "ending"} and scene["ending"] in ("win", "retry"),
                    "Invalid quest ending")
            endings[key] = scene["ending"]
        else:
            require(set(scene) == {"id", "text", "choices"}, "Missing choices or unknown scene field")
            labels = set()
            for choice in items(scene["choices"], 1, 5):
                row(choice, label=80, to=24)
                label = choice["label"].casefold()
                require(label not in labels, "Duplicate choice")
                labels.add(label)
                destinations.add(choice["to"])
    require(set(endings.values()) == {"win", "retry"} and any(len(v) > 1 for v in forward.values()),
            "A quest needs a real choice and both outcomes")
    reverse = {key: set() for key in forward}
    for origin, targets in forward.items():
        for target in targets:
            require(target in reverse, "Missing quest destination")
            reverse[target].add(origin)
    require(reachable([scenes[0]["id"]], forward.get) == set(forward), "Unreachable scene")
    require(reachable(endings, reverse.get) == set(forward), "Scene cannot reach an ending")


def quiz(questions):
    prompts = set()
    for item in items(questions, *GAME_SIZES["quiz"]):
        require(isinstance(item, dict), "Invalid quiz question")
        fields = dict(item)
        options = items(fields.pop("options", None), 2, 5)
        row(fields, prompt=260, answer=100, why=260)
        require(all(text(option, 100) for option in options) and fields["answer"] in options
                and len({s.casefold() for s in options}) == len(options), "Expected one correct quiz option")
        require(item["prompt"].casefold() not in prompts, "Duplicate quiz question")
        prompts.add(item["prompt"].casefold())


def pairs(entries):
    for pair in items(entries, *GAME_SIZES["match"]):
        row(pair, left=50, right=50)
    for side in ("left", "right"):
        require(len({pair[side].casefold() for pair in entries}) == len(entries), "Repeated matching label")


def game(example, activity):
    key = activity["id"]
    mode = "grid" if key == "free" else key
    require(key in GAME_SIZES and example.get("mode") == mode
            and example.get("theme") in ("garden", "space", "ocean"), "Game mode or theme mismatch")
    fields = {"type", "title", "mode", "theme"}
    if mode in ("grid", "quest"):
        require(text(example.get("goal"), 180), "Missing game goal")
        fields.add("goal")
    content, checker = {"grid": ("board", grid), "quest": ("scenes", quest),
                        "quiz": ("questions", quiz), "match": ("pairs", pairs)}.get(mode, ("words", None))
    require(set(example) == fields | {content}, "Unexpected game fields")
    if checker:
        checker(example[content])
        return
    seen = set()
    for item in items(example["words"], *GAME_SIZES[key]):
        row(item, word=56, clue=220, hint=120, example=220)
        target = item["word"].lower()
        key = " ".join(target.replace("’", "'").rstrip("!?.,").split())
        require(re.fullmatch(r"[a-z][a-z .,'’?!-]*", target) and key not in seen, "Invalid or duplicate game word")
        if mode == 'snake':
            require(len(target) <= 10, 'Snake target too long')
        if mode == 'sniper':
            require(len(target) <= 24 and re.fullmatch(r"[a-z]+(?:[ '’-][a-z]+)*", target), 'Invalid sniper target')
        seen.add(key)
        exact = re.compile(r"(?<![a-z])" + re.escape(key) + r"(?![a-z])", re.I)
        require(not exact.search(item["clue"]) and not exact.search(item["hint"]), "Game clue reveals answer")
        require(exact.search(item["example"]), "Game example must demonstrate the target")
        if example["mode"] == "spell":
            require(re.search(r"(?<![a-z])" + key[0] + r"(?![a-z])", item["hint"], re.I)
                    and str(sum(c.isalpha() for c in key)) in re.findall(r"\d+", item["hint"]),
                    "Spelling hint needs the first letter and letter count")


def shape(item):
    allowed = {"type", "x", "y", "width", "height", "text", "strokeColor", "backgroundColor", "fontSize"}
    require(isinstance(item, dict) and set(item) <= allowed, "Unknown example board field")
    for k in ("x", "y", "width", "height"):
        n = item.get(k)
        limit = 50000 if k in ("x", "y") else 5000
        require(type(n) in (int, float) and -limit <= n <= limit, "Invalid example coordinate")
    if item.get("type") in ("arrow", "line"):
        require(item["width"] or item["height"], "Empty connector")
    else:
        require(item.get("type") in ("rectangle", "text", "ellipse", "diamond")
                and item["width"] > 0 and item["height"] > 0 and text(item.get("text"), 600), "Invalid board label")
    if "fontSize" in item:
        require(type(item["fontSize"]) is int and 12 <= item["fontSize"] <= 96, "Invalid font size")
    for k in ("strokeColor", "backgroundColor"):
        if k in item:
            require(isinstance(item[k], str) and re.fullmatch(r"#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?|transparent",
                                                           item[k]), "Invalid example board color")


class SavedPage(HTMLParser):
    """Validate local state and the declared connections between app fields."""
    def __init__(self):
        super().__init__()
        self.state = None
        self.actions = set()
        self.inputs = set()
        self.images = set()
        self.connections = []
        self.in_app = False
        self.views = set()
        self.view = None
        self.transitions = {}

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        require(tag in {"html", "head", "meta", "title", "body", "style", "main", "header", "footer",
                        "article", "section", "p", "em", "i", "b", "div", "span", "strong", "small",
                        "h1", "h2", "button", "textarea", "label", "input", "summary", "details", "img"}
                and not any(k.startswith("on") or k in {"src", "srcset", "href", "http-equiv", "data-action", "formaction"}
                            for k in props), "Unsupported interactive markup")
        action = props.get("data-tb")
        if action == "app":
            require(tag == "main" and self.state is None, "Use one app root")
            self.state = json.loads(props["data-state"])
            require(isinstance(self.state, dict), "Invalid initial state")
            self.in_app = True
        if tag in {"button", "textarea", "input", "img"}:
            require(self.in_app, "Controls must be inside the app")
        if tag == "img":
            key = props.get("data-bind")
            require(set(props) == {"data-bind", "alt"} and text(props.get("alt"), 140)
                    and self.state.get(key) == "" and key not in self.images, "Invalid image result field")
            self.images.add(key)
        if tag in {"textarea", "input"}:
            require(tag == "textarea" or props.get("type") == "checkbox", "Invalid field type")
            key = props.get("data-bind")
            require(key in self.state, "Missing field binding")
            self.inputs.add(key)
        if "data-show" in props and tag == "section":
            self.view = props["data-show"]
            require(self.view not in self.views, "Duplicate view")
            self.views.add(self.view)
        if "data-from" in props or "data-result" in props or action in {"ask", "image"}:
            source, target = props.get("data-from"), props.get("data-result")
            require(tag == "button" and action in {"speak", "type", "ask", "image"}, "Invalid field control")
            require(isinstance(source, str) and re.fullmatch(NAME, source)
                    and isinstance(self.state.get(source), str), "Invalid source field")
            if action in {"ask", "image"}:
                require(isinstance(target, str) and re.fullmatch(NAME, target) and source != target
                        and isinstance(self.state.get(target), str) and text(props.get("data-text"), 2000),
                        "Invalid result field or request text")
            else:
                require("data-result" not in props and "data-text" not in props, "Read only the current field")
            self.connections.append((action, source, target))
        if tag == "button":
            require(action in {"update", "restore", "checkpoint", "reset", "speak", "type", "right", "wrong",
                               "ask", "image"}
                    and "disabled" not in props, "Unsupported page control")
            self.actions.add(action)
            if action == "update":
                change = json.loads(props.get("data-set", "{}"))
                add = json.loads(props.get("data-add", "{}"))
                require(isinstance(change, dict) and isinstance(add, dict) and (change or add)
                        and set(change) | set(add) <= set(self.state)
                        and all(type(v) is int for v in add.values()), "Invalid state change")
                self.transitions.setdefault(self.view, []).append((change, add))

    def handle_endtag(self, tag):
        if tag == "section":
            self.view = None
        if tag == "main":
            for action, source, target in self.connections:
                require(source in self.inputs, "Missing editable source")
                if target:
                    require(target in (self.images if action == "image" else self.inputs), "Missing result binding")
            self.in_app = False


class Lesson(HTMLParser):
    """Check that the bundled page's controls are operable by TypeBook offline."""
    def __init__(self):
        super().__init__()
        self.words = set()
        self.actions = set()
        self.answers = None
        self.quizzes = 0

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        require(tag in {"html", "head", "meta", "style", "title", "body", "main", "article", "footer", "header",
                        "h1", "h2", "h3", "p", "b", "small", "div", "span", "button", "section", "strong", "em", "br"}
                and not any(key.startswith("on") or key in {"http-equiv", "href", "src"} for key in props),
                "Unsupported offline page markup")
        if "data-word" in props:
            row({k[5:]: props[k] for k in ("data-word", "data-clue", "data-example") if k in props},
                word=56, clue=220, example=220)
            self.words.add(props["data-word"].lower())
        action = props.get("data-tb")
        if action == "quiz":
            require(tag == "section" and self.answers is None, "Invalid quiz section")
            self.answers = []
        elif tag == "button":
            require(action in {"speak", "type", "save", "ask", "image", "right", "wrong"}
                    and text(props.get("data-text"), 2000) and "disabled" not in props, "Unsupported page button")
            if action in {"right", "wrong"}:
                require(self.answers is not None, "Answer outside quiz")
                self.answers.append(action)
            self.actions.add(action)
        else:
            require(action is None, "Invalid page action")

    def handle_endtag(self, tag):
        if tag == "section" and self.answers is not None:
            require(self.answers.count("right") == 1 and "wrong" in self.answers, "Unanswerable page quiz")
            self.answers = None
            self.quizzes += 1


def validate_demo(activity, locale, demo):
    output = activity["output"]
    require(isinstance(demo, dict) and demo.get("type") == output, "Activity and example types differ")
    if output == "explore":
        explore(demo)
        return
    if output != "sentence":
        require(text(demo.get("title"), 100), "Missing example title")
    if output == "game":
        game(demo, activity)
        return
    field = {"flashcards": "items", "correction": "items", "sentence": "parts", "practice": "questions",
             "typing": "text", "storybook": "pages", "slides": "slides", "whiteboard": "elements", "html": "html"}[output]
    keys = {"type", field} | ({"title"} if output != "sentence" else set())
    if output == "storybook":
        keys.add("visualStyle")
    require(set(demo) == keys, "Unexpected demo fields")
    content = demo[field]
    if output in ("flashcards", "correction", "sentence", "practice"):
        require(len(json.dumps(demo, ensure_ascii=False)) <= 12000, "Oversized study example")
    if output == "flashcards":
        for card in items(content, 2, 8):
            row(card, term=120, meaning=360, example=360)
    elif output == "correction":
        for correction in items(content, 1, 4):
            row(correction, original=480, revised=480, why=480)
            require(correction["original"] != correction["revised"], "Correction must change the original")
    elif output == "sentence":
        for part in items(content, 2, 10):
            row(part, text=100, label=60, note=360)
    elif output == "practice":
        for item in items(content, 1, 6):
            question(item)
    elif output == "typing":
        require(text(content, 50000) and content.isascii(), "Typing text must be keyboard-ready English")
        require(any(abs(len(content.split()) - n) <= 0.1 * n for n in activity["sizes"]), "Typing length drift")
    elif output == "storybook":
        require(text(demo["visualStyle"], 2000), "Missing illustration style")
        for page in items(content, 2, 12):
            row(page, text=1200, illustrationPrompt=2000, **({"translation": 1200} if locale != "en" else {}))
    elif output == "slides":
        for slide in items(content, 2, 12):
            require(isinstance(slide, dict), "Invalid slide")
            fields = dict(slide)
            require(all(text(s, 280) for s in items(fields.pop("bullets", None), 1, 6)), "Invalid slide bullet")
            row(fields, title=140, notes=2000)
    elif output == "whiteboard":
        for item in items(content, 1, 100):
            shape(item)
    elif output == "html":
        require(text(content, 220000) and not re.search(r"@import|url\s*\(", content, re.I), "Remote page assets")
        if activity['id'] in {'notebook', 'web', 'build', 'cafe'}:
            page = SavedPage()
            page.feed(content)
            page.close()
            require(page.state and {"update", "checkpoint", "restore"} <= page.actions, "Missing storage action")
            if activity['id'] == 'build':
                require(page.inputs == {"goal", "note", *(f"d{i}" for i in range(1, 8))}
                        and page.transitions.get(None) == [({"review": True}, {}), ({"review": False}, {})],
                        "Incomplete seven-day plan")
            elif activity['id'] == 'cafe':
                require(page.inputs == {"order", "reply"} and page.images == {"art"}
                        and text(page.state.get("reply"), 200)
                        and {"right", "wrong", "speak", "type", "ask", "image"} <= page.actions
                        and page.state.get("turn") == 1 and page.transitions.get(None) ==
                        [({"turn": n}, {}) for n in (2, 3, 4, 1)], "Incomplete conversation")
                require(page.connections == [("ask", "order", "reply"), ("speak", "reply", None),
                                             ("type", "reply", None), ("image", "reply", "art")],
                        "Incomplete café order slip")
                for action, count in (("speak", 7), ("type", 4), ("right", 3), ("wrong", 3), ("quiz", 3)):
                    require(content.count(f'data-tb="{action}"') == count, "Incomplete conversation controls")
            elif activity['id'] == 'notebook':
                require(page.inputs == {"read", "note"} and {"right", "wrong", "speak", "type"} <= page.actions
                        and page.transitions.get(None) == [({}, {"rounds": 1})], "Incomplete reading journal")
            else:
                require("reset" in page.actions and "lamps=" + page.state["lamps"] in page.views and
                        "lamps=111" in page.views and page.transitions, "Missing game scene")
                for moves in page.transitions.values():
                    require(all("lamps=" + step["lamps"] in page.views and cost == {"moves": 1}
                                for step, cost in moves), "Unknown destination")
            return
        page = Lesson()
        page.feed(content)
        page.close()
        require(page.answers is None and page.quizzes and len(page.words) >= 2
                and {"type", "speak", "save", "ask", "image"} <= page.actions, "Incomplete interactive page")


def validate_examples(activity):
    demos = activity["demo_i18n"]
    require(isinstance(demos, dict) and set(demos) == {"en", "zh-CN", "ja"}, "Missing localized activity example")
    for locale, demo in demos.items():
        try:
            validate_demo(activity, locale, demo)
        except (ValueError, TypeError, KeyError) as exc:
            raise ValueError(f"{activity['id']} / {locale}: {exc}") from exc
