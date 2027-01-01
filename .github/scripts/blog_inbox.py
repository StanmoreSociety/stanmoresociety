"""Turn emails in the blog mailbox into pull requests for review.

Harrow's planning notices are passed to the planning-watch repository instead.

The repository is public and so are its Actions logs: never print message content,
subjects or addresses.
"""

import argparse
import datetime
import email
import hashlib
import html.parser
import imaplib
import io
import ipaddress
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from email import policy
from email.utils import getaddresses
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parents[2]
PROMPT = pathlib.Path(__file__).with_name("blog_prompt.md")
IMAGE_DIR = "assets/images/blog"
CATEGORIES = ("events", "frontpage")
IMAGE_TYPES = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif", ".bmp", ".tif", ".tiff")
MAX_DRAFTS = 5  # per run, to limit AI spend
MAX_IMAGES = 6
MAX_LINKS = 20
MAX_DOWNLOAD = 15_000_000
MAX_TEXT = 20000
OPENED = "pull request opened"
NOTHING = "the AI did not find anything to publish"
BOT = ("github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com")

# Harrow's planning notices go to the private repository instead of becoming blog posts.
PLANNING_SUBJECT = re.compile(r"planning application\s*[-–—]\s*PL?/\d{4}/\d{2}\b", re.I)
PLANNING_REPO = "StanmoreSociety/planning-watch"
PLANNING_DOMAIN = "harrow.gov.uk"


class CommandError(RuntimeError):
    """A git, gh, mailbox or Copilot failure whose message is safe to log."""


class RetryLater(CommandError):
    """The email could not be passed on, so it must stay in the inbox."""


# Reading the email


def sender_of(message):
    addresses = [a.lower() for _, a in getaddresses(message.get_all("From", [])) if a]
    return addresses[0] if len(addresses) == 1 and addresses[0].count("@") == 1 else None


def authenticated(message, sender, server):
    """Whether the receiving mail server vouches for the From domain, which is easily forged."""
    results = message.get_all("Authentication-Results", [])
    if not results:
        return False
    # Only the topmost header is the receiving server's own; a sender can add others below it.
    text = re.sub(r'"(?:\\.|[^"\\])*"', '""', str(results[0]))
    count = 1
    while count:
        text, count = re.subn(r"\([^()]*\)", " ", text)
    served_by, *checks = text.lower().split(";")
    if served_by.split()[:1] != [server]:
        return False
    domain = sender.split("@")[1]
    for check in checks:
        words = check.split()
        if not words:
            continue
        fields = dict(w.split("=", 1) for w in words[1:] if "=" in w)
        if words[0] == "dmarc=pass" and fields.get("header.from") == domain:
            return True
        signer = fields.get("header.d") or fields.get("header.i", "").rpartition("@")[2]
        if words[0] == "dkim=pass" and signer == domain:
            return True
    return False


class _Page(html.parser.HTMLParser):
    """The text of an HTML email and the addresses of the pictures it links to."""

    def __init__(self):
        super().__init__()
        self.parts, self.hidden, self.links = [], 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "title"):
            self.hidden += 1
        elif tag in ("br", "p", "div", "li", "tr"):
            self.parts.append("\n")
        elif tag == "img":
            address = (dict(attrs).get("src") or "").strip()
            if address.lower().startswith(("http://", "https://")):
                self.links.append("https://" + address.split("://", 1)[1])

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title"):
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def read_html(source):
    page = _Page()
    page.feed(source)
    return "".join(page.parts), page.links


