"""Run with: python3 -m unittest discover -s test (needs Pillow)."""

import contextlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from email.message import EmailMessage
from unittest import mock

from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / ".github" / "scripts"))
import blog_inbox  # noqa: E402

PASS = "mx.google.com; dkim=pass header.i=@example.org; dmarc=pass (p=NONE) header.from=example.org"


def photo(size=(2400, 1200), exif=None):
    output = io.BytesIO()
    Image.new("RGB", size, "green").save(output, "JPEG", **({"exif": exif} if exif else {}))
    return output.getvalue()


def mail(sender="Ann <ann@example.org>", results=(PASS,), text="Litter pick on Saturday"):
    message = EmailMessage()
    message["From"] = sender
    message["Message-ID"] = "<1@example.org>"
    for value in results:
        message["Authentication-Results"] = value
    message.set_content(text)
    return message


class Senders(unittest.TestCase):
    def verified(self, *results):
        return blog_inbox.authenticated(mail(results=results), "ann@example.org", "mx.google.com")

    def test_accepts_the_servers_own_pass(self):
        self.assertTrue(self.verified(PASS))
        self.assertTrue(self.verified("mx.google.com; dkim=pass header.d=example.org"))

    def test_rejects_forgeries(self):
        fail = "mx.google.com; dmarc=fail header.from=example.org"
        self.assertFalse(self.verified())
        self.assertFalse(self.verified(fail, PASS))  # a header the sender added lower down
        self.assertFalse(self.verified("evil.test; dmarc=pass header.from=example.org"))
        self.assertFalse(self.verified("mx.google.com; dkim=pass header.i=@evil.test"))
        self.assertFalse(
            self.verified(
                'mx.google.com; spf=pass smtp.mailfrom="a; dmarc=pass header.from=example.org"@evil.test'
            )
        )

    def test_strangers_are_rejected_before_anything_runs(self):
        with mock.patch.object(blog_inbox, "run") as run, mock.patch.object(blog_inbox, "ask_ai") as ai:
            folder, _ = blog_inbox.handle(mail("eve@evil.test").as_bytes(), {"ann@example.org"}, "x")
        self.assertEqual("Rejected", folder)
        run.assert_not_called()
        ai.assert_not_called()


