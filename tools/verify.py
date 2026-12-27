#!/usr/bin/env python3
"""Verify a standalone TypeBook resource directory without network access."""
import hashlib
import json
import pathlib
import sys
import featured_apps
import site_themes
from manifest_io import load_manifest
from rebuild_skills import build_catalog
from rebuild_metadata import localized_dictionaries
from urllib.parse import unquote
from import_hf_readers import apply_title_translations
from story_anthology import read_config, preserved_books, build as build_anthology

ROOT = pathlib.Path(__file__).resolve().parent.parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_path(relative):
    require(isinstance(relative, str) and relative, "Missing relative path")
    decoded = unquote(relative)
    parts = pathlib.PurePosixPath(decoded)
    require(
        not parts.is_absolute() and not set(parts.parts) & {"..", "."}
        and "\\" not in decoded and ":" not in decoded and "\x00" not in decoded,
        "Unsafe path: " + relative,
    )
    path = ROOT / relative
    require(path.resolve().is_relative_to(ROOT), "Path escapes repository: " + relative)
    return path


def read_json(relative):
    return json.loads(safe_path(relative).read_text(encoding="utf-8-sig"))


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def verify_body(body):
    path = safe_path(body["path"])
    require(path.is_file(), "Missing body: " + body["path"])
    require(path.stat().st_size == body["bytes"], "Body size mismatch: " + body["path"])
    require(digest(path) == body["sha256"], "Body checksum mismatch: " + body["path"])


def verify_dictionary_inventory(rows, recorded, profile, summary):
    paths = {row["body"]["path"] for row in rows}
    ids = [row["id"] for row in rows]
    require(len(paths) == len(ids) == summary["dictionaries"]
            and sum(row["word_count"] for row in rows) == summary["dictionary_entries"],
            "Dictionary summary or body count mismatch")
    indexed = {name for name in recorded if name.startswith("dictionaries/") and name.endswith(".json")}
    require(indexed == paths, "Dictionary inventory differs from the catalog")
    require(profile["dictionaries"] == ids and paths <= set(profile["files"]),
            "Default profile dictionary mismatch")


def model_dependencies(entrypoint):
    model = read_json(entrypoint)
    refs = model.get("FileReferences", {})
    paths = [refs[key] for key in ("Moc", "Physics", "Pose", "DisplayInfo", "UserData") if refs.get(key)]
    paths.extend(refs.get("Textures", []))
    paths.extend(item["File"] for item in refs.get("Expressions", []) if item.get("File"))
    for group in refs.get("Motions", {}).values():
        for item in group:
            paths.extend(item[key] for key in ("File", "Sound") if item.get(key))
    folder = pathlib.PurePosixPath(entrypoint).parent
    for path in paths:
        require(isinstance(path, str) and bool(path), "Invalid model dependency")
        full = (folder / path).as_posix()
        require(safe_path(full).is_file(), "Missing model dependency: " + full)
    return len(paths)


