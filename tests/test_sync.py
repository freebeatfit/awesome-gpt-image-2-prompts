import json
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from PIL import Image

from scripts import build_readme, sync


def sample(**overrides):
    return {
        "id": "sample", "title": "Night Market", "category": "scenes-architecture",
        "prompt": "Night market illuminated by paper lanterns.\nShow food stalls in the foreground.",
        "creator": "Creator", "post_url": "https://example.org/posts/1",
        "preview": "previews/sample.jpg", "image_url": "https://example.org/media/1",
        "model": "gpt-image-2", "mode": "t2i", "aspect_ratio": "3:2", "watermark": "no",
    } | overrides


class SyncTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "data").mkdir()

    def catalog(self, *rows):
        (self.root / "data/prompts.json").write_text(json.dumps(rows), encoding="utf-8")

    def test_rejects_links_inside_prompts(self):
        self.catalog(sample(prompt="Add the text example.com."))
        with self.assertRaisesRegex(ValueError, "contains a link"):
            sync.read_catalog(self.root)

    def test_rejects_duplicate_or_unsafe_ids(self):
        for rows in ((sample(), sample()), (sample(id="../sample"),)):
            with self.subTest(rows=rows):
                self.catalog(*rows)
                with self.assertRaisesRegex(ValueError, "Invalid or repeated prompt ID"):
                    sync.read_catalog(self.root)

    def test_edit_requires_a_reference_count(self):
        self.catalog(sample(mode="edit"))
        with self.assertRaisesRegex(ValueError, "Invalid input count"):
            sync.read_catalog(self.root)
        self.catalog(sample(mode="edit", inputs=3))
        self.assertEqual(sync.read_catalog(self.root)[0]["inputs"], 3)

    def test_jpeg_caps_the_long_side_for_both_orientations(self):
        for size, expected in (((2048, 1200), (1024, 600)), ((1200, 2048), (600, 1024))):
            with self.subTest(size=size):
                with Image.open(BytesIO(sync.jpeg_preview(Image.new("RGB", size)))) as image:
                    self.assertEqual((image.format, image.size), ("JPEG", expected))

    @patch.object(sync, "download_image", return_value=Image.new("RGB", (1500, 1000)))
    def test_sync_writes_raw_bytes_and_retains_existing_preview(self, download):
        row = sample()
        self.catalog(row)
        self.assertEqual(sync.sync(self.root), 1)
        path = self.root / "data/prompts/sample.txt"
        self.assertEqual(path.read_bytes(), row["prompt"].encode("utf-8"))
        self.assertEqual(sync.sync(self.root, check=True), 1)
        self.assertEqual(sync.sync(self.root), 1)
        download.assert_called_once_with(row["image_url"])
        path.write_text("stale", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Raw prompt differs"):
            sync.sync(self.root, check=True)
        self.assertEqual(path.read_text(), "stale")


class ReadmeTests(unittest.TestCase):
    def test_try_link_has_only_the_requested_query_parameters(self):
        result = urlsplit(build_readme.try_url("sample"))
        self.assertEqual(result.netloc + result.path, "freebeat.ai/gpt-image-2")
        self.assertEqual(parse_qs(result.query), {
            "prompt_id": ["sample"], "utm_source": ["github"], "utm_campaign": ["gpt-image-2"],
        })

    def test_category_uses_relative_previews_and_renders_reference_count(self):
        row = sample(mode="edit", inputs=2, prompt="A prompt containing ``` as literal text.")
        card = build_readme.prompt_card(row, build_readme.LABELS["en"], "../")
        self.assertIn('src="../previews/sample.jpg"', card)
        self.assertIn("[Creator](https://example.org/posts/1)", card)
        self.assertIn("Reference images: 2", card)
        self.assertIn("````text\n" + row["prompt"] + "\n````", card)

    def test_catalog_has_matching_prompts_previews_and_galleries(self):
        entries = sync.read_catalog(sync.ROOT)
        self.assertGreaterEqual(len(entries), 60)
        self.assertEqual(set(sync.CATEGORIES), {row["category"] for row in entries})
        self.assertEqual(sync.sync(sync.ROOT, check=True), len(entries))
        self.assertEqual(build_readme.build(sync.ROOT, check=True), len(build_readme.LABELS) + len(sync.CATEGORIES))


if __name__ == "__main__":
    unittest.main()