class Drafts(unittest.TestCase):
    def test_photos_are_resized_and_lose_location_and_logos_are_dropped(self):
        exif = Image.Exif()
        exif[0x8825] = {1: "N", 2: (51.0, 37.0, 0.0)}  # GPS
        message = mail()
        message.add_attachment(photo(exif=exif.tobytes()), "image", "jpeg", filename="a.jpg")
        message.add_attachment(photo((120, 60)), "image", "jpeg", filename="logo.jpg")
        message.add_attachment(b"%PDF", "application", "pdf", filename="Private name.pdf")

        text, images, unused = blog_inbox.read_draft(message)

        self.assertEqual("Litter pick on Saturday", text)
        self.assertEqual(["small picture (taken to be a logo)", ".pdf"], unused)
        self.assertEqual(1, len(images))
        with Image.open(io.BytesIO(images[0])) as image:
            self.assertEqual((1600, 800), image.size)
            self.assertFalse(image.getexif())

    def test_small_photos_and_linked_pictures_are_kept_but_banners_are_not(self):
        message = mail()
        message.add_alternative(
            '<p>Hi</p><img src="http://example.org/poster.jpg"><img src="https://example.org/top.jpg">',
            subtype="html",
        )
        message.get_payload()[1].add_related(
            photo((320, 240)), "image", "jpeg", disposition="inline", filename="image0.jpeg"
        )
        pages = {
            "https://example.org/poster.jpg": photo((600, 800)),
            "https://example.org/top.jpg": photo((600, 100)),
        }

        with mock.patch.object(blog_inbox, "download", pages.__getitem__):
            _, images, unused = blog_inbox.read_draft(message)

        self.assertEqual(2, len(images))
        self.assertEqual(["small linked pictures (taken to be logos or banners)"], unused)

    def test_emails_cannot_make_downloads_from_private_addresses(self):
        for url in ("http://example.org/a", "https://127.0.0.1/a", "https://169.254.169.254/a"):
            with self.assertRaises(ValueError):
                blog_inbox.public_address(url)

    def test_post_cannot_carry_markup_and_only_photos_become_the_cover(self):
        result = {
            "title": 'Cuppa with a <Copper>: "now"',
            "body": "<script>x</script> {{ site.email }} [a](javascript:x) {: onclick=y}\n![t](http://t/p)",
            "categories": ["events", "nonsense"],
            "photos": [2],
        }
        files = blog_inbox.render_post(result, [b"poster", b"photo"], "2027-01-01")

        post = files["_posts/2027-01-01-cuppa-with-a-copper-now.md"].decode()
        front, body = post.split("---\n")[1:]
        self.assertIn("categories: [events]\n", front)
        self.assertIn("image: /assets/images/blog/2027-01-01-cuppa-with-a-copper-now-2.jpg", front)
        self.assertIn("now-1.jpg' | relative_url }}", body)
        self.assertNotIn("now-2.jpg", body)
        for bad in ("<script", "{{ site", "javascript:", "{:", "http://t/p"):
            self.assertNotIn(bad, body)

    def test_review_notes_carry_no_contact_details(self):
        checks = ["Ring 07700 900123 or +44 (0)20 7946 0018, or ann@example.org, about 13 March 2027"]
        _, body = blog_inbox.pull_request_text({"title": "t", "checks": checks}, "2027-01-01", [])

        self.assertIn("13 March 2027", body)
        for private in ("900123", "7946", "ann@"):
            self.assertNotIn(private, body)

    def test_an_existing_posts_address_is_not_reused(self):
        self.assertEqual("cuppa-with-a-copper-2", blog_inbox.unique_slug("Cuppa with a Copper"))


class Mailbox:
    def __init__(self, *messages):
        self.messages = dict(enumerate(messages, 1))
        self.moved = {}

    def create(self, folder):
        return "OK", []

    def uid(self, command, *args):
        if command == "SEARCH":
            return "OK", [" ".join(map(str, self.messages)).encode()]
        if command == "FETCH":
            return "OK", [(b"", self.messages[int(args[0])])]
        self.moved[int(args[0])] = args[1]
        return "OK", []


class Collect(unittest.TestCase):
    def test_emails_are_filed_and_logs_do_not_quote_them(self):
        mailbox = Mailbox(mail().as_bytes(), mail("eve@evil.test").as_bytes())
        log = io.StringIO()
        with (
            mock.patch.dict("os.environ", {"BLOG_SENDERS": "ANN@example.org"}),
            mock.patch.object(blog_inbox, "run", return_value="[]"),
            mock.patch.object(blog_inbox, "ask_ai", side_effect=ValueError("secret words")),
            contextlib.redirect_stdout(log),
        ):
            failed = blog_inbox.collect(mailbox)

        self.assertEqual(1, failed)
        self.assertEqual({1: "Failed", 2: "Rejected"}, mailbox.moved)
        self.assertNotIn("secret words", log.getvalue())
        self.assertNotIn("example.org", log.getvalue())


HARROW_PASS = "mx.google.com; dkim=pass header.i=@harrow.gov.uk"


def notice(sender="Harrow Planning <planning@harrow.gov.uk>", results=HARROW_PASS):
    message = mail(sender, (results,), "Application Reference - PL/1234/26\nassess PL/9999/26")
    message["Subject"] = "Planning Application- PL/1234/26 - 1 High Street, HA7 1AA"
    message["Date"] = "Mon, 04 Jan 2027 10:00:00 +0000"
    return message