def main():
    manifest = load_manifest(ROOT)
    require(manifest["schema_version"] == 2, "Unsupported manifest version")
    recorded = {}
    total_bytes = 0
    for item in manifest["files"]:
        relative = item["path"]
        require(relative not in recorded, "Duplicate manifest path: " + relative)
        path = safe_path(relative)
        require(path.is_file() and not path.is_symlink(), "Missing or symlinked file: " + relative)
        require(path.stat().st_size == item["bytes"], "Size mismatch: " + relative)
        require(digest(path) == item["sha256"], "Checksum mismatch: " + relative)
        recorded[relative] = item
        total_bytes += item["bytes"]
    actual = {
        file.relative_to(ROOT).as_posix() for file in ROOT.rglob("*")
        if file.is_file() and ".git" not in file.relative_to(ROOT).parts
        and "__pycache__" not in file.relative_to(ROOT).parts and file.name != ".DS_Store"
    } - {"manifest.json"}
    require(actual == set(recorded), "Manifest differs from directory: " + str(sorted(actual ^ set(recorded))))

    catalogs = {}
    for name, reference in manifest["catalogs"].items():
        require(reference["path"] in recorded, "Untracked catalog: " + name)
        catalogs[name] = read_json(reference["path"])
    for name in ("books", "dictionaries", "articles", "collections", "live2d"):
        ids = [item["id"] for item in catalogs[name]]
        require(len(ids) == len(set(ids)), "Duplicate resource ID in " + name)

    import course_catalog
    course_rows, _ = course_catalog.build(ROOT,
        [book for book in catalogs['books'] if book.get('practice', {}).get('series')],
        [d for d in catalogs['dictionaries'] if d.get('practice', {}).get('series') or d.get('practice', {}).get('dialogue')])
    require(course_rows == catalogs['courses'], 'Course index differs from the curriculum')
    require(catalogs['summary']['courses'] == len(course_rows), 'Course count mismatch')
    for row in course_rows:
        verify_body(row['cover'])
        if row['mode'] == 'paired':
            verify_body(row['materials']['chapters'])
        if row['mode'] == 'vocabulary':
            verify_body(row['vocabulary']['body'])
            require(row['vocabulary']['count'] == catalogs['summary']['vocabulary_headwords']
                    and row['lesson_count'] == catalogs['summary']['vocabulary_lessons'], 'Vocabulary coverage mismatch')
        for unit in row.get('units', []):
            verify_body(unit['body'])

    chapter_count = 0
    translations = read_json("tools/book_titles.json")
    anthology = read_config(ROOT, read_json("tools/hf_readers.json"))
    all_books = preserved_books(ROOT, catalogs["books"], anthology)
    localized = apply_title_translations(all_books, translations, all_books)
    require(localized == all_books, "Catalog title translations differ from editorial source")
    all_chapter_ids = [c["id"] for b in all_books for c in b["chapters"]]
    require(len(all_chapter_ids) == len(set(all_chapter_ids)), "Duplicate public/archive chapter ID")
    if anthology:
        source_books = [b for b in all_books if b["id"] != anthology["id"]]
        expected_books, expected_files = build_anthology(ROOT, anthology, source_books, translations["books"], {})
        strip_revision = lambda b: {k: v for k, v in b.items() if k != "revision"}
        require([strip_revision(b) for b in expected_books] == [strip_revision(b) for b in catalogs["books"]],
                "Public anthology catalog differs from source records")
        require(all(safe_path(p).read_bytes() == data for p, data in expected_files.items()),
                "Anthology source, credits or migration map differ")
        for book in all_books:
            verify_body(book["cover"])
        require({key: {"path": value["path"]} for key, value in manifest.get("compatibility", {}).items()} == {"archived_books": {"path": anthology["archive_path"]},
                    "book_migrations": {"path": anthology["mapping_path"]}}, "Missing compatibility catalog references")
    for book in catalogs["books"]:
        require(book["chapter_count"] == len(book["chapters"]), "Chapter count mismatch: " + book["id"])
        verify_body(book["cover"])
        numbers = []
        for chapter in book["chapters"]:
            verify_body(chapter["body"])
            numbers.append(chapter["chapter_number"])
            require(safe_path(chapter["body"]["path"]).read_text(encoding="utf-8-sig").strip(), "Empty chapter")
        require(numbers == list(range(1, len(numbers) + 1)), "Non-sequential chapters: " + book["id"])
        chapter_count += len(numbers)
    require(catalogs["summary"]["books"] == len(catalogs["books"]), "Book summary count mismatch")
    require(catalogs["summary"]["chapters"] == chapter_count, "Chapter summary count mismatch")
    if anthology:
        archived = len(all_books) - len(catalogs["books"])
        require(catalogs["summary"]["archived_standalone_books"] == archived and
                catalogs["summary"]["archived_standalone_chapters"] == archived, "Archive summary count mismatch")
        require(catalogs["summary"]["stored_chapter_payloads"] == len({c["body"]["path"] for b in all_books for c in b["chapters"]}),
                "Unique stored chapter count mismatch")
    require(localized_dictionaries(catalogs["dictionaries"], read_json("tools/dictionary_titles.json")) == catalogs["dictionaries"],
            "Dictionary title translations differ from editorial source")
    dictionary_entries = 0
    for dictionary in catalogs["dictionaries"]:
        verify_body(dictionary["body"])
        words = read_json(dictionary["body"]["path"])
        require(isinstance(words, list) and len(words) == dictionary["word_count"], "Dictionary count mismatch: " + dictionary["id"])
        require(all(isinstance(word, dict) and isinstance(word.get("name"), str) and word["name"].strip() for word in words),
                "Invalid dictionary entry: " + dictionary["id"])
        dictionary_entries += len(words)
    for article in catalogs["articles"]:
        verify_body(article["body"])
    article_ids = {item["id"] for item in catalogs["articles"]}
    for collection in catalogs["collections"]:
        require(collection["item_count"] == len(collection["items"]), "Collection size mismatch")
        require(all(item in article_ids for item in collection["items"]), "Unknown collection article")
    skills = build_catalog(ROOT)
    require(skills == catalogs.get('skills'), 'Skill package or checksum differs from the index')
    require(len(skills) == catalogs['summary']['skills'] == manifest['counts']['skills'], 'Skill count mismatch')
    apps = featured_apps.build(ROOT)
    require(apps == catalogs.get('apps') and len(apps) == catalogs['summary']['apps'], 'App catalog mismatch')
    app_sources = list(featured_apps.source_refs(apps))
    for ref in app_sources:
        verify_body(ref)
    require(manifest["counts"] == catalogs["summary"], "Manifest summary counts differ")
    require(sum(r.get("source", {}).get("kind") == "cloudflare-public-object" for r in recorded.values())
            == catalogs["summary"]["cloudflare_objects_verified"], "Source object count mismatch")
    dependencies = 0
    for model in catalogs["live2d"]:
        files = [item for name, item in recorded.items() if name.startswith(model["directory"])]
        require(len(files) == model["file_count"], "Model file count mismatch: " + model["id"])
        require(sum(item["bytes"] for item in files) == model["bytes"], "Model size mismatch: " + model["id"])
        dependencies += model_dependencies(model["entrypoint"])
        if model["thumbnail"]:
            require(safe_path(model["thumbnail"]).is_file(), "Missing model thumbnail")

    profile = read_json("profiles/default.json")
    verify_dictionary_inventory(catalogs["dictionaries"], recorded, profile, catalogs["summary"])
    require(profile["courses"] == [c["id"] for c in catalogs["courses"]], "Default profile course mismatch")
    if anthology:
        require(profile["books"] == [b["id"] for b in catalogs["books"]], "Default profile must use public books only")
    require(len(profile["files"]) == len(set(profile["files"])), "Duplicate default-profile file")
    require(all(path in recorded for path in profile["files"]), "Unknown default-profile file")
    require(sum(recorded[path]["bytes"] for path in profile["files"]) == profile["payload_bytes"], "Default-profile size mismatch")
    default_paths = set(profile["files"])
    themes = site_themes.build(ROOT)
    require(catalogs.get('themes') == themes and len(themes) == manifest['counts']['themes'],
            'Theme catalog or checksum mismatch')
    require({p for p in recorded if p.startswith('themes/')} == {row['body']['path'] for row in themes},
            'Theme inventory differs from catalog')
    defaults = [row for row in themes if row['included_in_default_profile']]
    require(len(defaults) == 1 and profile['themes'] == [defaults[0]['id']]
            and site_themes.CATALOG in default_paths
            and {p for p in default_paths if p.startswith('themes/')} == {defaults[0]['body']['path']},
            'Default profile must include exactly one theme and the catalog')
    require(profile['skills'] == [row['id'] for row in skills], 'Default profile skill mismatch')
    require(profile['apps'] == [app['slug'] for app in apps] and featured_apps.CATALOG in default_paths
            and all(ref['path'] in default_paths for ref in app_sources), 'Default profile app mismatch')
    installed_packages = {path for path in default_paths if path.startswith('skills/')}
    expected_packages = {row[key]['path'] for row in skills for key in ('body', 'guide')}
    require('catalogs/skills.json' in default_paths and installed_packages == expected_packages,
            'Default profile skill files differ')
    for name, key in (("books", "books"), ("articles", "articles"),
                      ("collections", "collections"), ("live2d", "models")):
        require(set(profile[key]) <= {item["id"] for item in catalogs[name]}, "Unknown default-profile ID: " + key)
    selected = [model for model in catalogs["live2d"] if model["included_in_default_profile"]]
    require(profile["models"] == [model["id"] for model in selected], "Default profile model flags differ")
    included = {path for path in default_paths if path.startswith("live2d/models/")}
    expected = {path for model in selected for path in recorded if path.startswith(model["directory"])}
    require(included == expected, "Default profile model files differ")
    require(manifest["total_bytes"] == total_bytes, "Manifest total byte count differs")
    print(json.dumps({
        "status": "ok", "files_verified": len(recorded), "bytes_verified": total_bytes,
        "books": len(catalogs["books"]), "chapters": chapter_count,
        "archived_standalone_books": len(all_books) - len(catalogs["books"]),
        "books_with_localized_titles": len(localized), "title_locales": ["en", "zh-CN", "ja"],
        "dictionaries": len(catalogs["dictionaries"]), "dictionary_entries": dictionary_entries,
        "articles": len(catalogs["articles"]), "collections": len(catalogs["collections"]),
        "skills": len(skills), "skill_activities": sum(row["count"] for row in skills),
        "featured_apps": len(apps), "app_sources_verified": len(app_sources),
        "themes": len(themes), "default_theme": defaults[0]['id'],
        "offline_skill_examples": sum(
            len(activity.get("demo_i18n", {})) for row in skills
            for activity in json.loads((ROOT / row["body"]["path"]).read_text())["activities"]
        ),
        "models": len(catalogs["live2d"]),
        "model_dependencies_verified": dependencies, "default_profile_bytes": profile["payload_bytes"]
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, json.JSONDecodeError) as error:
        print("Verification failed: " + str(error), file=sys.stderr)
        raise SystemExit(1)
