#!/usr/bin/env python3
"""Wire fetcher. Plain Python 3, no installs.

Collects headlines (title + link + date only) from the sources in content/wire_sources.json and
merges them into two private inboxes:
  content/wire_official.json  government sources (items you tick "Show" can appear on the site)
  content/wire_media.json     news outlets (private watch list, never published)
Existing items keep your edits (Show, plain-English line). A status report goes to content/wire_status.json.
"""
import json, os, hashlib, re, sys, html, urllib.request, urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = "PoliticsCrucibleWire/1.0 (headline monitor; contact info@civicbridgestrategies.com)"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CAPS = {"official": 150, "media": 250}

def load(path, default):
    try: return json.load(open(os.path.join(ROOT, path), encoding="utf-8"))
    except Exception: return default

def save(path, data):
    with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False); f.write("\n")

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, application/json, */*"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()

def iso(s):
    if not s: return ""
    s = s.strip()
    try: return parsedate_to_datetime(s).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception: pass
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
        return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception: return ""

def local(tag): return tag.rsplit("}", 1)[-1]

def parse_feed(raw):
    root = ET.fromstring(raw)
    out = []
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"): continue
        d = {local(c.tag): c for c in el}
        title = (d["title"].text or "").strip() if "title" in d else ""
        link = ""
        if "link" in d:
            link = (d["link"].get("href") or d["link"].text or "").strip()
            if not link:
                for c in el:
                    if local(c.tag) == "link" and c.get("href"): link = c.get("href"); break
        date = ""
        for k in ("pubDate", "published", "updated", "date"):
            if k in d and d[k].text: date = iso(d[k].text); break
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", title))
        desc = ""
        for k in ("description", "summary", "content"):
            if k in d and d[k].text:
                desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", d[k].text)).strip()[:300]; break
        if title and link: out.append({"title": title, "link": link, "published": date, "detail": desc})
    return out

def parse_fr(raw):
    data = json.loads(raw)
    return [{"title": r.get("title", "").strip(), "link": r.get("html_url", ""), "published": iso(r.get("publication_date", "")), "detail": (r.get("abstract") or "")[:300]}
            for r in data.get("results", []) if r.get("title") and r.get("html_url")]

def main():
    cfg = load("content/wire_sources.json", {"sources": []})
    inbox = {"official": load("content/wire_official.json", {"items": []}).get("items", []),
             "media": load("content/wire_media.json", {"items": []}).get("items", [])}
    known = {g: {i.get("link"): i for i in items} for g, items in inbox.items()}
    status = []
    for s in cfg["sources"]:
        g = s.get("group", "media")
        got, err_all = None, []
        for url in s["urls"]:
            try:
                raw = get(url)
                got = parse_fr(raw) if s.get("type") == "federal_register" else parse_feed(raw)
                if got: break
                err_all.append(f"{url}: no items found")
            except Exception as e:
                err_all.append(f"{url}: {type(e).__name__} {e}")
        if not got:
            status.append({"source": s["name"], "ok": False, "detail": " | ".join(err_all), "checked": NOW}); print("FAIL", s["name"], err_all); continue
        new = 0
        for it in got[: s.get("limit", 15)]:
            if it["link"] in known[g]:
                if g == "official" and it.get("detail") and not known[g][it["link"]].get("detail"): known[g][it["link"]]["detail"] = it["detail"]
                continue
            rec = {"id": hashlib.md5(it["link"].encode()).hexdigest()[:10], "source": s["name"], "title": it["title"], "link": it["link"],
                   "published": it["published"] or NOW, "found": NOW}
            if g == "official": rec.update({"show": False, "plain": "", "detail": it.get("detail", "")})
            inbox[g].append(rec); known[g][it["link"]] = rec; new += 1
        status.append({"source": s["name"], "ok": True, "detail": f"{len(got)} items read, {new} new", "checked": NOW}); print("OK  ", s["name"], len(got), "new:", new)
    for g, items in inbox.items():
        for i in items:
            for k in ("title", "detail"):
                if i.get(k): i[k] = re.sub(r"\s+", " ", html.unescape(i[k])).strip()
        items.sort(key=lambda i: i.get("published", ""), reverse=True)
        keep = [i for i in items if i.get("show")]
        rest = [i for i in items if not i.get("show")][: CAPS[g]]
        merged = sorted(keep + rest, key=lambda i: i.get("published", ""), reverse=True)
        save(f"content/wire_{g}.json", {"items": merged})
    save("content/wire_status.json", {"last_run": NOW, "sources": status})
    print("done")

if __name__ == "__main__":
    main()
