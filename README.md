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
- Newsletter PDFs are stored in `assets/documents/` and listed in `newsletters.html`.
- News items are in `_posts`, with their publication dates, categories and original `/blog/...` paths. Add a dated Markdown or HTML file to publish a new item in a future build.
- Photographs and other site assets are in `assets/`; the CSS is in `assets/css/style.css`.
- Source Sans 3 and Source Serif 4 are hosted locally in `assets/fonts/`, alongside their Open Font License notices.
- Site details and an optional GitHub Pages `baseurl` are in `_config.yml`.

The site is a reconstruction, not an export of the original Strikingly design or editor. Check content, image rights, links, presentation and accessibility before making it live.

The embedded planning blog and Google maps use external services. Their availability and privacy practices are outside this repository; they are not included in the static site. The original flags page also embeds a separate flag display and the Stanmore Tourist Board website; those embeds are not copied (the Tourist Board remains linked). The original events page did not expose a standalone event list, so this site lists articles categorised as events.

Changes pushed to `main` are automatically built and published to GitHub Pages by `.github/workflows/pages.yml`. Changes on other branches must first be merged into `main` to appear on the published site. No custom domain is configured; DNS changes and replacing the existing website require a separate decision.
