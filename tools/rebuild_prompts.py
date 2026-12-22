#!/usr/bin/env python3
"""Validate prompt sources; deterministically rebuild their catalog and manifest.

No network or third-party packages. Default: dry run. --render prints a resolved
prompt locally; it never contacts a model or submits content to a provider.
"""
import argparse
from manifest_io import load_manifest, finish_manifest
import json
import pathlib
import re
import sys
import unicodedata
from collections import Counter
from import_hf_readers import (ROOT, apply_plan, body_ref, json_bytes, recover_transaction,
                               require, resource_files, safe_path, sha256,
                               transaction_directory)

LOCALES = {"en", "zh-CN", "ja"}
LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}
CATEGORIES = {"english-learning", "typing-practice", "image-generation"}
SELECTION_GROUPS = {
    "conversation": {"en": "Conversation", "zh-CN": "英语会话", "ja": "英会話"},
    "vocabulary": {"en": "Vocabulary", "zh-CN": "词汇训练", "ja": "語彙練習"},
    "reading-writing": {"en": "Reading and writing", "zh-CN": "阅读与写作", "ja": "読む・書く"},
    "grammar": {"en": "Grammar", "zh-CN": "语法课堂", "ja": "文法レッスン"},
    "childrens-stories": {"en": "Children’s stories", "zh-CN": "儿童故事", "ja": "子ども向けの物語"},
    "learning-images": {"en": "Image prompts", "zh-CN": "生图提示词", "ja": "画像生成プロンプト"},
}
TOKEN = re.compile(r"\{\{([a-z][a-z0-9_]*)\}\}")
ID = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
CORE = {"builtin-english-companion", "builtin-english-only", "builtin-typing-article"}
METADATA = {"id", "name", "source_type", "display_type", "category", "output_type",
            "description", "title_i18n", "description_i18n", "selection_group",
            "selection_group_i18n", "selection_tier", "tags", "cefr_levels", "variables"}
SUPPORT_FILES = {"tools/rebuild_prompts.py", "tests/test_prompts.py", "docs/prompts.md"}


def clean_text(value, multiline=False):
    return (isinstance(value, str) and bool(value) and value == value.strip()
            and not any(unicodedata.category(c).startswith("C")
                        and not (multiline and c == "\n") for c in value))