def public_address(url):
    """Refuse addresses that would let an email reach anything but the public web."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        raise ValueError("not an https address")
    for found in socket.getaddrinfo(parts.hostname, parts.port or 443, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(found[4][0]).is_global:
            raise ValueError("not a public address")
    return url


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, url):
        public_address(url)
        return super().redirect_request(request, response, code, message, headers, url)


def download(url):
    opener = urllib.request.build_opener(_PublicRedirects)
    request = urllib.request.Request(
        public_address(url), headers={"User-Agent": "Mozilla/5.0 (blog inbox)"}
    )
    with opener.open(request, timeout=20) as response:
        data = response.read(MAX_DOWNLOAD + 1)
    if len(data) > MAX_DOWNLOAD:
        raise ValueError("too large")
    return data


def linked_images(links, images):
    """Add the linked pictures to images and return notes about any left out."""
    notes = []
    for number, url in enumerate(dict.fromkeys(links)):
        if number >= MAX_LINKS or len(images) >= MAX_IMAGES:
            notes.append("linked pictures (over the limit)")
            break
        try:
            # Stricter than for attachments, because emails link to banners and logos.
            image = prepare_image(download(url), smallest=200)
        except Exception:  # a dead link must not lose the draft
            notes.append("linked picture (could not be used)")
            continue
        if image is None:
            notes.append("small linked pictures (taken to be logos or banners)")
        elif image not in images:
            images.append(image)
    return list(dict.fromkeys(notes))


def docx_text(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", "replace")
    return html.unescape(re.sub(r"<[^>]+>", "", xml.replace("</w:p>", "\n")))


def prepare_image(data, smallest=0):
    """Return a web-sized JPEG without location or other metadata, or None for logos and icons."""
    from PIL import Image, ImageOps

    try:
        from pillow_heif import register_heif_opener

        register_heif_opener()  # iPhone photos
    except ImportError:
        pass
    with Image.open(io.BytesIO(data)) as source:
        # Icons and banner logos, but not a phone's "small" (320 x 240) photo.
        if min(source.size) < smallest or (max(source.size) < 400 and min(source.size) < 200):
            return None
        profile = source.info.get("icc_profile") if source.mode in ("RGB", "RGBA") else None
        upright = ImageOps.exif_transpose(source).convert("RGBA")
    upright.thumbnail((1600, 1600))
    clean = Image.new("RGB", upright.size, "white")
    clean.paste(upright, mask=upright)
    output = io.BytesIO()
    clean.save(output, "JPEG", quality=85, optimize=True, icc_profile=profile)
    return output.getvalue()


def read_draft(message):
    """Return the text, the prepared images and the types of any attachments not used."""
    plain, rich, documents, images, unused, links = [], [], [], [], [], []
    for part in message.walk():
        if part.is_multipart():
            continue
        kind = part.get_content_type()
        suffix = pathlib.PurePath((part.get_filename() or "").lower()).suffix
        attached = part.get_content_disposition() == "attachment"
        if part.get_content_maintype() == "image" or suffix in IMAGE_TYPES:
            try:
                image = prepare_image(part.get_payload(decode=True))
            except Exception:  # one unreadable picture must not lose the draft
                unused.append(f"{suffix or kind} (unreadable)")
                continue
            if image is None:
                unused.append("small picture (taken to be a logo)")
            elif image not in images:
                images.append(image)
        elif suffix == ".docx":
            documents.append(docx_text(part.get_payload(decode=True)))
        elif kind == "text/plain":
            (documents if attached else plain).append(part.get_content())
        elif kind == "text/html" and not attached:
            text, found = read_html(part.get_content())
            rich.append(text)
            links += found
        else:
            unused.append(suffix or kind)
    unused += ["image (over the limit)"] * max(0, len(images) - MAX_IMAGES)
    unused += linked_images(links, images)
    text = "\n\n".join((plain or rich) + documents).strip()
    return text[:MAX_TEXT], images[:MAX_IMAGES], unused


# Writing the post


def parse_reply(output):
    """Return the AI's post, or None if it says there is nothing to publish."""
    result = json.loads(output[output.find("{") : output.rfind("}") + 1])
    if result.get("publishable") is False:
        return None
    if not all(isinstance(result.get(k), str) and result[k].strip() for k in ("title", "body")):
        raise ValueError("the AI reply has no title or body")
    return result


def ask_ai(message, text, images):
    prompt = (
        f"{PROMPT.read_text()}\n"
        f"Email sent: {message.get('Date', '')}\nNumber of attached images: {len(images)}\n"
        f"<email>\nSubject: {message.get('Subject', '')}\n\n{text}\n</email>\n"
    )
    with tempfile.TemporaryDirectory(prefix="blog-") as folder:
        # The email is untrusted: no tools, and none of the mailbox or repository secrets.
        command = [
            "copilot", "-p", prompt,
            "--available-tools=none", "--disable-builtin-mcps",
            "--no-custom-instructions", "--no-ask-user", "--no-auto-update", "-s",
        ]  # fmt: skip
        for number, image in enumerate(images, 1):
            path = pathlib.Path(folder, f"{number}.jpg")
            path.write_bytes(image)
            command += ["--attachment", str(path)]
        env = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "TMPDIR") if k in os.environ}
        token = os.environ.get("COPILOT_GITHUB_TOKEN")
        if token:
            env["COPILOT_GITHUB_TOKEN"] = token
        elif os.environ.get("GH_TOKEN"):
            env["GITHUB_TOKEN"] = os.environ["GH_TOKEN"]
        result = subprocess.run(
            command, cwd=folder, env=env, capture_output=True, text=True, timeout=600
        )
    if result.returncode:
        hint = ""
        if re.search(r"access denied|authenticat", result.stderr, re.I):
            hint = "; check the COPILOT_TOKEN secret"
        raise CommandError(f"Copilot exited with {result.returncode}{hint}")
    return parse_reply(result.stdout)


