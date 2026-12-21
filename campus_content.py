"""Read campus page text and extract dated events."""
import re
from datetime import date
from html.parser import HTMLParser
from exam_plans import infer_event_type


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.title = ""
        self.in_title = False
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "nav", "footer"):
            self.hidden += 1
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag in ("script", "style", "nav", "footer") and self.hidden:
            self.hidden -= 1
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if not self.hidden and data.strip():
            self.parts.append(data.strip())
            if self.in_title:
                self.title += data.strip()

def campus_helpers(db):
    def passages(source):
        parts = re.split(r"(?<=[.!?])\s+|\n+", source["body"])
        return [p.strip() for p in parts if len(p.strip()) > 20]

    def extract_events(body, url):
        found = set()
        for line in re.split(r"\n|(?<=[.!?])\s+", body):
            match = re.search(r"\b(20\d\d-\d\d-\d\d)\b", line)
            if match:
                try:
                    date.fromisoformat(match.group(1))
                except ValueError:
                    continue
                title, day = line[:140].strip(), match.group(1)
                found.add((title, day))
                db().execute("INSERT OR IGNORE INTO events(title,day,source,type) VALUES(?,?,?,?)", (title, day, url, infer_event_type(line)))
        return found

    return passages, extract_events
