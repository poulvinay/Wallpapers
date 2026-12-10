#!/usr/bin/env python3
"""Validate or sanitize wallpaper submissions. No contributor code is imported."""

import argparse
import glob
import hashlib
import json
import os
import re
import sys
import warnings
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIZE = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000
MAX_SIDE = 20_000
FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED = {"title", "category", "tags", "resolution", "permission_to_redistribute"}
OPTIONAL = {"subcategory", "source_url", "creator", "license", "description"}
warnings.simplefilter("error", Image.DecompressionBombWarning)


def fail(message):
    raise ValueError(message)


def input_path(prompt):
    """Read a path with Tab completion when the terminal supports readline."""
    try:
        import readline
    except ImportError:
        return input(prompt)

    previous_completer = readline.get_completer()
    previous_delimiters = readline.get_completer_delims()

    def complete_path(text, state):
        matches = sorted(glob.glob(glob.escape(text) + "*"))
        matches = [match + os.sep if os.path.isdir(match) else match for match in matches]
        return matches[state] if state < len(matches) else None

    readline.set_completer_delims(" \t\n")
    readline.set_completer(complete_path)
    readline.parse_and_bind("tab: complete")
    try:
        return input(prompt)
    finally:
        readline.set_completer(previous_completer)
        readline.set_completer_delims(previous_delimiters)


def load_image(path, reject_metadata=True):
    if path.stat().st_size > MAX_SIZE:
        fail(f"{path}: exceeds 20 MiB")
    with Image.open(path) as image:
        fmt = image.format
        if fmt not in {"JPEG", "PNG", "WEBP"}:
            fail(f"{path}: unsupported image format {fmt!r}")
        if image.format != FORMATS.get(path.suffix.lower()):
            fail(f"{path}: extension does not match decoded {fmt} format")
        if getattr(image, "n_frames", 1) != 1:
            fail(f"{path}: animated images are not allowed")
        width, height = image.size
        if width > MAX_SIDE or height > MAX_SIDE or width * height > MAX_PIXELS:
            fail(f"{path}: dimensions {width}x{height} exceed limits")
        image.verify()
    with Image.open(path) as image:
        image.load()
        metadata_keys = {"exif", "xmp", "xml:com.adobe.xmp", "comment"}
        if reject_metadata and (image.getexif() or any(key.lower() in metadata_keys or key.lower().startswith("text") for key in image.info)):
            fail(f"{path}: embedded metadata found; re-encode it with the sanitizer before submitting")
        return image.copy(), fmt


def validate_metadata(path, category, image_size):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        fail(f"{path}: invalid UTF-8 JSON: {exc}")
    if not isinstance(data, dict):
        fail(f"{path}: metadata must be a JSON object")
    missing, extra = REQUIRED - data.keys(), data.keys() - REQUIRED - OPTIONAL
    if missing:
        fail(f"{path}: missing fields: {', '.join(sorted(missing))}")
    if extra:
        fail(f"{path}: unknown fields: {', '.join(sorted(extra))}")
    if not isinstance(data["title"], str) or not data["title"].strip():
        fail(f"{path}: title must be a non-empty string")
    for key in ("creator", "license", "description", "source_url"):
        if key in data and not isinstance(data[key], str):
            fail(f"{path}: {key} must be a string")
    if data.get("subcategory") is not None and not isinstance(data.get("subcategory"), str):
        fail(f"{path}: subcategory must be a string or null")
    if not isinstance(data["tags"], list) or any(not isinstance(tag, str) or not tag.strip() for tag in data["tags"]):
        fail(f"{path}: tags must be an array of non-empty strings")
    if not isinstance(data["category"], str) or data["category"] != category or not SLUG.fullmatch(data["category"]):
        fail(f"{path}: category must match parent directory {category!r} and use a lowercase slug")
    if data["resolution"] != f"{image_size[0]}x{image_size[1]}":
        fail(f"{path}: resolution must match image ({image_size[0]}x{image_size[1]})")
    if data.get("source_url") and not data["source_url"].startswith(("https://", "http://")):
        fail(f"{path}: source_url must be an http(s) URL or left blank")
    if data["permission_to_redistribute"] is not True:
        fail(f"{path}: permission_to_redistribute must be true")


def difference_hash(image):
    pixels = list(ImageOps.grayscale(image).resize((9, 8)).getdata())
    value = 0
    for y in range(8):
        for x in range(8):
            value = (value << 1) | (pixels[y * 9 + x] > pixels[y * 9 + x + 1])
    return value