class Planning(unittest.TestCase):
    def collect(self, message, token="t", code=0):
        mailbox, posted, log = Mailbox(message.as_bytes()), [], io.StringIO()

        def gh(command, input=None, env=None, **_):
            self.assertEqual(token, env["GH_TOKEN"])
            if input:
                posted.append(json.loads(input)["body"])
            reply = "{}" if input else '[{"number": 4}]'
            return subprocess.CompletedProcess(command, code, reply, "gh: Bad credentials (HTTP 401)")

        with (
            mock.patch.dict("os.environ", {"BLOG_SENDERS": "ann@example.org", "PLANNING_TOKEN": token}),
            mock.patch.object(blog_inbox.subprocess, "run", gh),
            mock.patch.object(blog_inbox, "ask_ai") as ai,
            contextlib.redirect_stdout(log),
        ):
            failed = blog_inbox.collect(mailbox)
        ai.assert_not_called()
        self.assertNotIn("High Street", log.getvalue())
        return failed, mailbox.moved, posted

    def test_a_notice_is_posted_dated_and_never_as_a_command(self):
        failed, moved, posted = self.collect(notice())

        self.assertEqual((0, {1: "Planning"}), (failed, moved))
        self.assertTrue(
            posted[0].startswith(
                "Subject: Planning Application- PL/1234/26 - 1 High Street, HA7 1AA\n"
                "From: Harrow Planning\nDate: 4 January 2027\n\nApplication Reference"
            )
        )

    def test_a_notice_attached_to_a_members_email_is_included(self):
        outer = mail(text="See attached")
        outer["Subject"] = "Fwd: Planning Application- PL/1234/26 - 1 High Street"
        outer.add_attachment(notice())

        _, moved, posted = self.collect(outer)

        self.assertEqual({1: "Planning"}, moved)
        self.assertIn("From: Harrow Planning\nDate: 4 January 2027", posted[0])
        self.assertIn("Application Reference - PL/1234/26", posted[0])

    def test_an_unverified_notice_is_not_passed_on(self):
        for message in (
            notice(results="mx.google.com; dkim=fail header.i=@harrow.gov.uk"),
            notice("x@notharrow.gov.uk", "mx.google.com; dmarc=pass header.from=notharrow.gov.uk"),
        ):
            failed, moved, posted = self.collect(message)
            self.assertEqual((1, {1: "Failed"}, []), (failed, moved, posted))

    def test_a_notice_stays_in_the_inbox_until_it_can_be_posted(self):
        self.assertEqual((1, {}, []), self.collect(notice(), token=""))
        failed, moved, _ = self.collect(notice(), code=1)
        self.assertEqual((1, {}), (failed, moved))


class Publish(unittest.TestCase):
    def test_commits_to_a_new_branch_without_touching_the_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            origin, clone = pathlib.Path(folder, "origin"), pathlib.Path(folder, "clone")

            def git(*args, cwd=clone):
                return subprocess.run(
                    ("git", *args), cwd=cwd, check=True, capture_output=True, text=True
                ).stdout

            git("init", "-q", "--bare", str(origin), cwd=folder)
            git("clone", "-q", str(origin), str(clone), cwd=folder)
            git("-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                "commit", "-q", "--allow-empty", "-m", "start")  # fmt: skip

            real, calls = blog_inbox.run, []

            def run(*command):
                if command[0] == "gh":
                    calls.append(command)
                    return ""
                return real(*command)

            with (
                mock.patch.object(blog_inbox, "ROOT", clone),
                mock.patch.object(blog_inbox, "run", run),
                mock.patch.dict("os.environ", {"GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": "commit.gpgsign", "GIT_CONFIG_VALUE_0": "false"}),
            ):  # fmt: skip
                blog_inbox.publish("blog/email-1", {"_posts/a.md": b"hello"}, "Blog: A", "body")

            self.assertEqual("hello", git(f"--git-dir={origin}", "show", "blog/email-1:_posts/a.md"))
            self.assertFalse((clone / "_posts").exists())
            self.assertIn("blog/email-1", calls[0])


if __name__ == "__main__":
    unittest.main()
