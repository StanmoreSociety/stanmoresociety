# The Stanmore Society website

A Jekyll reconstruction of the existing website. A separate GitHub Pages deployment does not change the current website.

## Preview locally

Install Ruby 3.2 or newer and Bundler, then run:

```sh
bundle config set --local path vendor/bundle
bundle install
bundle exec jekyll serve
```

Open the address printed by Jekyll (normally <http://127.0.0.1:4000/>). Stop the preview with Ctrl+C. To check a GitHub project-site path, use `bundle exec jekyll serve --baseurl /repository-name`.

## Editing

- The homepage and other pages are the HTML files at the root; layouts and shared cards are in `_layouts` and `_includes`.
- The committee is maintained in `_data/team.yml`.
- The flags shown on the Flags & Plaques page are maintained in `_data/flag_days.yml`. Fixed dates use `month` and `day`; `year` restricts an entry to one year. The supported recurring `rule` values are `fourth-friday`, `last-sunday`, `first-monday`, and `tynwald`. The page uses the current date in London and shows all matching entries, or the Union flag when none match; it is not a confirmed flying schedule.
- Add annually announced dates as separate entries with `year`, `month` and `day`, once the flag and date are known. Check Virgin Islands Day each year: its observed public holiday may be moved and is entered individually (sources: [Office Holidays](https://www.officeholidays.com/holidays/british-virgin-islands/territory-day), [timeanddate](https://www.timeanddate.com/holidays/british-virgin-islands/virgin-islands-day)). Do not add an occasion until its flag is identified.
- Flag illustrations are from Wikimedia Commons. Each entry's `file` names its source page; retain `author`, `licence` and `licence_url` where required. `image` names an unchanged local SVG in `assets/images/flags/`; `remote` is a path on Wikimedia's image server. Remote images contact Wikimedia when displayed and depend on its availability. Check rights and attribution when adding or replacing images.
- Newsletter PDFs are stored in `assets/documents/` and listed in `newsletters.html`.
- News items are in `_posts`, with their publication dates, categories and original `/blog/...` paths. Add a dated Markdown or HTML file to publish a new item in a future build.
- Photographs and other site assets are in `assets/`; the CSS is in `assets/css/style.css`.
- Cards share six pastel tints, defined at the top of the CSS: `--leaf`, `--sky`, `--stone`, `--heather`, `--brick` and `--straw`. Grids cycle through them in that order; councillors are all `--brick`.
- The Green Belt and vandalism prevention card photographs are temporary images in `assets/images/green-spaces/`; replace the image paths in `planning.html` when local photographs are available.
- Source Sans 3 and Source Serif 4 are hosted locally in `assets/fonts/`, alongside their Open Font License notices.
- Site details and an optional GitHub Pages `baseurl` are in `_config.yml`.
- Search engines and link previews: give each page a one-sentence `description` in its front matter (posts use their first paragraph). `jekyll-seo-tag` writes titles and canonical addresses, and `jekyll-sitemap` creates `sitemap.xml` and `robots.txt`. The publish workflow takes the site address from the Pages settings, so run it again after changing the domain. The favicon is the acorn (`favicon.ico`, `assets/images/icon-192.png` and `apple-touch-icon.png`), and `assets/images/share.jpg` is the default sharing picture.

The site is a reconstruction, not an export of the original Strikingly design or editor. Check content, image rights, links, presentation and accessibility before making it live.

Google maps use external services. Their availability and privacy practices are outside this repository; they are not included in the static site. The original flags page also embeds a separate flag display and the Stanmore Tourist Board website; those embeds are not copied (the Tourist Board remains linked). The original events page did not expose a standalone event list, so this site lists articles categorised as events.

Changes pushed to `main` are automatically built and published to GitHub Pages by `.github/workflows/pages.yml`. Changes on other branches must first be merged into `main` to appear on the published site. No custom domain is configured; DNS changes and replacing the existing website require a separate decision.

The flag calendar checks can be run with `node --test test/flag-days.test.js`.

## Planning applications table

The first section of the Planning page is built from `_data/planning.json`. Every day `.github/workflows/planning-table.yml` reads the private [planning-watch](https://github.com/StanmoreSociety/planning-watch) repository and, if the table has changed, opens (or updates) a pull request from `planning/table`. Merging it publishes the table.

It lists the applications recorded in planning-watch that are valid, undecided and still open for comment, whether or not they have been assessed. Certificates of lawful development and prior approval applications are left out. Only the reference, Harrow link, address, one-sentence summary of the work, status and comment date are copied, never stances or drafts. Do not edit the data file by hand. The page attributes the data to PlanNexus.io: keep that line.

To set up, give the `PLANNING_TOKEN` token (below) **Contents: read-only** on `planning-watch` as well. The workflow uses that secret from the `blog-inbox` environment.

## Blog by email

Committee members can email a rough draft, a photo or a poster to the blog mailbox. Every so often, `.github/workflows/blog-inbox.yml` collects new mail, has Copilot write a short post and opens a pull request. Merging it publishes the post; closing it discards it.

**Sending:** write the gist in the subject and body, and attach any pictures (JPEG, PNG or iPhone HEIC) or a Word document. Pictures that an email only links to, as forwarded newsletters often do, are downloaded. PDFs, pictures inside Word documents and links you have to click are not used. Very small pictures and linked banners are taken to be decoration, so send photos at medium size or larger. For a coming event, include the date, which goes in the post's title. Check that the pull request includes the right pictures, and that we may publish them.

**Before you send:** the repository is public, so the draft and pictures can be seen in the pull request before approval, and may remain available after it is closed. Do not send anything confidential. Apart from Harrow's planning emails (below), use the mailbox only for blog drafts.

**The mailbox:** handled emails are moved to `Processed`, `Rejected` (unlisted or unverifiable sender, automatic reply, or nothing to publish), `Failed` or `Planning`. Move an email back to the inbox to try it again. The reason appears in the workflow run log. Check Gmail's Spam folder if nothing happens.

### Planning emails

An email whose subject contains `Planning Application- PL/1234/26` is never drafted as a post. Its text is added to the *Harrow inbox* issue in the private [planning-watch](https://github.com/StanmoreSociety/planning-watch) repository, which takes it from there, and the email moves to `Planning`. Attachments are not passed on.

It may be redirected or sent by Harrow (`harrow.gov.uk`), or forwarded by anyone in `BLOG_SENDERS` or `PLANNING_SENDERS`. If the sender cannot be verified, it moves to `Failed` and the run fails. If planning-watch cannot be reached, it stays in the inbox, each run fails and it is tried again.

### Setting up

1. For the Gmail mailbox, turn on 2-Step Verification and create an [app password](https://myaccount.google.com/apppasswords).
2. In the repository's **Settings → Environments**, create `blog-inbox`, limit its deployment branches to `main`, and add these secrets:
   - `BLOG_MAILBOX_USER`: the mailbox address.
   - `BLOG_MAILBOX_PASSWORD`: the app password.
   - `BLOG_SENDERS`: the addresses allowed to send drafts, separated by commas or new lines.
   - `COPILOT_TOKEN`: a fine-grained personal access token with the "Copilot Requests" permission, which bills that person's Copilot seat. Without it the workflow's own token is used, which works only if the organisation's Copilot policy and billing allow it.
   - `PLANNING_TOKEN`: a fine-grained personal access token owned by the `StanmoreSociety` organisation, limited to the `planning-watch` repository with **Issues: read and write**. It must belong to someone listed under `notify` in planning-watch, or the comments are ignored.
   - `PLANNING_SENDERS` (optional): people who may forward planning emails but not blog drafts.
3. In **Settings → Actions → General**, tick **Allow GitHub Actions to create and approve pull requests** (the organisation may have to allow it first). Approval by a code owner is still required to merge.

Until the mailbox secrets exist, the workflow does nothing. GitHub pauses scheduled workflows in a public repository after 60 days without activity; re-enable it from the **Actions** tab. To run it at once, use **Run workflow** there.

### Prompt collection

The workflow is scheduled every half hour, but GitHub often runs it hours late or skips runs. To collect mail within about 15 minutes, set up `.github/scripts/mail_trigger.gs` once:

1. Signed in to GitHub, create a [fine-grained personal access token](https://github.com/settings/personal-access-tokens/new): resource owner `StanmoreSociety`, only the `stanmoresociety` repository, permission **Actions: read and write**. GitHub emails you before it expires.
2. Signed in to Google as the blog mailbox, create a project at [script.google.com](https://script.google.com) and replace the contents of `Code.gs` with the script.
3. In **Project Settings → Script properties**, add `GITHUB_TOKEN` with the token as its value. Do not put the token in the code.
4. In the editor, choose `setUp` and press **Run**, then allow access to the mail and to GitHub. Google warns that the app is unverified because it is your own script: choose **Advanced** to continue.

`setUp` starts one workflow run straight away, so check that it appears in the **Actions** tab. From then on, the script looks at the inbox every 15 minutes and starts the workflow only if mail is there. When the token expires, replace the script property. To stop it, delete the trigger under **Triggers** in Apps Script.

### Testing

```sh
pip install pillow==13.0.0 pillow-heif==1.9.0
python3 -m unittest discover -s test
python3 .github/scripts/blog_inbox.py --preview draft.eml   # needs Copilot CLI; writes to _preview/
```
