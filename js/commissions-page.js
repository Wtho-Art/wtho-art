(function () {
  let site = null;
  const lang = document.documentElement.lang;
  const home = lang === "en" ? "/en/" : "/";

  function esc(value) {
    return String(value || "").replace(/[&<>"']/g, function (ch) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch];
    });
  }

  function page() {
    const block = (site && site.commissions) || {};
    return {
      title: block.title || {},
      cities: Array.isArray(block.cities) ? block.cities : []
    };
  }

  function cityMarkup(city) {
    const title = (city.title && city.title[lang]) || city.id;
    const text = (city.text && city.text[lang]) || "";
    const images = (city.images || []).filter(Boolean);
    const heading = "<h2>" + esc(title) + "</h2>";
    const statement = '<p class="statement">' + WthoContent.formatInline(text) + "</p>";
    if (!images.length) {
      return '<section class="city city-text" id="' + esc(city.id) + '">' + heading + statement + "</section>";
    }
    let buttons = "";
    images.forEach(function (name, index) {
      const src = esc("/images/commissions/" + city.id + "/" + name);
      buttons += '<button type="button"' + (index === 0 ? ' class="on"' : "") + '><img src="' + src + '" alt="" /></button>';
    });
    const thumbsClass = images.length > 1 ? "thumbs show" : "thumbs";
    return (
      '<section class="layout city" id="' + esc(city.id) + '">' +
        "<div>" +
          '<div class="gallery-main" tabindex="0"><img src="' + esc("/images/commissions/" + city.id + "/" + images[0]) + '" alt="' + esc(title) + '" /></div>' +
          '<div class="' + thumbsClass + '">' + (images.length > 1 ? buttons : "") + "</div>" +
        "</div>" +
        "<div>" + heading + statement + "</div>" +
      "</section>"
    );
  }

  function bindCity(section, city) {
    const images = (city.images || []).filter(Boolean).map(function (name) {
      return "/images/commissions/" + city.id + "/" + name;
    });
    if (images.length < 2) return;
    WthoContent.bindGallery(images, {
      frame: section.querySelector(".gallery-main"),
      main: section.querySelector(".gallery-main img"),
      thumbs: section.querySelector(".thumbs"),
      keys: "local"
    });
  }

  function apply() {
    if (!site) return;
    const view = page();
    document.documentElement.lang = lang;
    const title = view.title[lang] || view.title.de || "";
    document.getElementById("kicker").textContent = lang === "en" ? "Commissions" : "Aufträge";
    const back = document.querySelector('[data-i="back"]');
    const params = new URLSearchParams(location.search);
    const london = location.hash === "#london" || params.get("from") === "projects";
    const archive = params.get("archive") === "open";
    back.href = home + (london ? (archive ? "?archive=open" : "") + "#international" : "#link-commissions");
    back.textContent = london
      ? (lang === "en" ? "← Back to projects" : "← Zurück zu den Projekten")
      : (lang === "en" ? "← Artist / studio" : "← Künstler/Atelier");
    if (params.get("from") === "home") {
      back.href = home;
      back.textContent = lang === "en" ? "← Back to homepage" : "← Zurück zur Startseite";
    } else if (params.get("from") === "works") {
      back.href = home + "#london-preview";
      back.textContent = lang === "en" ? "← Back to works" : "← Zurück zu den Werken";
    }
    document.getElementById("title").textContent = title;
    const root = document.getElementById("cities");
    if (!view.cities.length) {
      root.innerHTML = '<p class="statement" id="empty">' + (lang === "en" ? "No city yet." : "Noch keine Stadt.") + "</p>";
    } else {
      root.innerHTML = view.cities.map(cityMarkup).join("");
      root.querySelectorAll(".city").forEach(function (section) {
        const city = view.cities.find(function (item) { return item.id === section.id; });
        if (city) bindCity(section, city);
      });
    }
    document.querySelectorAll("[data-lang]").forEach(function (button) {
      button.classList.toggle("on", button.getAttribute("data-lang") === lang);
    });
  }


  WthoContent.load("/data/").then(function (data) {
    site = data.site;
    WthoContent.installMarkup(site);
    apply();
  }).catch(function (err) {
    console.error(err);
    document.getElementById("title").textContent = "Could not load page";
  });
})();

document.querySelectorAll(".london-series details > summary").forEach(summary => {
  summary.addEventListener("click", () => {
    const panel = summary.parentElement;
    if (panel.open || !window.matchMedia("(max-width: 899px)").matches) return;

    // Wait for the browser to close the previous painting and lay out the new one.
    requestAnimationFrame(() => {
      if (panel.open) summary.scrollIntoView({ block: "start", behavior: "instant" });
    });
  });
});

document.querySelectorAll(".london-series .work-gallery").forEach(gallery => {
  const work = gallery.closest("details");
  work.addEventListener("toggle", function () {
    if (!work.open) return;
    const frame = work.querySelector(".gallery-main");
    const main = frame.querySelector("img");
    const thumbs = work.querySelector(".thumbs");
    const buttons = Array.from(thumbs.querySelectorAll("button"));
    const images = buttons.map(button => button.querySelector("img").src);
    new MutationObserver(function () {
      buttons.forEach(function (button, index) {
        const selected = main.src === images[index];
        button.setAttribute("aria-pressed", String(selected));
        if (selected) main.alt = button.getAttribute("aria-label");
      });
    }).observe(main, { attributes: true, attributeFilter: ["src"] });
    WthoContent.bindGallery(images, { frame, main, thumbs, keys: "local" });
  }, { once: true });
  function reveal() {
    if (location.hash === "#" + work.id) work.open = true;
  }
  window.addEventListener("hashchange", reveal);
  reveal();
});

(function () {
  document.querySelectorAll(".film-entry").forEach(entry => {
    const dialog = entry.querySelector("dialog");
    if (!dialog?.showModal) return;
    const player = dialog.querySelector("video");
    const link = entry.querySelector(".film-play");
    link.setAttribute("aria-haspopup", "dialog");
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      dialog.showModal();
      player.play().catch(() => { /* Native controls allow manual playback. */ });
    });
    dialog.querySelector("button").addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", event => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", () => {
      player.pause();
      player.currentTime = 0;
    });
  });
})();