def validate(root):
    root = root.resolve()
    images = {}
    expected_metadata = set()
    errors = []
    wallpaper_root = root / "wallpapers"
    metadata_root = root / "metadata"
    if not wallpaper_root.exists() and not metadata_root.exists():
        print("No wallpapers/ or metadata/ directories; no submissions to validate.")
        return
    if wallpaper_root.is_symlink():
        fail("wallpapers/: symlinks are not allowed")
    if metadata_root.is_symlink():
        fail("metadata/: symlinks are not allowed")
    if wallpaper_root.exists():
        for path in sorted(wallpaper_root.rglob("*")):
            if path.is_symlink():
                errors.append(f"{path.relative_to(root)}: symlinks are not allowed")
                continue
            if path.is_dir():
                continue
            rel = path.relative_to(wallpaper_root)
            if len(rel.parts) != 2 or not SLUG.fullmatch(rel.parts[0]):
                errors.append(f"{path.relative_to(root)}: expected wallpapers/<category>/<filename>")
                continue
            if path.suffix.lower() not in FORMATS:
                errors.append(f"{path.relative_to(root)}: unsupported file type under wallpapers/")
                continue
            meta = metadata_root / rel.parts[0] / f"{path.stem}.json"
            if meta.is_symlink():
                errors.append(f"{meta.relative_to(root)}: symlinks are not allowed")
                continue
            if not meta.is_file():
                errors.append(f"{path.relative_to(root)}: missing metadata/{rel.parts[0]}/{path.stem}.json")
                continue
            expected_metadata.add(meta)
            try:
                image, _fmt = load_image(path)
                validate_metadata(meta, rel.parts[0], image.size)
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                fingerprint = difference_hash(image)
                images[path] = (digest, fingerprint)
            except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
                errors.append(str(exc))
    if metadata_root.exists():
        for path in sorted(metadata_root.rglob("*")):
            if path.is_symlink():
                errors.append(f"{path.relative_to(root)}: symlinks are not allowed")
                continue
            if path.is_dir():
                continue
            rel = path.relative_to(metadata_root)
            if len(rel.parts) != 2 or not SLUG.fullmatch(rel.parts[0]):
                errors.append(f"{path.relative_to(root)}: expected metadata/<category>/<filename>.json")
            elif path.suffix.lower() != ".json":
                errors.append(f"{path.relative_to(root)}: only JSON files are allowed under metadata/")
            elif path not in expected_metadata:
                errors.append(f"{path.relative_to(root)}: metadata has no matching image")
    items = list(images.items())
    for i, (path_a, (hash_a, dhash_a)) in enumerate(items):
        for path_b, (hash_b, dhash_b) in items[i + 1:]:
            if hash_a == hash_b:
                errors.append(f"duplicate image bytes: {path_a.relative_to(root)} and {path_b.relative_to(root)}")
            elif (dhash_a ^ dhash_b).bit_count() <= 4:
                print(f"NOTICE: visually similar images; maintainer review required: {path_a.relative_to(root)} and {path_b.relative_to(root)}")
    if errors:
        print("Wallpaper validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        raise SystemExit(1)
    print(f"Wallpaper validation passed ({len(images)} image(s)).")


def sanitize(source, destination):
    source, destination = Path(source), Path(destination)
    if source.stat().st_size > MAX_SIZE:
        fail("input exceeds 20 MiB")
    image, fmt = load_image(source, reject_metadata=False)
    if destination.suffix.lower() not in FORMATS or FORMATS[destination.suffix.lower()] != fmt:
        fail(f"output extension must match input format {fmt}")
    image = ImageOps.exif_transpose(image)
    if fmt == "JPEG":
        image = image.convert("RGB")
    elif fmt == "PNG":
        image = image.convert("RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB")
    elif fmt == "WEBP" and image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA" if "A" in image.getbands() else "RGB")
    options = {"optimize": True}
    if fmt == "JPEG":
        options["quality"] = 92
    image.save(destination, format=fmt, **options)
    if destination.stat().st_size > MAX_SIZE:
        destination.unlink(missing_ok=True)
        fail("sanitized output exceeds 20 MiB")
    print(f"Sanitized {source} -> {destination} ({fmt}, {image.width}x{image.height})")


def add_interactively(source=None):
    """Ask for a category and information, then place a clean image in the archive."""
    if source is None:
        suggestions = sorted(
            path for path in Path.cwd().iterdir()
            if path.is_file() and not path.is_symlink() and path.suffix.lower() in FORMATS
        )
        if suggestions:
            print("Pictures in this project folder:")
            for number, path in enumerate(suggestions, 1):
                print(f"  {number}. {path.name}")
            print("  Or type a different file path.")
            selection = input_path("Choose a number or enter a file path (press Tab to complete): ").strip().strip('"')
            if selection.isdigit() and 1 <= int(selection) <= len(suggestions):
                source = suggestions[int(selection) - 1]
            else:
                source = selection
        else:
            source = input_path("Path to the wallpaper image (press Tab to complete): ").strip().strip('"')
    source = Path(source).expanduser()
    if not source.is_file():
        fail(f"image file not found: {source}")
    if source.is_symlink():
        fail("please choose the actual image file, not a shortcut or symlink")
    image, _fmt = load_image(source, reject_metadata=False)

    wallpaper_root = Path("wallpapers")
    if wallpaper_root.is_symlink():
        fail("wallpapers/ cannot be a symlink")
    categories = sorted(
        path.name for path in wallpaper_root.iterdir()
        if path.is_dir() and not path.is_symlink() and SLUG.fullmatch(path.name)
    ) if wallpaper_root.exists() else []
    print("\nChoose a category:")
    for number, category in enumerate(categories, 1):
        print(f"  {number}. {category}")
    create_number = len(categories) + 1
    print(f"  {create_number}. Create a new category")
    while True:
        choice = input("Enter a number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= create_number:
            break
        print("Please enter one of the numbers shown above.")
    if int(choice) == create_number:
        while True:
            category = input("New category name (lowercase, use hyphens for spaces): ").strip()
            if SLUG.fullmatch(category):
                break
            print("Use lowercase letters, numbers, and single hyphens, for example: space-art")
    else:
        category = categories[int(choice) - 1]

    title = input("Wallpaper title: ").strip()
    creator = input("Creator or photographer (optional): ").strip()
    license_name = input("License or usage permission (optional): ").strip()
    source_url = input("Original source URL (optional): ").strip()
    tags = [tag.strip() for tag in input("Tags, separated by commas (optional): ").split(",") if tag.strip()]
    description = input("Short description (optional): ").strip()
    confirmation = input("Do you own this image or have permission to share it? Type yes to confirm: ").strip().lower()
    if confirmation != "yes":
        fail("permission was not confirmed; no files were added")
    if not title:
        fail("a title is required; no files were added")
    if source_url and not source_url.startswith(("https://", "http://")):
        fail("source URL must start with http:// or https://; no files were added")

    directory = wallpaper_root / category
    metadata_directory = Path("metadata") / category
    if directory.is_symlink():
        fail(f"{directory} cannot be a symlink")
    if Path("metadata").is_symlink() or metadata_directory.is_symlink():
        fail(f"{metadata_directory} cannot be a symlink")
    destination = directory / source.name
    metadata_file = metadata_directory / f"{destination.stem}.json"
    if destination.exists() or metadata_file.exists():
        fail(f"a file with that name already exists in {directory}; rename your image and try again")
    directory.mkdir(parents=True, exist_ok=True)
    metadata_directory.mkdir(parents=True, exist_ok=True)
    try:
        sanitize(source, destination)
        cleaned_image, _cleaned_format = load_image(destination)
        metadata = {
            "title": title,
            "category": category,
            "subcategory": None,
            "tags": tags,
            "resolution": f"{cleaned_image.width}x{cleaned_image.height}",
            "source_url": source_url,
            "creator": creator,
            "license": license_name,
            "permission_to_redistribute": True,
            "description": description,
        }
        metadata_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        source.resolve().unlink()
    except Exception:
        destination.unlink(missing_ok=True)
        metadata_file.unlink(missing_ok=True)
        raise
    print(f"\nImage added to wallpapers/{category}/")
    print(f"Information saved to metadata/{category}/{destination.stem}.json")
    print("Run the validation command before submitting.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate", help="validate wallpapers in a repository tree")
    check.add_argument("--root", default=".")
    add = sub.add_parser("add", help="choose a category and add an image interactively")
    add.add_argument("image", nargs="?", help="image path; if omitted, you will be asked")
    clean = sub.add_parser("sanitize", help="decode and re-encode one image")
    clean.add_argument("source")
    clean.add_argument("destination")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            validate(Path(args.root))
        elif args.command == "add":
            add_interactively(args.image)
        else:
            sanitize(args.source, args.destination)
    except (ValueError, OSError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
