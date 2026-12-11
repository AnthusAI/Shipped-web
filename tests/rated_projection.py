"""Projects the fixture content as if editors had rated some Stories, on a fixed day.

Content files carry no editors' ratings and the projector counts display windows from today, so a plain fixture build can never show a lead or a feature.
This runner gives the projector the ratings in tests/fixtures/story-ratings.json (relative file path to stars) and a fixed projection day, then runs the
same `papyrus` command line the other tests use. It is for tests and for local previews only.
"""

import datetime
import json
import sys
from pathlib import Path

from papyrus.cli import main
from papyrus_content.projection.directory_source import DirectoryContentSource
from papyrus_content.projection.standard.projector import StandardMarkusProjector

RATINGS_PATH = Path(__file__).with_name("fixtures") / "story-ratings.json"
PROJECTION_DAY = datetime.date(2026, 10, 23)
FILE_ITEM_PREFIX = "file:"


def _load_with_lineage(original):
    def load(self):
        fresh = self._rows is None
        rows = original(self)
        if fresh:
            for item_id, row in rows.items():
                row["lineageId"] = item_id
        return rows

    return load


def _file_ratings(self, summaries):
    ratings = json.loads(RATINGS_PATH.read_text(encoding="utf-8"))
    return {f"{FILE_ITEM_PREFIX}{path}": stars for path, stars in ratings.items()}


def rate_fixture_stories():
    DirectoryContentSource._load = _load_with_lineage(DirectoryContentSource._load)
    DirectoryContentSource.story_stars = _file_ratings
    StandardMarkusProjector.clock = staticmethod(lambda: PROJECTION_DAY)


if __name__ == "__main__":
    rate_fixture_stories()
    sys.exit(main())
