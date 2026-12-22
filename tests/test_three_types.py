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
FIXTURE_DIRECTORY = REPOSITORY_ROOT / "tests" / "fixtures" / "content"
STATIC_DIRECTORY = REPOSITORY_ROOT / "web"
KNOWLEDGE_DIRECTORY = REPOSITORY_ROOT / "tests" / "fixtures" / "knowledge"
RATED_RUNNER = REPOSITORY_ROOT / "tests" / "rated_projection.py"
STAR_LABEL = re.compile(r"\b[1-5][- ]stars?\b|star rating|accepted automatically", re.I)
TIER_WORDS = re.compile(r"\b(lead|feature|minimum) tier\b|tier:", re.I)
RELEASE_TITLES = {
    "lead": "Fixture: a complete item with every field",
    "feature": "Fixture: a guard model that shipped",
    "brief": "Fixture: a router that is still pending",
}
POST_TITLES = ("Fixture post: what we are watching this week", "Fixture post: a correction to a fictional release")
ARTICLE_TITLES = (
    "Fixture story: guard models now name their parents",
    "Fixture story: open weights for fictional speech",
    "Fixture story: routers are released with their evaluation sets",
)


def _papyrus_executable():
    beside_interpreter = Path(sys.executable).parent / "papyrus"
    return str(beside_interpreter) if beside_interpreter.exists() else (shutil.which("papyrus") or "papyrus")