def inline(value, limit):
    """One line of AI text that cannot carry markup."""
    return " ".join(re.sub(r"[<>{}\[\]]", "", str(value or "")).split())[:limit]


def no_mentions(value):
    """Stop text in a pull request from notifying people."""
    return re.sub(r"(?<![\w`])@(?=[A-Za-z0-9])", "@\u200b", value)


def safe_body(value):
    """Keep Markdown formatting but no HTML, Liquid, kramdown attributes, images or odd links."""
    value = re.sub(r"!\[[^\]]*\](\([^)]*\)|\[[^\]]*\])", "", value)
    value = re.sub(r"\]\(\s*(?!https?:|mailto:|/)[^)]*\)", "]", value)
    value = re.sub(r"^ {0,3}\[[^\]]+\]:.*$", "", value, flags=re.M)
    return value.strip()[:8000].replace("<", "&lt;").replace("{", "&#123;")


def slugify(title):
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")[:60].strip("-") or "news"


def unique_slug(title):
    """Post addresses come from the slug alone, so it must differ from every earlier post's."""
    taken = {p.stem[11:] for p in (ROOT / "_posts").glob("*.*")}
    base = slug = slugify(title)
    number = 2
    while slug in taken:
        slug, number = f"{base}-{number}", number + 1
    return slug


def render_post(result, images, date):
    """Return {repository path: bytes} for the post and its images."""
    title = inline(result["title"], 100)
    slug = unique_slug(title)
    categories = [c for c in CATEGORIES if c in (result.get("categories") or [])]
    photos = [n for n in result.get("photos") or [] if type(n) is int and 0 < n <= len(images)]
    cover = photos[0] if photos else None
    alts = result.get("alt") or []

    files, pictures, header = {}, [], ""
    for number, image in enumerate(images, 1):
        path = f"{IMAGE_DIR}/{date}-{slug}-{number}.jpg"
        files[path] = image
        if number == cover:  # shown by the layout, cropped to fit: only suits photographs
            header = f"image: /{path}\n"
        else:
            alt = inline(alts[number - 1] if number <= len(alts) else "", 200)
            pictures.append(f"![{alt}]({{{{ '/{path}' | relative_url }}}})")

    front = (
        "---\n"
        "layout: post\n"
        f"title: {json.dumps(title, ensure_ascii=False)}\n"
        f"subtitle: {json.dumps(inline(result.get('subtitle'), 150), ensure_ascii=False)}\n"
        f"categories: [{', '.join(categories)}]\n"
        f"{header}"
        "---\n\n"
    )
    content = "\n\n".join([safe_body(result["body"]), *pictures]) + "\n"
    files[f"_posts/{date}-{slug}.md"] = (front + content).encode()
    return files


def redact(value):
    """Remove email addresses and phone numbers from review notes, which are public."""
    value = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[email address]", value)
    return re.sub(r"(?<!\w)\+?\(?\d(?:[ ()-]{0,2}\d){8,13}(?!\w)", "[phone number]", value)


def pull_request_text(result, date, unused):
    checks = [redact(inline(c, 300)) for c in result.get("checks") or []][:10]
    checks = [no_mentions(c) for c in checks]
    body = (
        f"Drafted by AI from an email, on {date}. Merging publishes it; closing discards it.\n"
        "To change the wording, edit the post in this pull request.\n\n"
        "- [ ] Facts, dates, times and places are right\n"
        "- [ ] No private names, addresses, phone numbers or email addresses\n"
        "- [ ] We may publish the pictures, and anyone shown (especially a child) is content\n"
    )
    if checks:
        body += "\n### Worth checking\n" + "".join(f"- {c}\n" for c in checks)
    if unused:
        body += f"\nAttachments not used: {inline(', '.join(unused), 300)}\n"
    return f"Blog: {no_mentions(inline(result['title'], 100))}", body


def draft(message):
    """Return the files and the pull request title and body, or None if there is nothing to post."""
    text, images, unused = read_draft(message)
    if not text and not images:
        return None
    result = ask_ai(message, text, images)
    if result is None:
        return None
    date = datetime.datetime.now(ZoneInfo("Europe/London")).date().isoformat()
    return render_post(result, images, date), *pull_request_text(result, date, unused)


# Publishing