def validate_prompt(prompt):
    require(isinstance(prompt, dict), "Prompt must be an object")
    pid = prompt.get("id")
    require(isinstance(pid, str) and len(pid) <= 64 and ID.fullmatch(pid), "Invalid prompt ID")
    require(set(prompt) == METADATA | {"prompt_i18n"}, "Unexpected or missing skill field: " + pid)
    for field in ("name", "description"):
        require(clean_text(prompt.get(field)), f"Invalid {field}: {pid}")
    require(prompt.get("source_type") == "official", "Invalid prompt source: " + pid)
    require(prompt.get("display_type") in {"chat", "reading"}, "Invalid display_type: " + pid)
    titles = prompt.get("title_i18n")
    require(isinstance(titles, dict) and set(titles) == LOCALES, "Invalid title locales: " + pid)
    require(all(clean_text(v) for v in titles.values()), "Invalid localized title: " + pid)
    require(titles["en"] == prompt["name"], "English title differs from name: " + pid)
    descriptions = prompt.get("description_i18n")
    require(isinstance(descriptions, dict) and set(descriptions) == LOCALES,
            "Invalid description locales: " + pid)
    require(all(clean_text(v) for v in descriptions.values()), "Invalid localized description: " + pid)
    require(descriptions["en"] == prompt["description"], "English description differs: " + pid)
    group = prompt.get("selection_group")
    require(isinstance(group, str) and group in SELECTION_GROUPS, "Invalid selection group: " + pid)
    require(prompt.get("selection_group_i18n") == SELECTION_GROUPS[group],
            "Invalid selection group titles: " + pid)
    require(prompt.get("selection_tier") == ("core" if pid in CORE else "optional"),
            "Selection tier must preserve built-ins as core and other tasks as optional: " + pid)
    require(prompt.get("category") in CATEGORIES, "Invalid category: " + pid)
    require(prompt.get("output_type") in {"text", "image"}, "Invalid output_type: " + pid)
    require((prompt["category"] == "image-generation") == (prompt["output_type"] == "image"),
            "Image category/output mismatch: " + pid)
    require(prompt["output_type"] != "image" or prompt["display_type"] == "chat", "Image cannot be reading text: " + pid)
    for field in ("tags", "cefr_levels"):
        values = prompt.get(field)
        require(isinstance(values, list) and values and all(clean_text(v) for v in values), "Invalid " + field + ": " + pid)
        require(len(values) == len(set(values)), "Duplicate " + field + ": " + pid)
    require(set(prompt["cefr_levels"]) <= LEVELS, "Invalid CEFR level: " + pid)
    bodies = prompt["prompt_i18n"]
    require(isinstance(bodies, dict) and set(bodies) == LOCALES, "Invalid prompt locales: " + pid)
    require(all(clean_text(v, multiline=True) for v in bodies.values()), "Invalid localized prompt: " + pid)
    body = bodies["en"]
    variables = prompt.get("variables")
    require(isinstance(variables, list), "Invalid variables: " + pid)
    names = []
    for variable in variables:
        require(isinstance(variable, dict) and set(variable) == {"name", "default", "description"}, "Invalid variable fields: " + pid)
        name = variable["name"]
        require(isinstance(name, str) and re.fullmatch(r"[a-z][a-z0-9_]*", name), "Invalid variable name: " + pid)
        require(clean_text(variable["default"]) and clean_text(variable["description"]), "Invalid variable value: " + pid)
        require("{{" not in variable["default"] and "}}" not in variable["default"], "Nested variable default: " + pid)
        names.append(name)
    require(len(names) == len(set(names)), "Duplicate variable: " + pid)
    require(set(TOKEN.findall(body)) == set(names), "Placeholder/variable mismatch: " + pid)
    for locale, localized in bodies.items():
        require(Counter(TOKEN.findall(localized)) == Counter(TOKEN.findall(body)),
                "Localized placeholder mismatch: " + pid + " / " + locale)
        remainder = TOKEN.sub("", localized)
        require("{{" not in remainder and "}}" not in remainder,
                "Malformed placeholder: " + pid + " / " + locale)


def render_prompt(prompt, values=None, locale="en"):
    """One literal substitution pass; values are data, never executable code."""
    validate_prompt(prompt)
    require(isinstance(locale, str) and bool(locale), "Locale must be a nonempty string")
    require(values is None or isinstance(values, dict), "Variable overrides must be an object")
    values = {} if values is None else values
    resolved = {item["name"]: item["default"] for item in prompt["variables"]}
    require(set(values) <= set(resolved), "Unknown variable overrides")
    require(all(clean_text(v, multiline=True) for v in values.values()), "Invalid variable override")
    require(all("{{" not in v and "}}" not in v for v in values.values()), "Nested placeholder in override")
    resolved.update(values)
    body = prompt["prompt_i18n"].get(locale, prompt["prompt_i18n"]["en"])
    return TOKEN.sub(lambda match: resolved[match.group(1)], body)


def skill_header(prompt):
    """Canonical two-field YAML front matter. No YAML dependency is needed."""
    description = prompt.get("description")
    require(clean_text(description) and len(description) <= 1024
            and not re.search(r"[<>]", description), "Invalid skill description")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 .,’'-]*\.", description):
        description = json.dumps(description, ensure_ascii=False)
    name = prompt["id"]
    if name in {"true", "false", "yes", "no", "on", "off", "null"}:
        name = json.dumps(name)
    return f"---\nname: {name}\ndescription: {description}\n---\n\n"


def skill_markdown(prompt):
    return (skill_header(prompt) + prompt["prompt_i18n"]["en"] + "\n").encode("utf-8")


