from html.parser import HTMLParser


class Fields(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields = []
        self.labels = {}
        self.ids = {}
        self.stack = []

    def handle_starttag(self, tag, attrs):
        attr = {k: v or "" for k, v in attrs}
        text = []
        if attr.get("id"):
            self.ids[attr["id"]] = text
        if tag == "label" and attr.get("for"):
            self.labels.setdefault(attr["for"], []).append(text)
        if tag in ("input", "textarea", "select"):
            if tag == "input" and attr.get("type", "").lower() in ("hidden", "submit", "button", "image"):
                return
            wrapper = next((words for name, props, words in reversed(self.stack)
                            if name == "label" and "for" not in props), [])
            self.fields.append((self.getpos()[0], tag, attr, wrapper))
        if tag not in "area base br col embed hr img input link meta param source track wbr".split():
            self.stack.append((tag, attr, text))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if not data.strip() or any(tag in ("script", "style", "textarea", "select") for tag, _, _ in self.stack):
            return
        for _, _, text in self.stack:
            text.append(data)

    def missing(self):
        # Resolve references only after reading labels that follow their fields.
        for line, tag, attr, wrapper in self.fields:
            if wrapper or attr.get("aria-label", "").strip():
                continue
            if any(self.labels.get(attr.get("id"), [])):
                continue
            if any(self.ids.get(key) for key in attr.get("aria-labelledby", "").split()):
                continue
            yield line, tag


def check(ctx, site, paths):
    for path in paths:
        page = site.call(path).value
        if page["status"] != 200:
            ctx.cannot_run(f"{path} returned {page['status']}")
        parser = Fields()
        parser.feed(page["body"])
        parser.close()
        if not parser.fields:
            ctx.cannot_run(f"No form fields to check on {path}")
        for _ in parser.fields:
            ctx.case()
        for line, tag in parser.missing():
            ctx.fail(f"{path} line {line}: {tag} has no label with text")