def run(*command):
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        raise CommandError(f"{command[0]} failed: {result.stderr.strip()[-800:]}")
    return result.stdout.strip()


def publish(branch, files, title, body):
    """Commit the files to a new branch from HEAD and open a pull request."""
    with tempfile.TemporaryDirectory(prefix="blog-pr-") as folder:
        tree = pathlib.Path(folder, "tree")
        run("git", "worktree", "add", "-B", branch, str(tree), "HEAD")
        try:
            for name, data in files.items():
                (tree / name).parent.mkdir(parents=True, exist_ok=True)
                (tree / name).write_bytes(data)
            git = ("git", "-C", str(tree), "-c", f"user.name={BOT[0]}", "-c", f"user.email={BOT[1]}")
            run(*git, "add", "--", *files)
            run(*git, "commit", "-m", title)
        finally:
            run("git", "worktree", "remove", "--force", str(tree))
    # Forced in case an earlier run pushed the branch but could not open the pull request.
    run("git", "push", "--force", "origin", branch)
    run("gh", "pr", "create", "--base", "main", "--head", branch, "--title", title, "--body", body)


# Planning notices


def from_harrow(sender):
    domain = (sender or "").rpartition("@")[2]
    return domain == PLANNING_DOMAIN or domain.endswith("." + PLANNING_DOMAIN)


def notice_header(message):
    """planning-watch dates a notice from the lines that follow a From line naming Harrow."""
    lines = [f"Subject: {' '.join(str(message.get('Subject', '')).split())}"]
    sent = getattr(message["Date"], "datetime", None)
    if sent and from_harrow(sender_of(message)):
        sent = sent.astimezone(ZoneInfo("Europe/London")) if sent.tzinfo else sent
        lines += ["From: Harrow Planning", f"Date: {sent.day} {sent:%B %Y}"]
    return "\n".join(lines)


def notice_text(message):
    """The words of a notice, including any email attached to it."""
    plain, rich, attached, parts = [], [], [], [message]
    while parts:
        part = parts.pop(0)
        kind = part.get_content_type()
        if kind == "message/rfc822":
            inner = part.get_content()
            attached.append(f"{notice_header(inner)}\n\n{notice_text(inner)}")
        elif part.is_multipart():
            parts = part.get_payload() + parts
        elif part.get_content_disposition() != "attachment":
            if kind == "text/plain":
                plain.append(part.get_content())
            elif kind == "text/html":
                rich.append(read_html(part.get_content())[0])
    return "\n\n".join((plain or rich) + attached).replace("\xa0", " ").strip()


def planning_api(path, payload=None):
    token = os.environ.get("PLANNING_TOKEN", "").strip()
    if not token:
        raise RetryLater("the PLANNING_TOKEN secret is not set")
    command = ["gh", "api", f"repos/{PLANNING_REPO}/{path}"]
    if payload:
        command += ["--input", "-"]
    result = subprocess.run(
        command,
        input=json.dumps(payload) if payload else None,
        env={**os.environ, "GH_TOKEN": token},
        capture_output=True,
        text=True,
    )
    if result.returncode:
        status = re.search(r"HTTP \d+", result.stderr)  # the rest might quote the email
        raise RetryLater(
            f"could not write to planning-watch ({status[0] if status else 'gh failed'}); "
            "check the PLANNING_TOKEN secret"
        )
    return json.loads(result.stdout)


def pass_on(message):
    """Post the notice on planning-watch's inbox issue, where its reply workflow picks it up."""
    issues = planning_api("issues?labels=inbox&state=open")
    if not issues:
        raise RetryLater("planning-watch has no open inbox issue")
    # The header comes first, so that nothing in an email can be read as a reply command.
    body = f"{notice_header(message)}\n\n{notice_text(message)}"[:MAX_TEXT]
    planning_api(f"issues/{issues[0]['number']}/comments", {"body": no_mentions(body)})


def planning(message, sender, senders, server):
    extra = set(re.split(r"[\s,;]+", os.environ.get("PLANNING_SENDERS", "").lower())) - {""}
    allowed = from_harrow(sender) or sender in senders | extra
    if not (sender and allowed and authenticated(message, sender, server)):
        # Fails the run, so that someone hears about a notice that has gone astray.
        raise CommandError("the sender of a planning email could not be verified")
    if str(message.get("Auto-Submitted", "no")).lower().startswith("auto-replied"):
        return "Rejected", "it is an automatic reply"
    pass_on(message)
    return "Planning", "passed to planning-watch"


# The mailbox


