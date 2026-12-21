import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import id_pages  # noqa: E402

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIRECTORY = REPOSITORY_ROOT / "web"
FIXTURE_DIRECTORY = REPOSITORY_ROOT / "tests" / "fixtures" / "content"
KNOWLEDGE_DIRECTORY = REPOSITORY_ROOT / "tests" / "fixtures" / "knowledge"


def _papyrus_executable():
    beside_interpreter = Path(sys.executable).parent / "papyrus"
    return str(beside_interpreter) if beside_interpreter.exists() else (shutil.which("papyrus") or "papyrus")


class StoryIdAddressesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output_directory = Path(tempfile.mkdtemp(prefix="shipped-id-addresses-"))
        result = subprocess.run(
            [_papyrus_executable(), "system", "pages", "project", "--all", "--from-dir", str(FIXTURE_DIRECTORY), "--static-dir", str(STATIC_DIRECTORY), "--knowledge-dir", str(KNOWLEDGE_DIRECTORY), "--out", str(cls.output_directory)],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            raise AssertionError(result.stdout + result.stderr)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.output_directory, ignore_errors=True)

    def test_the_site_addresses_stories_by_id(self):
        settings = json.loads((STATIC_DIRECTORY / "projection.json").read_text(encoding="utf-8"))
        self.assertEqual(settings["urls"]["storyAddress"], "id")

    def test_every_story_is_stored_once_under_its_id_with_a_markdown_twin_and_an_id_canonical_link(self):
        for slug_address in ("open-weights/fixture-full-contract", "decisions/fixture-guard-one", "stories/fixture-story-newest"):
            directory = id_pages.stored_page_directory(self.output_directory, slug_address)
            self.assertRegex(directory.name, r"^[0-9a-f]{8}$", slug_address)
            self.assertTrue((directory / "index.md").exists(), slug_address)
            base, slug = slug_address.split("/")
            page = (directory / "index.html").read_text(encoding="utf-8")
            self.assertIn(f'<link rel="canonical" href="https://shipped.anth.us/{base}/{directory.name}/{slug}/"', page)
            self.assertFalse((self.output_directory / base / slug).exists(), f"{slug_address} has no page of its own at the slug address")

    def test_the_sitemap_names_id_addresses_only(self):
        sitemap = (self.output_directory / "sitemap.xml").read_text(encoding="utf-8")
        self.assertRegex(sitemap, r"<loc>https://shipped\.anth\.us/open-weights/[0-9a-f]{8}/fixture-full-contract/</loc>")
        self.assertNotIn("<loc>https://shipped.anth.us/open-weights/fixture-full-contract/</loc>", sitemap)
        slug_only = re.findall(r"<loc>https://shipped\.anth\.us/(?:open-weights|decisions|stories|shipped)/(?![0-9a-f]{8}/)[^<]+</loc>", sitemap)
        self.assertEqual(slug_only, [])
