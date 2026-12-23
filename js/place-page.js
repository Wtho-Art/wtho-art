(function () {
  const id = location.pathname.replace(/\/+$/, "").split("/").pop();

  let place = null;
  let site = null;
  const lang = document.documentElement.lang;
  const home = lang === "en" ? "/en/" : "/";

  function apply() {
    if (!place) return;
    const ui = (site && site.copy && site.copy[lang]) || {};
    document.documentElement.lang = lang;
    const fromPhoto = new URLSearchParams(location.search).get("from") === "photo";
    document.querySelector('[data-i="back"]').href = home + (fromPhoto ? "#photo-" : "#link-") + id;
    document.getElementById("kicker").textContent = lang === "en" ? "Studio" : "Atelier";
    document.querySelector('[data-i="back"]').textContent = lang === "en" ? "← Artist / studio" : "← Künstler/Atelier";
    document.getElementById("title").textContent = place.title[lang];
    document.getElementById("statement").innerHTML = WthoContent.formatInline(place.text[lang] || "");
    document.getElementById("mainImg").alt = place.title[lang];
    const visit = document.getElementById("inquireVisit");
    if (visit) {
      const show = place.id === "atelier";
      visit.hidden = !show;
      if (show) {
        visit.textContent = ui.inquireVisit || "Termin anfragen";
        visit.href = home + "?visit=atelier#kontakt";
      }
    }
    document.querySelectorAll("[data-lang]").forEach((button) => {
      button.classList.toggle("on", button.getAttribute("data-lang") === lang);
    });
  }

  function renderGallery() {
    const images = (place.images && place.images.length ? place.images : [place.id + ".jpg"]).map(name => "/images/" + id + "/" + name);
    document.getElementById("mainImg").src = images[0];
    const thumbs = document.getElementById("thumbs");
    if (images.length > 1) {
      thumbs.classList.add("show");
      thumbs.innerHTML = images.map((src, index) =>
        `<button type="button" data-src="${src}" class="${index === 0 ? "on" : ""}"><img src="${src}" alt="" loading="lazy" /></button>`
      ).join("");
    }
    WthoContent.bindGallery(images);
  }


  WthoContent.load("/data/").then((data) => {
    site = data.site;
    WthoContent.installMarkup(site);
    place = (data.site.places || []).find((item) => item.id === id);
    if (!place) {
      document.getElementById("title").textContent = "Not found";
      return;
    }
    renderGallery();
    apply();
  }).catch((err) => {
    console.error(err);
    document.getElementById("title").textContent = "Could not load page";
  });
})();
