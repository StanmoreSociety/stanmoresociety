(function () {
  "use strict";

  function londonDate(now) {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/London", year: "numeric", month: "numeric", day: "numeric"
    }).formatToParts(now);
    const value = (type) => Number(parts.find((part) => part.type === type).value);
    return { year: value("year"), month: value("month"), day: value("day") };
  }

  function matches(flag, date) {
    const { year, month, day } = date;
    if (Number(flag.month) !== month || (flag.year && Number(flag.year) !== year)) return false;
    const weekday = new Date(Date.UTC(year, month - 1, day)).getUTCDay();
    switch (flag.rule || "fixed") {
      case "fixed": return Number(flag.day) === day;
      case "fourth-friday": return weekday === 5 && day >= 22 && day <= 28;
      case "last-sunday": return weekday === 0 && day + 7 > new Date(Date.UTC(year, month, 0)).getUTCDate();
      case "first-monday": return weekday === 1 && day <= 7;
      case "tynwald": {
        const fifth = new Date(Date.UTC(year, month - 1, 5)).getUTCDay();
        return day === (fifth === 6 ? 7 : fifth === 0 ? 6 : 5);
      }
      default: throw new Error("Unknown flag-day rule: " + flag.rule);
    }
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { londonDate, matches };
  if (typeof document === "undefined") return;

  const section = document.getElementById("flag-days");
  const cards = section.querySelector(".flag-cards");
  const error = section.querySelector(".flag-error");
  const templates = Array.from(document.querySelectorAll("template.flag-day"));
  const defaultFlag = document.getElementById("default-flag");
  let shownDate = "";

  function update() {
    try {
      const date = londonDate(new Date());
      const key = `${date.year}-${date.month}-${date.day}`;
      if (key === shownDate) return;
      const selected = templates.filter((template) => matches(template.dataset, date));
      if (selected.length === 0) selected.push(defaultFlag);
      const content = document.createDocumentFragment();
      selected.forEach((template) => {
        const card = template.content.cloneNode(true);
        const image = card.querySelector("img");
        image.src = image.dataset.src;
        content.append(card);
      });
      cards.replaceChildren(content);
      section.hidden = false;
      error.hidden = true;
      shownDate = key;
    } catch (problem) {
      console.error("Could not display flag days:", problem);
      cards.replaceChildren();
      section.hidden = false;
      error.hidden = false;
      shownDate = "";
    }
  }

  update();
  setTimeout(() => {
    update();
    setInterval(update, 60000);
  }, 60000 - Date.now() % 60000);
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) update();
  });
}());
