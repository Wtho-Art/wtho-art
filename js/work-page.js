(function () {
  const id = location.pathname.replace(/\/+$/, "").split("/").pop();

  let site = null;
  let work = null;
  const lang = document.documentElement.lang;
  const home = lang === "en" ? "/en/" : "/";

  function apply() {
    if (!work || !site) return;
    const ui = site.copy[lang];
    document.documentElement.lang = lang;
    const back = document.querySelector('[data-i="back"]');
    back.href = home + "#werk-" + work.id;
    back.textContent = ui.worksBack || "← " + (lang === "en" ? "Back to all works" : "Zurück zu allen Werken");
    document.querySelector('[data-i="inquire"]').textContent = ui.inquire;
    document.getElementById("title").textContent = work.title[lang];
    document.getElementById("metaYear").textContent = work.year;
    document.getElementById("metaMedium").textContent =
      work.medium[lang] + (work.size && work.size !== "—" ? " · " + work.size : "");
    let statement = work.statement[lang] || "";
    if (Number.isFinite(work.priceEUR)) {
      statement += "\n\n" + (lang === "en"
        ? "Price " + work.priceEUR + "€ (incl. VAT / excl. shipping)"
        : "Preis " + work.priceEUR + "€ (inkl. MwSt./ exkl. Versand)");
    }
    document.getElementById("statement").innerHTML = WthoContent.formatInline(statement);
    document.getElementById("mainImg").alt = work.title[lang];
    document.getElementById("inquire").href = home + "?work=" + work.id + "#kontakt";
    document.querySelectorAll("[data-lang]").forEach((b) => {
      b.classList.toggle("on", b.getAttribute("data-lang") === lang);
    });
  }

  function renderGallery() {
    const images = (work.images && work.images.length ? work.images : [work.id + ".jpg"]).map(name => "/works/" + id + "/" + name);
    document.getElementById("mainImg").src = images[0];
    const thumbs = document.getElementById("thumbs");
    if (images.length > 1) {
      thumbs.classList.add("show");
      thumbs.innerHTML = images.map((src, i) =>
        `<button type="button" data-src="${src}" class="${i === 0 ? "on" : ""}"><img src="${src}" alt="" loading="lazy" /></button>`
      ).join("");
    }
    WthoContent.bindGallery(images);
  }


  WthoContent.load("/data/").then((data) => {
    site = data.site;
    WthoContent.installMarkup(site);
    work = data.works.find((w) => w.id === id);
    if (!work) {
      document.getElementById("title").textContent = "Not found";
      return;
    }
    renderGallery();
    apply();
    import("./resonances.js").catch(console.error);
  }).catch((err) => {
    console.error(err);
    document.getElementById("title").textContent = "Could not load work";
  });
})();