def _project(rated):
    output_directory = Path(tempfile.mkdtemp(prefix="shipped-three-types-"))
    command = [sys.executable, str(RATED_RUNNER)] if rated else [_papyrus_executable()]
    result = subprocess.run(
        [
            *command, "system", "pages", "project", "--all",
            "--from-dir", str(FIXTURE_DIRECTORY),
            "--static-dir", str(STATIC_DIRECTORY),
            "--knowledge-dir", str(KNOWLEDGE_DIRECTORY),
            "--out", str(output_directory),
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return output_directory


def _stories_region(page):
    return page.split('id="front-stories-h"')[1].split('id="ledger-h"')[0]


def _page(output_directory, relative_path):
    return id_pages.story_page_text(output_directory, relative_path) if relative_path else (output_directory / "index.html").read_text(encoding="utf-8")


def _slot(page, tier):
    return re.search(rf'<div class="papyrus-slot" data-tier="{tier}">(.*?)</div>\s*(?=<div class="papyrus-slot"|</div>)', page, re.S).group(1)


@unittest.skipUnless(
    (Path(sys.executable).parent / "papyrus").exists() or shutil.which("papyrus"),
    "the papyrus command from papyrus-newsroom is not installed",
)
class ThreeTypesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plain_directory = _project(rated=False)
        cls.rated_directory = _project(rated=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.plain_directory, ignore_errors=True)
        shutil.rmtree(cls.rated_directory, ignore_errors=True)

    def test_the_front_leads_with_the_rated_stories_as_a_lead_a_feature_and_a_brief(self):
        stories = _stories_region(_page(self.rated_directory, ""))
        lead = re.search(r'<article class="markus-card markus-card--lead" data-tier="lead">(.*?)</article>', stories, re.S).group(1)
        self.assertIn(ARTICLE_TITLES[0], lead)
        self.assertIn(ARTICLE_TITLES[1], _slot(stories, "feature"))
        self.assertIn(ARTICLE_TITLES[2], _slot(stories, "minimum"))

    def test_stories_come_before_the_release_ledger_and_the_ledger_holds_only_releases(self):
        page = _page(self.rated_directory, "")
        self.assertLess(page.index('id="front-stories-h"'), page.index('id="ledger-h"'))
        ledger = page.split('id="ledger-h"')[1].split("</section>")[0]
        for title in (*POST_TITLES, *ARTICLE_TITLES):
            self.assertNotIn(title, ledger)
        for title in RELEASE_TITLES.values():
            self.assertIn(title, ledger)
        self.assertNotIn("markus-card", ledger)
        self.assertEqual(ledger.count('<span class="status-stamp '), ledger.count('<li class="board-row">'))

    def test_the_stories_are_never_set_in_the_release_ledger_and_the_releases_never_in_the_stories(self):
        stories = _stories_region(_page(self.rated_directory, ""))
        for title in RELEASE_TITLES.values():
            self.assertNotIn(title, stories)
        self.assertNotIn("type-label-release", stories)

    def test_the_front_names_the_leads_type_and_lists_the_posts_in_a_panel_of_their_own(self):
        stories = _stories_region(_page(self.plain_directory, ""))
        self.assertRegex(stories, r'<p class="papyrus-card-kicker">Article / [^<]+</p>')
        panel = stories.split('<section class="papyrus-top-posts"')[1].split("</section>")[0]
        self.assertIn("Latest posts</h2>", panel)
        for title in POST_TITLES:
            self.assertIn(title, panel)
        for title in ARTICLE_TITLES:
            self.assertNotIn(title, panel)
        self.assertNotIn("type-label-release", stories)

    def test_an_unrated_site_draws_every_story_as_a_brief_and_the_releases_still_get_a_ledger(self):
        page = _page(self.plain_directory, "")
        self.assertNotIn('<div class="papyrus-slot" data-tier="feature">', _stories_region(page))
        self.assertIn('class="ledger-status"', page)

    def test_the_board_lists_all_three_types_each_labelled_and_only_releases_carry_a_status_and_reader_islands(self):
        board = _page(self.plain_directory, "new").split('class="board desk-board"')[1].split("</ol>")[0]
        rows = re.findall(r'<li class="board-row">.*?</li>', board, re.S)
        by_type = {kind: [row for row in rows if f"type-label-{kind}" in row] for kind in ("release", "article", "post")}
        self.assertEqual({kind: len(found) for kind, found in by_type.items()}, {"release": 4, "article": 3, "post": 2})
        for row in by_type["release"]:
            self.assertIn("status-stamp", row)
            self.assertIn('data-island="Vote"', row)
        for row in by_type["article"] + by_type["post"]:
            self.assertNotIn("status-stamp", row)
            self.assertNotIn('data-island="Vote"', row)

    def test_every_story_card_has_a_picture_and_the_ledger_has_none(self):
        page = _page(self.rated_directory, "")
        cards = re.findall(r'<article class="markus-card.*?</article>', _stories_region(page), re.S)
        self.assertGreater(len(cards), 3)
        for card in cards:
            self.assertIn('<svg class="parcel ', card)
        self.assertNotIn("parcel", page.split('id="ledger-h"')[1].split("</section>")[0])

    def test_the_front_groups_articles_by_the_beat_in_their_front_matter_and_links_each_to_its_page(self):
        stories = _stories_region(_page(self.rated_directory, ""))
        self.assertNotIn('data-section="stories"', stories)
        self.assertIn('<h2 class="papyrus-group-title"><a href="/decisions/">Decisions in the wild</a></h2>', stories)

    def test_the_posts_index_lists_both_posts_under_the_posts_heading(self):
        page = _page(self.plain_directory, "posts")
        for title in POST_TITLES:
            self.assertTrue(title in page, title)
        self.assertIn("<h1>Posts</h1>", page)
        self.assertEqual(page.count('<article class="markus-card'), 2)

    def test_a_post_page_is_a_plain_story_page_not_a_signal_page(self):
        page = _page(self.plain_directory, "posts/fixture-post-watching")
        self.assertIn("a short note, not a catalogue entry", page)
        for signal_only in ("Primary evidence", "signal-layout", "status-stamp", 'data-island="Vote"'):
            self.assertNotIn(signal_only, page)

    def test_a_release_page_keeps_the_signal_page_components(self):
        page = _page(self.plain_directory, "open-weights/fixture-full-contract")
        for component in ("Primary evidence", "Ratings", "status-stamp"):
            self.assertIn(component, page)

    def test_no_public_page_prints_a_star_rating_or_an_automatic_acceptance_mark(self):
        for directory in (self.plain_directory, self.rated_directory):
            for path in directory.rglob("*.html"):
                text = re.sub(r"<(script|style)\b.*?</\1>", "", path.read_text(encoding="utf-8"), flags=re.S)
                visible = re.sub(r"<[^>]+>", " ", text)
                self.assertIsNone(STAR_LABEL.search(visible), path.relative_to(directory).as_posix())
                self.assertIsNone(TIER_WORDS.search(visible), path.relative_to(directory).as_posix())


if __name__ == "__main__":
    unittest.main()
