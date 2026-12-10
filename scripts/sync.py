#!/usr/bin/env python3
import argparse
import json
import re
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = (
    "posters-infographics", "product-ads", "portraits-fashion", "photo-editing",
    "anime-illustration", "comics-stickers", "ui-mockups", "scenes-architecture",
)
MODELS = {
    "gpt-image-2": "GPT Image 2",
    "gpt-image-2.5": "GPT Image 2.5",
    "gpt-image-2.5-flare": "GPT Image 2.5 Flare",
    "gpt-image-2.5-sunburst": "GPT Image 2.5 Sunburst",
    "gpt-image-2.6": "GPT Image 2.6",
    "gpt-image-2.6-flare": "GPT Image 2.6 Flare",
    "gpt-image-2.6-sunburst": "GPT Image 2.6 Sunburst",
}
ID = re.compile(r"[a-z0-9-]{1,64}")
LINK = re.compile(
    r"(?i)\b(?:[a-z][a-z0-9+.-]*://|www\.|mailto:|t\.co/)"
    r"|(?<![\w@/])(?:[a-z0-9-]+\.)+(?:com|net|org|ai|io|app|dev|co|xyz)(?=[/:?#]|\b)"
)
MAX_IMAGE_BYTES = 30 * 1024 * 1024
PREVIEW_SIZE = 1024


def is_https(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and bool(parts.hostname)


def read_catalog(root):
    entries = json.loads((root / "data/prompts.json").read_text(encoding="utf-8"))
    ids = set()
    for row in entries:
        prompt_id = row["id"]
        inputs = row.get("inputs", 0)
        if not ID.fullmatch(prompt_id) or prompt_id in ids:
            raise ValueError(f"Invalid or repeated prompt ID: {prompt_id}")
        ids.add(prompt_id)
        if row["category"] not in CATEGORIES or row["model"] not in MODELS:
            raise ValueError(f"Unknown category or model: {prompt_id}")
        if row["mode"] not in ("t2i", "edit") or type(inputs) is not int:
            raise ValueError(f"Invalid mode or input count: {prompt_id}")
        if (row["mode"] == "edit" and inputs < 1) or (row["mode"] == "t2i" and inputs != 0):
            raise ValueError(f"Invalid input count: {prompt_id}")
        if not row["title"].strip() or not row["creator"].strip() or not row["prompt"].strip():
            raise ValueError(f"Missing title, creator, or prompt: {prompt_id}")
        if LINK.search(row["prompt"]):
            raise ValueError(f"Prompt contains a link: {prompt_id}")
        if not all(is_https(row[key]) for key in ("post_url", "image_url")):
            raise ValueError(f"Invalid source URL: {prompt_id}")
        if row["preview"] != f"previews/{prompt_id}.jpg":
            raise ValueError(f"Unexpected preview path: {prompt_id}")
        if "input_preview" in row and (
            row["mode"] != "edit" or row["input_preview"] != f"previews/{prompt_id}-input.jpg"
        ):
            raise ValueError(f"Unexpected input preview path: {prompt_id}")
        if not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", row["aspect_ratio"]):
            raise ValueError(f"Invalid aspect ratio: {prompt_id}")
        if "size" in row and not re.fullmatch(r"[1-9][0-9]*x[1-9][0-9]*", row["size"]):
            raise ValueError(f"Invalid image size: {prompt_id}")
        if row["watermark"] not in ("yes", "no"):
            raise ValueError(f"Missing watermark review: {prompt_id}")
    return entries


def download_image(url):
    request = Request(url, headers={"User-Agent": "awesome-gpt-image-2-prompts/1.0"})
    with urlopen(request, timeout=25) as response:
        if not is_https(response.url):
            raise ValueError(f"Expected an HTTPS image: {response.url}")
        data = response.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError(f"Image exceeds {MAX_IMAGE_BYTES} bytes: {url}")
    with Image.open(BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source).convert("RGBA")
    background = Image.new("RGBA", image.size, "white")
    return Image.alpha_composite(background, image).convert("RGB")


def jpeg_preview(image):
    image = image.copy()
    image.thumbnail((PREVIEW_SIZE, PREVIEW_SIZE), Image.Resampling.LANCZOS)
    with BytesIO() as output:
        image.save(output, "JPEG", quality=82, optimize=True)
        return output.getvalue()


def write_if_changed(path, content):
    if path.is_file() and path.read_bytes() == content:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        temporary.write(content)
        temporary_path = Path(temporary.name)
    try:
        temporary_path.chmod(0o644)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def check_preview(path):
    with Image.open(path) as image:
        if image.format != "JPEG" or max(image.size) > PREVIEW_SIZE:
            raise ValueError(f"Expected a JPEG at most {PREVIEW_SIZE}px on its long side: {path}")
        image.load()


def sync(root, check=False):
    entries = read_catalog(root)
    for row in entries:
        raw = root / "data/prompts" / f"{row['id']}.txt"
        prompt = row["prompt"].encode("utf-8")
        preview = root / row["preview"]
        if check:
            if not raw.is_file() or raw.read_bytes() != prompt:
                raise ValueError(f"Raw prompt differs from catalog: {raw}")
        else:
            if not preview.is_file():
                write_if_changed(preview, jpeg_preview(download_image(row["image_url"])))
            write_if_changed(raw, prompt)
        check_preview(preview)
        if "input_preview" in row:
            check_preview(root / row["input_preview"])
    return len(entries)


def main():
    parser = argparse.ArgumentParser(description="Sync raw text and previews from the reviewed GPT Image catalog.")
    parser.add_argument("--check", action="store_true", help="Verify raw text and JPEGs without writing files.")
    args = parser.parse_args()
    count = sync(ROOT, check=args.check)
    print(f"{'Verified' if args.check else 'Synced'} {count} prompts and JPEG previews")


if __name__ == "__main__":
    main()
