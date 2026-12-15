// Loaded synchronously in <head> so the saved theme is applied before the first paint.
(function () {
  try {
    var saved = localStorage.getItem("clubhub.theme");
    var dark = saved ? saved === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  } catch (e) {
    document.documentElement.dataset.theme = "light";
  }
})();
