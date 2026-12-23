"""Checks the built site: every link from one page to a place in a page lands on something that exists.

    python tools/check_site.py site
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attributes):
        found = dict(attributes)
        if found.get("id"):
            self.ids.add(found["id"])
        if tag == "a" and found.get("href"):
            self.links.append(found["href"])


def main(root: Path) -> int:
    pages = {}
    for path in root.rglob("*.html"):
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        pages[path.resolve()] = page
    wrong = []
    for path, page in pages.items():
        for link in page.links:
            parts = urlsplit(link)
            if parts.scheme or parts.netloc or link.startswith(("mailto:", "/")):
                continue
            target = path if not parts.path else (path.parent / unquote(parts.path)).resolve()
            if target.is_dir():
                target = target / "index.html"
            if target.suffix != ".html":
                if not target.exists():
                    wrong.append(f"{path.relative_to(root.resolve())}: {link} (no such file)")
                continue
            if target not in pages:
                wrong.append(f"{path.relative_to(root.resolve())}: {link} (no such page)")
            elif parts.fragment and unquote(parts.fragment) not in pages[target].ids and not re.match(r"__", parts.fragment):
                wrong.append(f"{path.relative_to(root.resolve())}: {link} (no such place in the page)")
    for line in sorted(set(wrong)):
        print(line)
    print(f"{len(pages)} pages, {sum(len(p.links) for p in pages.values())} links, {len(set(wrong))} wrong")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "site")))