def handle(raw, senders, server):
    """Process one email and return the mailbox folder it belongs in, and why."""
    message = email.message_from_bytes(raw, policy=policy.default)
    sender = sender_of(message)
    if PLANNING_SUBJECT.search(str(message.get("Subject", ""))):
        return planning(message, sender, senders, server)
    if sender not in senders:
        return "Rejected", "the sender is not on the list"
    if not authenticated(message, sender, server):
        return "Rejected", "the sender's address could not be verified"
    if str(message.get("Auto-Submitted", "no")).lower() != "no":
        return "Rejected", "it is an automatic reply"

    key = str(message.get("Message-ID") or "").encode() or raw
    branch = f"blog/email-{hashlib.sha256(key).hexdigest()[:12]}"
    if run("gh", "pr", "list", "--head", branch, "--state", "all", "--json", "number") != "[]":
        return "Processed", "it already has a pull request"

    post = draft(message)
    if post is None:
        return "Rejected", NOTHING
    publish(branch, *post)
    return "Processed", OPENED


def connect():
    mailbox = imaplib.IMAP4_SSL(os.environ.get("BLOG_IMAP_HOST") or "imap.gmail.com")
    # Google shows app passwords in groups of four; the spaces are not part of the password.
    password = "".join(os.environ["BLOG_MAILBOX_PASSWORD"].split())
    mailbox.login(os.environ["BLOG_MAILBOX_USER"].strip(), password)
    mailbox.select("INBOX")
    return mailbox


def waiting(mailbox):
    status, data = mailbox.uid("SEARCH", None, "ALL")
    if status != "OK":
        raise CommandError("the mailbox search failed")
    return data[0].split()


def collect(mailbox):
    """Process the inbox and return how many emails failed."""
    senders = set(re.split(r"[\s,;]+", os.environ.get("BLOG_SENDERS", "").lower())) - {""}
    server = os.environ.get("BLOG_AUTH_SERVER") or "mx.google.com"
    if not senders:
        raise CommandError("BLOG_SENDERS is empty")
    for folder in ("Processed", "Rejected", "Failed", "Planning"):
        mailbox.create(folder)  # answers NO if it already exists

    drafts, failed = 0, 0
    for number, uid in enumerate(waiting(mailbox), 1):
        if drafts >= MAX_DRAFTS:
            print("The remaining emails will be collected next time.")
            break
        try:
            status, data = mailbox.uid("FETCH", uid, "(BODY.PEEK[])")
            if status != "OK":
                raise CommandError("could not fetch the email")
            folder, reason = handle(data[0][1], senders, server)
        except RetryLater as error:
            failed += 1
            print(f"Email {number}: left in the inbox to try again: {error}", flush=True)
            continue
        except CommandError as error:
            folder, reason = "Failed", str(error)
        except Exception as error:  # the message may quote the email, so log only its type
            folder, reason = "Failed", type(error).__name__
        drafts += folder == "Failed" or reason in (OPENED, NOTHING)
        failed += folder == "Failed"
        print(f"Email {number}: {folder.lower()}: {reason}", flush=True)
        # Moved whatever the outcome, so that a broken email is not retried (and charged) for ever.
        if mailbox.uid("MOVE", uid, folder)[0] != "OK":
            raise CommandError(f"could not move an email to {folder}")
    return failed


def preview(path, output):
    """Draft a post from a saved .eml file, without the mailbox or GitHub."""
    post = draft(email.message_from_bytes(pathlib.Path(path).read_bytes(), policy=policy.default))
    if post is None:
        print("Nothing to publish.")
        return
    files, title, body = post
    for name, data in files.items():
        target = pathlib.Path(output, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print(target)
    print(title, body, sep="\n\n")


def main():
    parser = argparse.ArgumentParser(description="Turn emails into blog pull requests.")
    parser.add_argument("--check", action="store_true", help="only report whether mail is waiting")
    parser.add_argument("--preview", metavar="EML", help="draft from a saved email")
    parser.add_argument("--output", default="_preview", help="folder for --preview")
    args = parser.parse_args()

    if args.preview:
        preview(args.preview, args.output)
        return 0
    if not (os.environ.get("BLOG_MAILBOX_USER") and os.environ.get("BLOG_MAILBOX_PASSWORD")):
        print("The blog mailbox is not set up; nothing to do.")
        return 0
    with connect() as mailbox:
        if args.check:
            pending = "true" if waiting(mailbox) else "false"
            print(f"Mail waiting: {pending}")
            if "GITHUB_OUTPUT" in os.environ:
                with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                    out.write(f"pending={pending}\n")
            return 0
        return 1 if collect(mailbox) else 0


if __name__ == "__main__":
    sys.exit(main())
