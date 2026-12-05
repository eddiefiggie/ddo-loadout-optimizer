"""Validate offline Chrome observations of an explicitly scoped Wiki category roster."""
import argparse
import json
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit


def article_title(url, relative=False, *, continuation=False):
    parts = urlsplit(url)
    query = parse_qs(parts.query)
    member_anchor = (continuation and not relative and parts.fragment == "mw-pages"
                     and parts.path == "/index.php" and len(query.get("pagefrom", [])) == 1
                     and len(query.get("title", [])) == 1 and query["title"][0].startswith("Category:"))
    if ((parts.scheme, parts.netloc) != (("", "") if relative else ("https", "ddowiki.com"))
            or (parts.fragment and not member_anchor)):
        raise ValueError(f"Unexpected Wiki link: {url}")
    if parts.path.startswith("/page/"):
        return unquote(parts.path[6:]).replace("_", " ")
    if parts.path == "/index.php":
        names = query.get("title", [])
        if len(names) == 1:
            return names[0].replace("_", " ")
    raise ValueError(f"Missing article identity: {url}")


def positive(value):
    return type(value) is int and value > 0


def build_index(scope, capture):
    """Coverage applies only to the independent scope supplied by the reviewer."""
    if capture["schema"] != 1 or not scope or len(set(scope)) != len(scope):
        raise ValueError("Expected v1 capture and distinct category start URLs")
    pages = {p["url"]: p for p in capture["pages"]}
    if len(pages) != len(capture["pages"]):
        raise ValueError("Duplicate category page")
    seen, items, exclusions = set(), {}, []
    for start in scope:
        category = article_title(start)
        if not category.startswith("Category:") or urlsplit(start).query:
            raise ValueError("Scope must start at the first category page")
        url, revision, page_id = start, None, None
        listed = set()
        total = None
        while url is not None:
            if url in seen or url not in pages:
                raise ValueError(f"Missing or repeated continuation: {url}")
            seen.add(url)
            p = pages[url]
            if (article_title(url, continuation=url != start) != category or p["title"] != category or not positive(p["revision"])
                    or not positive(p["pageId"]) or (revision and revision != p["revision"])
                    or (page_id and page_id != p["pageId"]) or not p["members"]):
                raise ValueError(f"Changed or empty category: {url}")
            if not positive(p["total"]) or (total is not None and total != p["total"]):
                raise ValueError(f"Changed category population: {url}")
            total = p["total"]
            revision, page_id = p["revision"], p["pageId"]
            for row in p["members"]:
                title, href = row["title"], row["href"]
                if article_title(href, relative=True) != title or title in listed:
                    raise ValueError(f"Ambiguous category member: {title}")
                listed.add(title)
                receipt = dict(category=category, revision=revision, page=url, href=href)
                if title.startswith("Item:"):
                    items.setdefault(title, []).append(receipt)
                else:
                    exclusions.append(dict(title=title, **receipt))
            url = p["next"]
        if len(listed) != total:
            raise ValueError(f"Incomplete category population: {category}")
    if seen != set(pages) or not items:
        raise ValueError("Unreachable pages or empty item population")
    identities = capture["identities"]
    if set(identities) != set(items):
        raise ValueError("Every discovered item needs an observed identity")
    by_id, by_title = {}, {}
    for title, receipts in items.items():
        item = identities[title]
        if (item["title"] != title or article_title(item["canonical"]) != title
                or not positive(item["revision"]) or not positive(item["pageId"])
                or item["pageId"] in by_id):
            raise ValueError(f"Unresolved redirect or conflicting item identity: {title}")
        by_id[item["pageId"]] = title
        by_title[title] = dict(**item, appearances=receipts)
    return dict(schema=1, categories=scope, items=by_title, excluded=exclusions)


def compatibility(index, published):
    """Separate comparison report. Never feeds discovery or overwrites publication."""
    ids = {r["pageId"] for r in index["items"].values()}
    positions, matched = [], set()
    for position, row in enumerate(published):
        page_id = row["pageId"]
        if page_id is not None and not positive(page_id):
            raise ValueError("Compatibility pageId must be a reviewed ID or null")
        found = page_id in ids
        if found:
            matched.add(page_id)
        positions.append(dict(position=position, publishedId=row["publishedId"],
                              pageId=page_id, matched=found))
    return dict(positions=positions, wikiOnly=sorted(ids - matched))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--compatibility", type=Path)
    args = parser.parse_args()
    index = build_index(json.loads(args.scope.read_text()), json.loads(args.capture.read_text()))
    if args.compatibility:
        index = compatibility(index, json.loads(args.compatibility.read_text()))
    print(json.dumps(index, ensure_ascii=False, indent=2))
