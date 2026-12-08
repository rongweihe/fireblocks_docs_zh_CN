(() => {
  const root = document.documentElement;
  const base = new URL(root.dataset.root, location.href);
  const dialog = document.querySelector(".search-dialog");
  const input = document.querySelector("#query");
  const results = dialog.querySelector(".results");
  const status = dialog.querySelector(".search-status");
  const menu = document.querySelector(".menu");
  const tree = document.querySelector(".tree");
  const isMobile = matchMedia("(max-width: 63.99rem)");
  let entries;
  let loading;
  let opener;

  function setMenu(open) {
    document.body.classList.toggle("menu-open", open);
    menu.setAttribute("aria-expanded", String(open));
    menu.setAttribute("aria-label", open ? "关闭目录" : "打开目录");
    if (open) tree.querySelector("[aria-current=page]")?.focus({preventScroll: true});
  }
  menu.addEventListener("click", () => setMenu(!document.body.classList.contains("menu-open")));
  document.addEventListener("click", event => {
    if (document.body.classList.contains("menu-open") && !event.target.closest(".sidebar, .mobile-head")) setMenu(false);
  });
  isMobile.addEventListener("change", () => setMenu(false));
  const active = tree.querySelector("[aria-current=page]");
  if (active) {
    const bounds = tree.getBoundingClientRect();
    const item = active.getBoundingClientRect();
    if (item.bottom > bounds.bottom || item.top < bounds.top) tree.scrollTop += item.top - bounds.top - 70;
  }

  const systemTheme = matchMedia("(prefers-color-scheme: dark)");
  let mode = "system";
  try { mode = localStorage.getItem("fireblocks-zh:theme") || "system"; } catch {}
  const applyTheme = () => {
    root.dataset.theme = mode === "system" ? (systemTheme.matches ? "dark" : "light") : mode;
    for (const button of document.querySelectorAll("[data-mode]")) {
      button.setAttribute("aria-pressed", String(button.dataset.mode === mode));
    }
  };
  function selectMode(value) {
    mode = value;
    try { localStorage.setItem("fireblocks-zh:theme", value); } catch {}
    applyTheme();
  }
  for (const button of document.querySelectorAll("[data-mode]")) {
    button.addEventListener("click", () => selectMode(button.dataset.mode));
  }
  document.querySelector(".theme").addEventListener("click", () => selectMode(root.dataset.theme === "light" ? "dark" : "light"));
  systemTheme.addEventListener("change", applyTheme);
  applyTheme();
  const banner = document.querySelector(".agent-banner");
  if (banner) {
    try { banner.hidden = localStorage.getItem("fireblocks-zh:hide-prompt") === "1"; } catch {}
    banner.querySelector(".dismiss-banner").addEventListener("click", () => {
      banner.hidden = true;
      try { localStorage.setItem("fireblocks-zh:hide-prompt", "1"); } catch {}
    });
    const promptButton = banner.querySelector("#copy-prompt");
    promptButton.addEventListener("click", async () => {
      const prompt = "请将 Fireblocks 文档 MCP（https://developers.fireblocks.com/mcp）连接到当前编程助手，并参考 https://developers.fireblocks.com/docs/quickstart 指导我完成沙盒接入。";
      try {
        await navigator.clipboard.writeText(prompt);
        promptButton.textContent = "已复制";
        setTimeout(() => { promptButton.textContent = "复制接入提示词"; }, 2500);
      } catch {
        const paragraph = document.createElement("p");
        paragraph.textContent = prompt;
        promptButton.replaceWith(paragraph);
      }
    });
  }

  function showMatches() {
    if (!entries) return;
    const words = input.value.toLocaleLowerCase().trim().split(/\s+/u).filter(Boolean);
    const ranked = [];
    for (const doc of entries) {
      if (!words.length) {
        if (ranked.length < 7) ranked.push({score: 0, doc});
        continue;
      }
      let score = 0;
      for (const word of words) {
        const title = doc.t.toLocaleLowerCase();
        if (title === word) score += 100;
        else if (title.includes(word)) score += 15;
        else if (doc.p.toLowerCase().includes(word) || doc.x.slice(0, 160).toLowerCase().includes(word)) score += 7;
        else if (doc.search.includes(word)) score += 1;
        else { score = 0; break; }
      }
      if (score) ranked.push({score, doc});
    }
    ranked.sort((a,b) => b.score - a.score);
    results.replaceChildren();
    for (const {doc} of ranked.slice(0,35)) {
      const a = document.createElement("a");
      const title = document.createElement("strong");
      const group = document.createElement("small");
      a.href = new URL(doc.p, base).href;
      title.textContent = doc.t;
      group.textContent = doc.g;
      a.append(title,group);
      results.append(a);
    }
    status.textContent = !words.length ? "输入关键词搜索全部文档" : ranked.length
      ? "找到 " + ranked.length + " 个页面" + (ranked.length > 35 ? "，显示前 35 个" : "")
      : "没有匹配页面，可尝试缩短关键词或搜索英文接口名。";
  }

  async function openSearch(event) {
    if (!dialog.open) {
      opener = event?.currentTarget instanceof HTMLElement ? event.currentTarget : document.activeElement;
      dialog.showModal();
    }
    input.focus();
    if (entries) { showMatches(); return; }
    status.textContent = "正在读取静态搜索索引…";
    try {
      loading ??= fetch(new URL("assets/search.json", base)).then(response => {
        if (!response.ok) throw new Error(String(response.status));
        return response.json();
      }).then(data => data.map(doc => ({...doc,search:(doc.g+" "+doc.d+" "+doc.x).toLowerCase()})));
      entries = await loading;
      showMatches();
    } catch {
      loading = null;
      status.textContent = "搜索索引加载失败。请检查网络后重新打开搜索框。";
    }
  }
  for (const button of document.querySelectorAll(".open-search")) button.addEventListener("click",openSearch);
  document.querySelector(".close-search").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => { if (event.target === dialog) {
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
  } });
  dialog.addEventListener("close", () => { opener?.focus?.(); });
  input.addEventListener("input",showMatches);
  dialog.addEventListener("keydown", event => {
    const items = [...results.querySelectorAll("a")];
    const i = items.indexOf(document.activeElement);
    if (event.key === "ArrowDown" && items.length) { event.preventDefault(); items[(i+1)%items.length].focus(); }
    if (event.key === "ArrowUp" && items.length) { event.preventDefault(); (i<=0 ? input : items[i-1]).focus(); }
    if (event.key === "Enter" && document.activeElement === input && items.length) { event.preventDefault(); items[0].click(); }
  });
  document.addEventListener("keydown", event => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") { event.preventDefault(); openSearch(); }
    if (event.key === "Escape" && !dialog.open && document.body.classList.contains("menu-open")) { setMenu(false); menu.focus(); }
  });

  const copy = document.querySelector("#copy");
  const label = copy.querySelector("span");
  let reset;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(document.querySelector("h1").innerText + "\n\n" + document.querySelector(".prose").innerText);
      label.textContent = "已复制";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(document.querySelector(".prose"));
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      label.textContent = "已选中，可手动复制";
    }
    clearTimeout(reset); reset = setTimeout(() => { label.textContent = "复制本页"; }, 2500);
  });
  const links = [...document.querySelectorAll(".toc a")];
  const positions = links.map(link => document.getElementById(decodeURIComponent(link.hash.slice(1))));
  function markHeading() {
    let current = 0;
    for (let i=0;i<positions.length;i++) {
      if (positions[i] && positions[i].getBoundingClientRect().top <= 130) current = i;
      else break;
    }
    links.forEach((link,i) => {
      if (i===current) link.setAttribute("aria-current","location");
      else link.removeAttribute("aria-current");
    });
  }
  if (links.length) {
    let queued = false;
    window.addEventListener("scroll", () => {
      if (!queued) { queued = true; requestAnimationFrame(() => { markHeading(); queued = false; }); }
    }, {passive:true});
    markHeading();
  }
})();

