(() => {
  let setting;
  try { setting = localStorage.getItem("fireblocks-zh:theme"); } catch {}
  document.documentElement.dataset.theme = setting === "light" || setting === "dark"
    ? setting
    : (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
})();
