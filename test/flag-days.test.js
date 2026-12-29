const { test } = require("node:test");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { existsSync, readFileSync } = require("node:fs");
const vm = require("node:vm");
const { londonDate, matches } = require("../assets/js/flag-days.js");

const flags = JSON.parse(execFileSync("ruby", [
  "-rjson", "-ryaml", "-e", 'puts JSON.generate(YAML.safe_load_file("_data/flag_days.yml"))'
], { encoding: "utf8" }));
const on = (year, month, day) => flags.filter((flag) => matches(flag, { year, month, day })).map((flag) => flag.name);

test("fixed dates, shared dates and off-days", () => {
  assert.deepEqual(on(2027, 5, 16), ["Middlesex"]);
  assert.deepEqual(on(2027, 6, 1), ["Dorset", "Pembrokeshire"]);
  assert.deepEqual(on(2027, 6, 21), ["Shetland", "Suffolk"]);
  assert.deepEqual(on(2027, 11, 28), ["Bedfordshire", "Caernarfonshire"]);
  assert.deepEqual(on(2027, 1, 1), []);
});

test("fourth Friday and last Sunday change with the year", () => {
  assert(on(2026, 5, 22).includes("Bermuda"));
  assert(on(2027, 5, 28).includes("Bermuda"));
  assert(!on(2027, 5, 22).includes("Bermuda"));
  assert(on(2026, 5, 31).includes("Northumberland"));
  assert(on(2027, 5, 30).includes("Northumberland"));
});

test("July observances follow their applicable dates", () => {
  assert.deepEqual(on(2026, 7, 6), ["British Virgin Islands", "Cayman Islands", "Isle of Man"]);
  assert.deepEqual(on(2027, 7, 5), ["British Virgin Islands", "Cayman Islands", "Isle of Man"]);
  assert(on(2025, 7, 7).includes("Isle of Man"));
  assert(on(2024, 7, 5).includes("Isle of Man"));
  assert(!on(2025, 7, 5).includes("Isle of Man"));
  assert(!on(2028, 7, 3).includes("British Virgin Islands"));
});

test("London date respects midnight and daylight saving", () => {
  assert.deepEqual(londonDate(new Date("2026-06-01T22:59:00Z")), { year: 2026, month: 6, day: 1 });
  assert.deepEqual(londonDate(new Date("2026-06-01T23:00:00Z")), { year: 2026, month: 6, day: 2 });
  assert.deepEqual(londonDate(new Date("2026-11-28T00:00:00Z")), { year: 2026, month: 11, day: 28 });
});

test("all entries have an image source and required attribution", () => {
  for (const flag of flags) {
    assert(flag.name && flag.note && flag.file);
    assert.notEqual(Boolean(flag.image), Boolean(flag.remote));
    if (flag.image) assert(existsSync(`assets/images/flags/${flag.image}`), flag.name);
    if (flag.remote) assert.match(flag.remote, /^[a-f0-9]\/[a-f0-9]{2}\/.+\.svg$/);
    if (flag.licence) assert(flag.author && flag.licence_url);
    if (flag.rule) matches(flag, { year: 2027, month: flag.month, day: 1 });
  }
});

test("the Union flag appears only when no scheduled flag matches, including after a date change", () => {
  let now = "2027-01-01T12:00:00Z";
  let refresh;
  const cards = { displayed: [], replaceChildren(fragment) { this.displayed = fragment ? fragment.items : []; } };
  const error = { hidden: true };
  const section = {
    hidden: true,
    querySelector(selector) { return selector === ".flag-cards" ? cards : error; }
  };
  const template = (name, dataset) => ({
    dataset,
    content: {
      cloneNode() {
        const image = { dataset: { src: `${name}.svg` } };
        return { name, image, querySelector() { return image; } };
      }
    }
  });
  const fallback = template("Union flag", {});
  const scheduled = [
    template("Dorset", { month: "6", day: "1" }),
    template("Pembrokeshire", { month: "6", day: "1" })
  ];
  const document = {
    hidden: false,
    getElementById(id) { return id === "flag-days" ? section : fallback; },
    querySelectorAll() { return scheduled; },
    createDocumentFragment() { return { items: [], append(item) { this.items.push(item); } }; },
    addEventListener(name, callback) { if (name === "visibilitychange") refresh = callback; }
  };
  class Clock extends Date {
    constructor(...args) { super(...(args.length ? args : [now])); }
  }
  vm.runInNewContext(readFileSync("assets/js/flag-days.js", "utf8"), {
    document, Date: Clock, Intl, console, setTimeout() {}, setInterval() {}
  });
  const names = () => cards.displayed.map((card) => card.name);
  assert.deepEqual(names(), ["Union flag"]);
  assert.equal(cards.displayed[0].image.src, "Union flag.svg");
  assert.equal(section.hidden, false);

  now = "2027-06-01T12:00:00Z";
  refresh();
  assert.deepEqual(names(), ["Dorset", "Pembrokeshire"]);

  now = "2027-06-02T12:00:00Z";
  refresh();
  assert.deepEqual(names(), ["Union flag"]);
});
