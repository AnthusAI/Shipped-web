import re
from pathlib import Path

CANONICAL_LINK = re.compile(r'<link rel="canonical" href="([^"]+)"')
STORED_PAGES_BY_SLUG_ADDRESS = {}


def _stored_pages_by_slug_address(output_directory):
    key = str(output_directory)
    if key not in STORED_PAGES_BY_SLUG_ADDRESS:
        addresses = {}
        for page in Path(output_directory).rglob("index.html"):
            match = CANONICAL_LINK.search(page.read_text(encoding="utf-8"))
            if match:
                segments = match.group(1).split("//", 1)[-1].split("/", 1)[-1].strip("/").split("/")
                if len(segments) == 3:
                    addresses.setdefault(f"{segments[0]}/{segments[2]}", page.parent)
        STORED_PAGES_BY_SLUG_ADDRESS[key] = addresses
    return STORED_PAGES_BY_SLUG_ADDRESS[key]


def stored_page_directory(output_directory, relative_path):
    """The folder a page is stored in. A Story is stored once, under its id (`<base>/<id>/`), and answers at `<base>/<id>/<slug>/`; a slug address (`<base>/<slug>`) finds it by the canonical link."""
    relative = relative_path.strip("/")
    directly = Path(output_directory) / relative
    if (directly / "index.html").exists():
        return directly
    return _stored_pages_by_slug_address(output_directory).get(relative, directly)


def story_page_text(output_directory, relative_path):
    return (stored_page_directory(output_directory, relative_path) / "index.html").read_text(encoding="utf-8")
