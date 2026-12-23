/* Google Analytics stays unloaded until the visitor accepts. */
(function () {
  var GA_ID = "G-CCKELV4JYT";
  var STORAGE_KEY = "wtho-consent";
  var MAX_AGE_MS = 180 * 24 * 60 * 60 * 1000;
  var COPY = {
    de: {
      title: "Ihre Cookie-Einstellungen",
      text: "Darf ich Google Analytics verwenden, um zu verstehen, wie diese Website genutzt wird? Analyse-Cookies werden erst mit Ihrer Zustimmung gesetzt.",
      privacy: "Datenschutz",
      accept: "Akzeptieren",
      decline: "Ablehnen",
      settings: "Cookie-Einstellungen"
    },
    en: {
      title: "Your cookie settings",
      text: "May I use Google Analytics to understand how this website is used? Analytics cookies are set only with your permission.",
      privacy: "Privacy",
      accept: "Accept",
      decline: "Decline",
      settings: "Cookie settings"
    }
  };

  var gaLoaded = false;
  var bar = null;
  var acceptBtn = null;

  function lang() {
    if (document.querySelector("link[hreflang=en]")) return document.documentElement.lang;
    try {
      return localStorage.getItem("wtho-lang") === "en" ? "en" : "de";
    } catch (error) {
      return "de";
    }
  }

  function readChoice() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return null;
      var data = JSON.parse(raw);
      if (!data || (data.choice !== "granted" && data.choice !== "denied")) return null;
      if (typeof data.ts !== "number" || Date.now() - data.ts > MAX_AGE_MS) return null;
      return data.choice;
    } catch (error) {
      return null;
    }
  }

  function writeChoice(choice) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ choice: choice, ts: Date.now() }));
      return true;
    } catch (error) {
      return false;
    }
  }

  function deleteGaCookies() {
    var names = [];
    document.cookie.split(";").forEach(function (part) {
      var name = part.split("=")[0].trim();
      if (name === "_ga" || name === "_gid" || name.indexOf("_ga_") === 0) names.push(name);
    });
    var host = location.hostname;
    var domains = ["", host, "." + host];
    var labels = host.split(".");
    if (labels.length > 2) domains.push("." + labels.slice(-2).join("."));
    names.forEach(function (name) {
      domains.forEach(function (domain) {
        var cookie = name + "=; Max-Age=0; path=/";
        if (domain) cookie += "; domain=" + domain;
        document.cookie = cookie;
      });
    });
  }

  function loadGa() {
    window.dataLayer = window.dataLayer || [];
    window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
    if (gaLoaded) {
      window.gtag("consent", "update", {
        analytics_storage: "granted",
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied"
      });
      return;
    }
    gaLoaded = true;
    window.gtag("consent", "default", {
      analytics_storage: "granted",
      ad_storage: "denied",
      ad_user_data: "denied",
      ad_personalization: "denied"
    });
    window.gtag("js", new Date());
    window.gtag("config", GA_ID);
    var script = document.createElement("script");
    script.async = true;
    script.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(GA_ID);
    document.head.appendChild(script);
  }

  function denyGa() {
    deleteGaCookies();
    if (window.gtag) {
      window.gtag("consent", "update", {
        analytics_storage: "denied",
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied"
      });
    }
  }

  function applyCopy() {
    var text = COPY[lang()];
    var node = document.getElementById("wtho-consent-text");
    var privacy = document.getElementById("wtho-consent-privacy");
    var accept = document.getElementById("wtho-consent-accept");
    var decline = document.getElementById("wtho-consent-decline");
    var settings = document.getElementById("wtho-consent-settings");
    document.getElementById("wtho-consent-title").textContent = text.title;
    if (node) node.textContent = text.text;
    if (privacy) privacy.textContent = text.privacy;
    if (accept) accept.textContent = text.accept;
    if (decline) decline.textContent = text.decline;
    if (settings) settings.textContent = text.settings;
    if (bar) bar.lang = lang();
  }

  function setOpen(open) {
    if (open) {
      applyCopy();
      bar.showModal();
    } else {
      bar.close();
    }
  }

  function ensureSettingsLink() {
    var existing = document.getElementById("wtho-consent-settings");
    if (existing) {
      existing.textContent = COPY[lang()].settings;

      return;
    }
    var link = document.createElement("a");
    link.id = "wtho-consent-settings";
    link.href = "#cookies";
    link.textContent = COPY[lang()].settings;
    link.addEventListener("click", function (event) {
      event.preventDefault();
      setOpen(true);
    });
    var privacy = document.querySelector('footer a[href="/datenschutz/"], footer a[href$="/datenschutz/"]');
    if (privacy && privacy.parentElement) {
      var display = window.getComputedStyle(privacy.parentElement).display;
      if (display !== "flex" && display !== "inline-flex") link.style.marginInlineStart = "1.5rem";
      privacy.parentElement.insertBefore(link, privacy.nextSibling);
      return;
    }
    var foot = document.querySelector("footer .foot") || document.querySelector("footer");
    if (!foot) {
      foot = document.createElement("footer");
      foot.className = "wtho-consent-footer";
      document.body.appendChild(foot);
    }
    if (!foot.classList.contains("wtho-consent-footer") && window.getComputedStyle(foot).display !== "flex") {
      link.style.marginInlineStart = "1.5rem";
    }
    foot.appendChild(link);
  }

  function choose(choice) {
    writeChoice(choice);
    if (choice === "granted") loadGa();
    else denyGa();
    ensureSettingsLink();
    setOpen(false);
  }

  function inject() {
    var style = document.createElement("style");
    style.id = "wtho-consent-style";
    style.textContent = `
      html:has(#wtho-consent[open]) { overflow: hidden; }
      #wtho-consent {
        position: fixed; inset: 0; margin: auto; box-sizing: border-box;
        width: min(29rem, calc(100% - 2rem)); max-width: none;
        max-height: calc(100vh - 2rem); max-height: calc(100dvh - 2rem);
        padding: clamp(1.25rem, 5vw, 2.25rem); overflow: auto; overscroll-behavior: contain;
        background: #fcfaf6; color: #201c19; border: 0; border-top: 3px solid #b54432;
        box-shadow: 0 18px 64px rgb(25 18 10 / .24);
        font: 1rem/1.55 Outfit, system-ui, sans-serif; text-align: left;
      }
      #wtho-consent::backdrop { background: rgb(25 21 18 / .50); }
      #wtho-consent .wtho-brand { color: #963524; letter-spacing: .24em; font-size: .75rem; font-weight: 500; }
      #wtho-consent-title { margin: .85rem 0; font: 500 clamp(1.75rem, 6vw, 2.15rem)/1.1 "Cormorant Garamond", Georgia, serif; }
      #wtho-consent-text { margin: 0 0 .6rem; color: #433d37; }
      #wtho-consent-privacy { color: #963524; font-size: .9375rem; text-decoration: underline; text-underline-offset: .22em; }
      #wtho-consent .wtho-consent-actions { margin-top: 1.5rem; display: grid; grid-template-columns: repeat(2, minmax(0,1fr)); gap: .65rem; }
      #wtho-consent button {
        min-height: 3rem; padding: .65rem .25rem; border: 1px solid #39332e;
        font: inherit; font-size: .9375rem; background: #39332e; color: white; cursor: pointer;
      }
      #wtho-consent button:hover { background: #963524; border-color: #963524; }
      #wtho-consent :is(a,button):focus-visible { outline: 2px solid #b54432; outline-offset: 3px; }
      @media (max-width: 22rem) {
        #wtho-consent .wtho-consent-actions { grid-template-columns: 1fr; }
      }
      #wtho-consent-settings { letter-spacing: normal; text-transform: none; white-space: nowrap; }
      @media (max-width: 600px) {
        footer > .foot:not(.wrap) {
          padding-inline: 0.75rem;
          font-size: min(.75rem, 3.6vw);
          text-align: center;
          white-space: nowrap;
        }
        footer > .foot:not(.wrap) > #wtho-consent-settings {
          display: block;
          width: fit-content;
          margin-inline: auto !important;
          margin-top: .35rem;
          padding-block: .25rem;
          font-size: .8125rem;
          color: #0000b0;
          text-decoration: underline;
        }
      }
      footer.wtho-consent-footer { padding: 1rem; text-align: center; font: .875rem Outfit, system-ui, sans-serif; }
    `;
    document.head.appendChild(style);

    bar = document.createElement("dialog");
    bar.id = "wtho-consent";
    bar.setAttribute("aria-labelledby", "wtho-consent-title");
    bar.setAttribute("aria-describedby", "wtho-consent-text");
    bar.innerHTML = `
      <div class="wtho-brand">WTHO.ART</div>
      <h2 tabindex="-1" autofocus id="wtho-consent-title"></h2>
      <p id="wtho-consent-text"></p>
      <a id="wtho-consent-privacy" href="/datenschutz/" target="_blank" rel="noopener"></a>
      <div class="wtho-consent-actions">
        <button type="button" id="wtho-consent-accept"></button>
        <button type="button" id="wtho-consent-decline"></button>
      </div>`;
    document.body.appendChild(bar);
    acceptBtn = document.getElementById("wtho-consent-accept");
    acceptBtn.addEventListener("click", function () { choose("granted"); });
    document.getElementById("wtho-consent-decline").addEventListener("click", function () { choose("denied"); });
    applyCopy();
  }

  inject();
  var choice = readChoice();
  ensureSettingsLink();
  if (choice === "granted") {
    loadGa();
  } else if (choice === "denied") {
    denyGa();
  } else if (!/^\/(datenschutz|impressum)(\/|$)/.test(location.pathname)) {
    setOpen(true);
  }

  document.addEventListener("click", function (event) {
    var target = event.target;
    if (!target || !target.closest || !target.closest("[data-lang]")) return;
    applyCopy();
  });

})();