// 相邻的示例用标签页切换。关闭 JavaScript 时，原生 details 仍可独立展开。
(() => {
  const labels = /^(?:Cursor|Codex|Claude Code|其他客户端|TypeScript|Python|Java(?:Script)?|CLI|cURL|Go|Rust|Swift|Kotlin|C#|HTTP|Node\.js|Bash|JSON)$/i;
  const panels = [...document.querySelectorAll(".prose details")];
  const isPanel = element => element?.tagName === "DETAILS" && labels.test(element.querySelector(":scope > summary")?.textContent.trim() || "");
  const handled = new Set();
  for (const first of panels) {
    if (handled.has(first) || !isPanel(first)) continue;
    const group = [];
    for (let panel = first; isPanel(panel); panel = panel.nextElementSibling) group.push(panel);
    if (group.length < 2) continue;
    const bar = document.createElement("div");
    bar.className = "code-tabs";
    bar.setAttribute("role","tablist");
    bar.setAttribute("aria-label","示例类型");
    first.before(bar);
    const controls = [];
    function activate(index, focus = false) {
      controls.forEach((button,i) => {
        button.setAttribute("aria-selected", String(i === index));
        button.tabIndex = i === index ? 0 : -1;
        group[i].hidden = i !== index;
      });
      if (focus) controls[index].focus();
    }
    group.forEach((panel,i) => {
      handled.add(panel);
      const summary = panel.querySelector(":scope > summary");
      const button = document.createElement("button");
      const panelId = "code-panel-"+panels.indexOf(panel);
      button.textContent = summary.textContent.trim();
      button.id = panelId+"-label";
      button.setAttribute("role","tab");
      button.setAttribute("aria-controls",panelId);
      panel.id = panelId;
      panel.setAttribute("role","tabpanel");
      panel.setAttribute("aria-labelledby",button.id);
      panel.classList.add("code-panel");
      panel.open = true;
      summary.hidden = true;
      controls.push(button);
      bar.append(button);
      button.addEventListener("click", () => activate(i));
      button.addEventListener("keydown", event => {
        const movement = {ArrowRight: (i+1)%group.length, ArrowLeft: (i+group.length-1)%group.length, Home: 0, End: group.length-1};
        if (event.key in movement) { event.preventDefault(); activate(movement[event.key],true); }
      });
    });
    activate(0);
  }
})();
