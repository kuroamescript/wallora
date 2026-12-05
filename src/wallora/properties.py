"""Wallpaper properties: the settings a Workshop wallpaper brings along (switches, sliders, colours, choices, text).

The definitions come from project.json and are untrusted. The values the user changed reach the renderer as
--set-property=key=value, one argument per line in properties/<id>.args next to wallpapers.conf.
"""
import html, math, re
from pathlib import Path

from . import config

PREFIX = "--set-property="
KEY = re.compile(r"[A-Za-z0-9_]{1,64}")
CONTROLS = ("bool", "slider", "color", "combo", "textinput")
HEADINGS = ("group", "text")
# Wallpaper Engine's own label keys that turn up in project.json
BUILT_IN_LABELS = {"ui_browse_properties_background_color": "Background color", "ui_editor_preset_clock_title": "Clock",
                   "ui_settings_audio": "Audio"}
INVISIBLE = re.compile(r"[​-‏⁠﻿]")   # authors indent labels with these
MAX_TEXT = 1000


def _label(text):
    text = str(text or "")
    text = BUILT_IN_LABELS.get(text, text)
    return " ".join(INVISIBLE.sub("", html.unescape(re.sub(r"<[^>]*>", " ", text))).split())


def _number(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _hex(text):
    """'#rrggbb' for a colour in Wallpaper Engine's notation ("0.5 0.2 1", also "1 0 0"); None if it isn't one."""
    parts = [_number(p) for p in str(text).replace(",", " ").split()]
    if len(parts) not in (3, 4) or None in parts:
        return None
    scale = 1 if max(parts[:3]) > 1 else 255   # 0..1 like Wallpaper Engine, 0..255 once a value is larger
    return "#" + "".join(f"{round(min(max(p * scale, 0), 255)):02x}" for p in parts[:3])


def _slider(prop):
    low, high = _number(prop.get("min", 0)), _number(prop.get("max", 1))
    if low is None or high is None or high <= low:
        return None
    fraction = prop.get("fraction", True) is not False
    step = _number(prop.get("step")) or 0
    step = step if 0 < step <= high - low else ((high - low) / 100 if fraction else 1)
    precision = _number(prop.get("precision"))
    decimals = 0 if not fraction else int(min(max(precision if precision is not None else 2, 0), 6))
    value = _number(prop.get("value"))
    return {"min": low, "max": high, "step": step, "decimals": decimals,
            "value": min(max(value if value is not None else low, low), high)}


def _combo(prop):
    raw = prop.get("options")
    raw = [o for o in raw if isinstance(o, dict) and isinstance(o.get("value"), (str, int))] if isinstance(raw, list) else []
    options = [{"label": _label(o.get("label")) or str(o["value"]), "value": str(o["value"])} for o in raw]
    if not options:
        return None
    values = [o["value"] for o in options]
    value = str(prop.get("value"))
    return {"options": options, "value": value if value in values else values[0]}


def definitions(project, preset=None):
    """The properties of a project.json in display order; preset holds a Workshop preset's values."""
    general = project.get("general") if isinstance(project, dict) else None
    raw = general.get("properties") if isinstance(general, dict) else None
    preset = preset if isinstance(preset, dict) else {}
    result = []
    for key, prop in (raw.items() if isinstance(raw, dict) else ()):
        # schemecolor tints Wallpaper Engine's own interface; usershortcut, scenetexture etc. need Wallpaper Engine
        if key == "schemecolor" or not isinstance(prop, dict) or not KEY.fullmatch(key):
            continue
        kind, label = str(prop.get("type", "group")).lower(), _label(prop.get("text"))
        prop = dict(prop, value=preset.get(key, prop.get("value")))
        item = {"key": key, "type": kind, "label": label or key, "condition": str(prop.get("condition") or "")}
        if kind == "bool":
            item["value"] = prop["value"] in (True, 1, "1", "true")
        elif kind == "slider":
            extra = _slider(prop)
            if extra is None:
                continue
            item.update(extra)
        elif kind == "color":
            item["value"] = _hex(prop["value"]) or "#ffffff"
        elif kind == "combo":
            extra = _combo(prop)
            if extra is None:
                continue
            item.update(extra)
        elif kind == "textinput":
            item["value"] = _clean_text(prop["value"])
        elif kind not in HEADINGS or not label:
            continue
        order = _number(prop.get("order"))
        result.append((order if order is not None else math.inf, len(result), item))
    return [item for _, _, item in sorted(result, key=lambda entry: entry[:2])]


def has_controls(items):
    return any(item["type"] in CONTROLS for item in items)


# --- values: UI value <-> the renderer's text ---------------------------------------------

def _clean_text(value):
    return re.sub(r"[\x00-\x1f\x7f]", " ", str(value or ""))[:MAX_TEXT]


def to_text(item, value):
    """The renderer's text for a value from the UI, None if it doesn't fit the property."""
    kind = item["type"]
    if kind == "bool":
        return "true" if value is True else "false" if value is False else None
    if kind == "slider":
        number = _number(value)
        return None if number is None else format(min(max(number, item["min"]), item["max"]), "g")
    if kind == "color":
        match = re.fullmatch(r"#([0-9a-fA-F]{6})", str(value))
        if not match:
            return None
        # always with decimals: older renderers read "1 0 0" as 0..255
        return " ".join(f"{int(match[1][i:i + 2], 16) / 255:.5f}" for i in (0, 2, 4))
    if kind == "combo":
        return value if value in [o["value"] for o in item["options"]] else None
    if kind == "textinput":
        return _clean_text(value)
    return None


def from_text(item, text):
    """The UI value of a saved text; the default if it no longer fits (the author may have changed the wallpaper)."""
    kind = item["type"]
    if kind == "bool":
        return text in ("true", "1")
    if kind == "slider":
        number = _number(text)
        return item["value"] if number is None else min(max(number, item["min"]), item["max"])
    if kind == "color":
        return _hex(text) or item["value"]
    if kind == "combo":
        return text if text in [o["value"] for o in item["options"]] else item["value"]
    return _clean_text(text)


def values(items, texts):
    """key → UI value of every control: the saved or changed text where there is one, else the default."""
    return {i["key"]: from_text(i, texts[i["key"]]) if i["key"] in texts else i["value"]
            for i in items if i["type"] in CONTROLS}


def changed_texts(items, texts):
    """Only the texts that differ from the wallpaper's defaults (and still belong to one of its controls)."""
    controls = {i["key"]: i for i in items if i["type"] in CONTROLS}
    return {key: text for key, text in texts.items()
            if key in controls and text != to_text(controls[key], controls[key]["value"])}


# --- properties/<id>.args ---------------------------------------------------------------------

def args_path(config_path, wallpaper_id):
    """Where the changed values of one wallpaper live; None for anything but a Workshop ID."""
    if not (wallpaper_id.isascii() and wallpaper_id.isdigit()):
        return None
    return Path(config_path).parent / "properties" / f"{wallpaper_id}.args"


def arguments(texts):
    return [f"{PREFIX}{key}={text}" for key, text in sorted(texts.items())]


def read(path):
    texts = {}
    for line in config.read_text(path).splitlines() if path else ():
        key, separator, text = line.removeprefix(PREFIX).partition("=")
        if line.startswith(PREFIX) and separator and KEY.fullmatch(key):
            texts[key] = text
    return texts


def write(path, texts):
    if texts:
        config.write_text(path, "".join(f"{argument}\n" for argument in arguments(texts)))
    else:
        Path(path).unlink(missing_ok=True)


# --- "condition": when Wallpaper Engine shows a property, e.g. "clock.value == true && style.value == 2" ---
# A small parser instead of a JavaScript engine: conditions come from the Workshop and must never run as code.

TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|'([^']*)'|\"([^\"]*)\"|([A-Za-z_]\w*)"   # number, 'text', "text", name
                   r"|(===?|!==?|<=|>=|&&|\|\||[!<>()\[\],.]))")