def load_prompts(root):
    """Join a required SKILL.md with metadata and two translations for local rendering."""
    require(not (root / "prompts").is_symlink(), "Symlinked prompt directory")
    prompts = []
    for path in sorted((root / "prompts").glob("*.json")):
        require(not path.is_symlink(), "Symlinked prompt: " + path.name)
        prompt = json.loads(path.read_text(encoding="utf-8"))
        require(isinstance(prompt, dict) and prompt.get("id") == path.stem and ID.fullmatch(path.stem),
                "Prompt filename/ID mismatch: " + path.name)
        translations = prompt.get("prompt_i18n")
        require(isinstance(translations, dict) and set(translations) == LOCALES - {"en"},
                "Expected two translations beside SKILL.md: " + path.name)
        file = safe_path(root, f"prompts/{path.stem}/SKILL.md")
        require(file.is_file() and not file.parent.is_symlink() and not file.is_symlink()
                and file.stat().st_size <= 16384, "Missing or invalid SKILL.md: " + path.stem)
        raw = file.read_bytes().decode("utf-8")
        header = skill_header(prompt)
        require(raw.startswith(header) and raw.endswith("\n"), "Invalid SKILL.md header or newline: " + path.stem)
        prompt["prompt_i18n"] = {"en": raw[len(header):-1], **translations}
        validate_prompt(prompt)
        prompts.append(prompt)
    require(prompts, "No prompt sources")
    return prompts


def catalog_entry(prompt):
    return {**{key: value for key, value in prompt.items() if key in METADATA},
            "path": "prompts/" + prompt["id"] + ".json",
            "skill": body_ref(f"prompts/{prompt['id']}/SKILL.md", skill_markdown(prompt))}


