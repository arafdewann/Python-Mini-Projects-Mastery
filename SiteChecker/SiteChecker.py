"""Checks a website for problems I look for before launch.

Run it:  python SiteChecker/SiteChecker.py https://example.com --pages 20
It looks for broken links, missing titles and descriptions, images without alt text,
slow pages and missing security headers. Use it on sites you look after.
"""
import argparse
import time
import urllib.error
import urllib.request
from collections import deque
from html.parser import HTMLParser
from urllib.parse import urldefrag, urljoin, urlsplit

HEADERS = {
    "content-security-policy": "limits which scripts can run",
    "x-content-type-options": "stops the browser guessing file types",
    "strict-transport-security": "keeps visitors on https",
    "referrer-policy": "limits what other sites learn about your visitors",
}


class Page(HTMLParser):
    """Collects the parts of a page we want to check."""

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.title, self.description, self.language = "", "", ""
        self.headings, self.no_alt, self.links = 0, [], []
        self.viewport = False
        self._in_title = False
        self.feed(html)
        self.title = " ".join(self.title.split())

    def handle_starttag(self, tag, attributes):
        found = {name: value or "" for name, value in attributes}
        if tag == "html":
            self.language = found.get("lang", "")
        elif tag == "title":
            self._in_title = True
        elif tag == "meta":
            name = found.get("name", "").lower()
            if name == "description":
                self.description = found.get("content", "").strip()
            self.viewport = self.viewport or name == "viewport"
        elif tag == "h1":
            self.headings += 1
        elif tag == "img" and "alt" not in found:  # an empty alt is fine for decoration
            self.no_alt.append(found.get("src", "?"))
        elif tag == "a" and found.get("href"):
            self.links.append(found["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, text):
        if self._in_title:
            self.title += text


def problems_on(page):
    """Return a list of plain sentences about what is wrong."""
    found = []
    if not page.title:
        found.append("No title")
    elif len(page.title) > 65:
        found.append(f"Title is long ({len(page.title)} letters), Google may cut it")
    if not page.description:
        found.append("No description")
    if not page.language:
        found.append('No language, add <html lang="en">')
    if not page.viewport:
        found.append("No viewport tag, so it won't fit phones")
    if page.headings != 1:
        found.append(f"{page.headings} main headings (h1), one is best")
    if page.no_alt:
        found.append(f"{len(page.no_alt)} images without alt text: {', '.join(page.no_alt[:3])}")
    return found


def clean_link(base, link):
    """Turn a link into a full address, or None for mailto:, tel: and similar."""
    try:
        full = urldefrag(urljoin(base, link.strip()))[0]
        return full if urlsplit(full).scheme in ("http", "https") else None
    except ValueError:
        return None


def fetch(url, timeout=10):
    """Return status, headers, text, seconds and the final address. Status 0 means no answer."""
    request = urllib.request.Request(url, headers={"User-Agent": "SiteChecker/1.0"})
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as answer:
            text = ""
            if "html" in answer.headers.get("Content-Type", ""):
                charset = answer.headers.get_content_charset() or "utf-8"
                try:
                    text = answer.read(3_000_000).decode(charset, "replace")
                except LookupError:  # the site named a charset that doesn't exist
                    text = ""
            headers = {name.lower(): value for name, value in answer.headers.items()}
            return answer.status, headers, text, time.perf_counter() - start, answer.url
    except urllib.error.HTTPError as error:
        return error.code, {}, "", time.perf_counter() - start, url
    except (OSError, ValueError):
        return 0, {}, "", time.perf_counter() - start, url


def check_site(start, limit=20, get=fetch, pause=0.2):
    """Walk through the site and return {address: [problems]}."""
    report, broken_from = {}, {}
    home = None
    waiting, seen = deque([start]), {start}
    while waiting and len(report) < limit:
        url = waiting.popleft()
        status, headers, text, seconds, final = get(url)
        if status == 0 or status >= 400:
            where = f" (linked from {broken_from[url]})" if url in broken_from else ""
            report[url] = [f"{'No answer' if status == 0 else f'Error {status}'}{where}"]
            continue
        if home is None:
            home = urlsplit(final).netloc  # so example.com can move to www.example.com
        page = Page(text) if text else None
        found = problems_on(page) if page else []
        if seconds > 2:
            found.append(f"Slow, took {seconds:.1f} seconds")
        if url == start:
            found += [f"No {name} header, it {why}" for name, why in HEADERS.items() if name not in headers]
        report[url] = found
        for link in page.links if page else []:
            full = clean_link(final, link)
            if full and full not in seen and urlsplit(full).netloc == home:
                seen.add(full)
                broken_from[full] = url
                waiting.append(full)
        time.sleep(pause)  # be polite to the server
    return report


def main():
    options = argparse.ArgumentParser(description="Check a website for common problems")
    options.add_argument("url")
    options.add_argument("--pages", type=int, default=20, help="most pages to open (default 20)")
    chosen = options.parse_args()
    url = chosen.url if "://" in chosen.url else "https://" + chosen.url
    if not urlsplit(url).path:
        url += "/"  # example.com and example.com/ are the same page
    report = check_site(url, max(1, chosen.pages))
    for address, found in report.items():
        print(f"\n{address}")
        print("\n".join(f"  - {problem}" for problem in found) or "  Looks good")
    total = sum(map(len, report.values()))
    print(f"\nChecked {len(report)} pages, found {total} things to fix.")


if __name__ == "__main__":
    main()
