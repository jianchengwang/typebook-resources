#!/usr/bin/env python3
"""Validate the three compile-time companion modes and rebuild their source catalog.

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
from import_hf_readers import (ROOT, apply_plan, body_ref, json_bytes, recover_transaction,
                               require, resource_files, safe_path, sha256,
                               transaction_directory)

LOCALES = {"en", "zh-CN", "ja"}
LEVELS = {"A1", "A2", "B1", "B2", "C1", "C2"}
CORE = ("builtin-typing-article", "builtin-english-companion", "builtin-english-only")
SELECTION_GROUPS = {
    "conversation": {"en": "Conversation", "zh-CN": "英语会话", "ja": "英会話"},
    "reading-writing": {"en": "Reading and writing", "zh-CN": "阅读与写作", "ja": "読む・書く"},
}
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
    require(pid in CORE, "Unknown built-in mode")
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
    typing = pid == "builtin-typing-article"
    require(prompt["selection_tier"] == "core" and prompt["variables"] == [], "Invalid built-in settings")
    require(prompt["output_type"] == "text" and prompt["display_type"] == ("reading" if typing else "chat")
            and prompt["category"] == ("typing-practice" if typing else "english-learning")
            and group == ("reading-writing" if typing else "conversation"), "Invalid built-in routing")
    for field in ("tags", "cefr_levels"):
        values = prompt.get(field)
        require(isinstance(values, list) and values and all(clean_text(v) for v in values), "Invalid " + field + ": " + pid)
        require(len(values) == len(set(values)), "Duplicate " + field + ": " + pid)
    require(set(prompt["cefr_levels"]) <= LEVELS, "Invalid CEFR level: " + pid)
    bodies = prompt["prompt_i18n"]
    require(isinstance(bodies, dict) and set(bodies) == LOCALES, "Invalid prompt locales: " + pid)
    require(all(clean_text(v, multiline=True) for v in bodies.values()), "Invalid localized prompt: " + pid)
    require(all("{{" not in s and "}}" not in s for s in bodies.values()), "Unresolved built-in placeholder")


def render_prompt(prompt, locale="en"):
    """Preview the compile-time instructions in a supported language."""
    validate_prompt(prompt)
    require(isinstance(locale, str) and bool(locale), "Locale must be a nonempty string")
    return prompt["prompt_i18n"].get(locale, prompt["prompt_i18n"]["en"])


def skill_header(prompt):
    """Canonical two-field YAML front matter. No YAML dependency is needed."""
    description = prompt.get("description")
    require(clean_text(description) and len(description) <= 1024
            and not re.search(r"[<>]", description), "Invalid skill description")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9 .,’'-]*\.", description):
        description = json.dumps(description, ensure_ascii=False)
    name = prompt["id"]
    return f"---\nname: {name}\ndescription: {description}\n---\n\n"


def skill_markdown(prompt):
    return (skill_header(prompt) + prompt["prompt_i18n"]["en"] + "\n").encode("utf-8")


def load_prompts(root):
    """Join a required SKILL.md with metadata and two translations for local rendering."""
    require(not (root / "prompts").is_symlink(), "Symlinked prompt directory")
    sources = root / "prompts"
    require({p.name for p in sources.iterdir()} == set(CORE) | {pid + ".json" for pid in CORE},
            "The compile-time catalog must contain exactly three built-in mode pairs")
    prompts = []
    for name in CORE:
        path = sources / (name + ".json")
        require(not path.is_symlink(), "Symlinked prompt: " + path.name)
        prompt = json.loads(path.read_text(encoding="utf-8"))
        require(isinstance(prompt, dict) and prompt.get("id") == path.stem,
                "Prompt filename/ID mismatch: " + path.name)
        translations = prompt.get("prompt_i18n")
        require(isinstance(translations, dict) and set(translations) == LOCALES - {"en"},
                "Expected two translations beside SKILL.md: " + path.name)
        file = safe_path(root, f"prompts/{path.stem}/SKILL.md")
        require(file.is_file() and not file.parent.is_symlink() and not file.is_symlink()
                and file.stat().st_size <= 16384, "Missing or invalid SKILL.md: " + path.stem)
        require({p.name for p in file.parent.iterdir()} == {"SKILL.md"}, "Unexpected built-in mode file")
        raw = file.read_bytes().decode("utf-8")
        header = skill_header(prompt)
        require(raw.startswith(header) and raw.endswith("\n"), "Invalid SKILL.md header or newline: " + path.stem)
        prompt["prompt_i18n"] = {"en": raw[len(header):-1], **translations}
        validate_prompt(prompt)
        prompts.append(prompt)
    return prompts


def catalog_entry(prompt):
    return {**{key: value for key, value in prompt.items() if key in METADATA},
            "path": "prompts/" + prompt["id"] + ".json",
            "skill": body_ref(f"prompts/{prompt['id']}/SKILL.md", skill_markdown(prompt))}


def make_plan(root):
    catalog = [catalog_entry(item) for item in load_prompts(root)]
    outputs = {"catalogs/prompts.json": json_bytes(catalog)}
    summary = json.loads((root / "catalogs/summary.json").read_text())
    summary["prompts"] = len(catalog)
    outputs["catalogs/summary.json"] = json_bytes(summary)
    profile = json.loads((root / "profiles/default.json").read_text())
    # These sources are verified and compiled in advance. The runtime imports packages.
    profile["prompts"] = []
    prompt_files = {item["path"] for item in catalog} | {item["skill"]["path"] for item in catalog}
    profile["files"] = sorted(set(profile["files"]) - prompt_files - {"catalogs/prompts.json"})
    profile["payload_bytes"] = sum(len(outputs[p]) if p in outputs else safe_path(root, p).stat().st_size
                                   for p in profile["files"])
    outputs["profiles/default.json"] = json_bytes(profile)
    manifest = load_manifest(root)
    recorded = {item["path"]: item for item in manifest["files"]}
    actual = {p.relative_to(root).as_posix() for p in resource_files(root)}
    allowed = set(recorded) | set(outputs) | SUPPORT_FILES | prompt_files
    require(not actual - allowed, "Unexpected local files; not adding to manifest: " + ", ".join(sorted(actual - allowed)))
    require(not set(recorded) - actual, "Removing recorded files is not supported")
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
        manifest["revision"] = "2026-12-22-offline-activities"
    finish_manifest(manifest, outputs)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--write", action="store_true")
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--recover", action="store_true")
    modes.add_argument("--render", metavar="PROMPT_ID")
    parser.add_argument("--locale", help="Instruction locale for --render: en, zh-CN, ja; other locales fall back to English")
    args = parser.parse_args()
    require(args.locale is None or args.render, "--locale requires --render")
    if args.recover:
        recover_transaction(ROOT)
        print(json.dumps({"status": "ok", "mode": "recover"}))
        return
    require(not transaction_directory(ROOT).exists(), "Interrupted resource import exists; run --recover first")
    if args.render:
        prompts = {p["id"]: p for p in load_prompts(ROOT)}
        require(args.render in prompts, "Unknown prompt ID")
        print(render_prompt(prompts[args.render], args.locale or "en"))
        return
    plan = make_plan(ROOT)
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