def make_plan(root, remove_ids=()):
    prompts = {p["id"]: p for p in load_prompts(root)}
    old_catalog = json.loads((root / "catalogs/prompts.json").read_text())
    old_ids = [item["id"] for item in old_catalog]
    require(len(old_ids) == len(set(old_ids)), "Duplicate old catalog ID")
    require(isinstance(remove_ids, (tuple, list, set, frozenset)), "Removal IDs must be a collection")
    require(all(isinstance(pid, str) and ID.fullmatch(pid) for pid in remove_ids), "Invalid removal ID")
    retired = set(remove_ids)
    require(len(retired) == len(remove_ids), "Duplicate removal ID")
    require(retired <= set(old_ids), "Unknown removal ID")
    require(not retired & CORE, "Removing preserved built-ins is not supported")
    require(not retired & set(prompts), "Remove the authorized source files before rebuilding")
    require(set(old_ids) - set(prompts) == retired,
            "Removing existing prompts requires explicit --remove-prompt IDs")
    retired_paths = {"prompts/" + pid + ".json" for pid in retired}
    retired_paths.update(f"prompts/{pid}/SKILL.md" for pid in retired)
    ordered = [pid for pid in old_ids if pid not in retired] + sorted(set(prompts) - set(old_ids))
    catalog = [catalog_entry(prompts[pid]) for pid in ordered]
    outputs = {"catalogs/prompts.json": json_bytes(catalog)}
    summary = json.loads((root / "catalogs/summary.json").read_text())
    summary["prompts"] = len(catalog)
    outputs["catalogs/summary.json"] = json_bytes(summary)
    profile = json.loads((root / "profiles/default.json").read_text())
    profile["prompts"] = list(dict.fromkeys([pid for pid in profile["prompts"] if pid not in retired] + ordered))
    require(set(profile["prompts"]) == set(prompts), "Unknown default-profile prompt")
    prompt_files = {item["path"] for item in catalog} | {item["skill"]["path"] for item in catalog}
    profile["files"] = sorted((set(profile["files"]) - retired_paths) | prompt_files)
    profile["payload_bytes"] = sum(len(outputs[p]) if p in outputs else safe_path(root, p).stat().st_size
                                   for p in profile["files"])
    outputs["profiles/default.json"] = json_bytes(profile)
    manifest = load_manifest(root)
    recorded = {item["path"]: item for item in manifest["files"]}
    actual = {p.relative_to(root).as_posix() for p in resource_files(root)}
    allowed = set(recorded) | set(outputs) | SUPPORT_FILES | prompt_files
    require(not actual - allowed, "Unexpected local files; not adding to manifest: " + ", ".join(sorted(actual - allowed)))
    require(retired_paths <= set(recorded), "Removal source path is not recorded in the manifest")
    require(not (retired_paths & actual), "Remove the retired prompt and its SKILL.md before rebuilding")
    require(not set(recorded) - actual - retired_paths, "Removing recorded files is not supported")
    require(not any(p.endswith(".tmp") for p in actual), "Temporary file found; refusing manifest update")
    files = []
    for relative in sorted(actual | set(outputs)):
        path = safe_path(root, relative)
        require(not path.is_symlink(), "Symlinked resource: " + relative)
        data = outputs[relative] if relative in outputs else path.read_bytes()
        entry = dict(recorded.get(relative, {}))
        entry.update(path=relative, bytes=len(data), sha256=sha256(data))
        entry.setdefault("content_type", {".json": "application/json", ".md": "text/markdown", ".py": "text/x-python"}.get(path.suffix, "application/octet-stream"))
        entry.setdefault("category", "prompt" if relative.startswith("prompts/") else "documentation" if relative.startswith("docs/") else "tooling")
        if relative.startswith("prompts/"):
            if "source" not in entry:
                entry["source"] = {"kind": "original-typebook-prompt"}
            elif entry["source"].get("kind") == "frontend-builtin":
                entry["source"] = {**entry["source"], "metadata_note": "TypeBook maintains the translated instructions and metadata here. The paired SKILL.md contains the English instructions."}
        files.append(entry)
    manifest.update(counts=summary, files=files, total_bytes=sum(p["bytes"] for p in files))
    # This descriptive revision is supplied only on an intentional catalog update.
    # Later book-only imports preserve it when their generated book data is unchanged.
    if outputs["catalogs/prompts.json"] != (root / "catalogs/prompts.json").read_bytes():
        manifest["revision"] = "2026-12-22-prompt-skills"
    finish_manifest(manifest, outputs)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--write", action="store_true")
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--recover", action="store_true")
    modes.add_argument("--render", metavar="PROMPT_ID")
    parser.add_argument("--remove-prompt", action="append", default=[], metavar="PROMPT_ID",
                        help="Explicitly retire an authorized non-builtin ID after its tracked source is removed; repeatable")
    parser.add_argument("--locale", help="Instruction locale for --render: en, zh-CN, ja; other locales fall back to English")
    parser.add_argument("--values", help='JSON object, e.g. {"word":"pear"}; --render only')
    args = parser.parse_args()
    require(args.values is None or args.render, "--values requires --render")
    require(args.locale is None or args.render, "--locale requires --render")
    require(not args.remove_prompt or not (args.render or args.recover), "--remove-prompt cannot be used with --render or --recover")
    if args.recover:
        recover_transaction(ROOT)
        print(json.dumps({"status": "ok", "mode": "recover"}))
        return
    require(not transaction_directory(ROOT).exists(), "Interrupted resource import exists; run --recover first")
    if args.render:
        prompts = {p["id"]: p for p in load_prompts(ROOT)}
        require(args.render in prompts, "Unknown prompt ID")
        print(render_prompt(prompts[args.render], json.loads(args.values) if args.values else None, args.locale or "en"))
        return
    plan = make_plan(ROOT, args.remove_prompt)
    changed = [p for p, data in plan.items() if not (ROOT / p).is_file() or (ROOT / p).read_bytes() != data]
    if args.check:
        require(not changed, "Generated outputs differ: " + ", ".join(changed))
    if args.write:
        apply_plan(ROOT, plan, changed)
    print(json.dumps({"status": "ok", "mode": "write" if args.write else "check" if args.check else "dry-run",
                      "prompts": len(load_prompts(ROOT)), "changed_files": changed}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, UnicodeError, TypeError) as error:
        print("Prompt build failed: " + str(error), file=sys.stderr)
        raise SystemExit(1)
