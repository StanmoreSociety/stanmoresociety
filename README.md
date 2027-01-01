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
- The four green-space card photographs are temporary images in `assets/images/green-spaces/`; replace the image paths in `planning.html` when local photographs are available.
- Source Sans 3 and Source Serif 4 are hosted locally in `assets/fonts/`, alongside their Open Font License notices.
- Site details and an optional GitHub Pages `baseurl` are in `_config.yml`.

The site is a reconstruction, not an export of the original Strikingly design or editor. Check content, image rights, links, presentation and accessibility before making it live.

The embedded planning blog and Google maps use external services. Their availability and privacy practices are outside this repository; they are not included in the static site. The original flags page also embeds a separate flag display and the Stanmore Tourist Board website; those embeds are not copied (the Tourist Board remains linked). The original events page did not expose a standalone event list, so this site lists articles categorised as events.

Changes pushed to `main` are automatically built and published to GitHub Pages by `.github/workflows/pages.yml`. Changes on other branches must first be merged into `main` to appear on the published site. No custom domain is configured; DNS changes and replacing the existing website require a separate decision.

The flag calendar checks can be run with `node --test test/flag-days.test.js`.