def _tokens(text):
    position, tokens = 0, []
    text = text.rstrip()
    while position < len(text):
        match = TOKEN.match(text, position)
        if not match:
            raise ValueError(f"unexpected {text[position:]!r}")
        number, single, double, name, operator = match.groups()
        if number is not None:
            tokens.append(("value", float(number)))
        elif single is not None or double is not None:
            tokens.append(("value", single if single is not None else double))
        elif name is not None:
            tokens.append(("value", name == "true") if name in ("true", "false") else ("name", name))
        else:
            tokens.append(("op", operator.replace("===", "==").replace("!==", "!=")))
        position = match.end()
    return tokens


def _as_number(value):
    """JavaScript's Number(); None stands for NaN."""
    if isinstance(value, str):
        return _number(value.strip() or 0)
    return None if value is None else float(value)


def _truthy(value):
    return value not in (None, False, "") and not (isinstance(value, float) and (value == 0 or math.isnan(value)))


def _equal(a, b):
    if a is None or b is None:
        return a is b
    if isinstance(a, str) and isinstance(b, str):
        return a == b
    first, second = _as_number(a), _as_number(b)
    return first is not None and first == second


class _Evaluator:
    def __init__(self, tokens, values):
        self.tokens, self.values, self.position = tokens, values, 0

    def take(self, *operators):
        if self.position < len(self.tokens) and self.tokens[self.position] in [("op", o) for o in operators]:
            self.position += 1
            return self.tokens[self.position - 1][1]
        return None

    def expect(self, kind, value=None):
        token = self.tokens[self.position] if self.position < len(self.tokens) else None
        if token is None or token[0] != kind or value is not None and token[1] != value:
            raise ValueError(f"expected {value or kind}")
        self.position += 1
        return token[1]

    def expression(self):
        result = self.both()
        while self.take("||"):
            right = self.both()
            result = result if _truthy(result) else right
        return result

    def both(self):
        result = self.equality()
        while self.take("&&"):
            right = self.equality()
            result = right if _truthy(result) else result
        return result

    def equality(self):
        result = self.comparison()
        while operator := self.take("==", "!="):
            result = _equal(result, self.comparison()) == (operator == "==")
        return result

    def comparison(self):
        result = self.unary()
        while operator := self.take("<=", ">=", "<", ">"):
            a, b = _as_number(result), _as_number(self.unary())
            result = a is not None and b is not None and {"<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[operator]
        return result

    def unary(self):
        if self.take("!"):
            return not _truthy(self.unary())
        return self.primary()

    def primary(self):
        if self.take("("):
            result = self.expression()
            self.expect("op", ")")
            return result
        if self.take("["):   # [1, 2, 3,].includes(name.value)
            items = []
            while not self.take("]"):
                items.append(self.expression())
                if not self.take(","):
                    self.expect("op", "]")
                    break
            self.expect("op", ".")
            self.expect("name", "includes")
            self.expect("op", "(")
            wanted = self.expression()
            self.expect("op", ")")
            return any(_equal(item, wanted) for item in items)
        if self.position < len(self.tokens) and self.tokens[self.position][0] == "value":
            self.position += 1
            return self.tokens[self.position - 1][1]
        name = self.expect("name")
        self.expect("op", ".")
        self.expect("name", "value")
        return self.values.get(name)


def visible(condition, values):
    """Whether a property with this condition shows; an unreadable condition shows it rather than hide a setting."""
    if not condition.strip():
        return True
    try:
        evaluator = _Evaluator(_tokens(condition), values)
        result = evaluator.expression()
        if evaluator.position != len(evaluator.tokens):
            raise ValueError("trailing tokens")
        return _truthy(result)
    except (ValueError, IndexError, RecursionError):
        return True
