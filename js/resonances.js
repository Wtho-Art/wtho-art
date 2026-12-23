const styles = document.createElement("link");
styles.rel = "stylesheet";
styles.href = "/js/resonances.css";
document.head.append(styles);

const section = document.querySelector("#resonanzen");
const allQuotes = section?.hasAttribute("data-all");
if (section && !allQuotes) {
  section.innerHTML = `
    <p class="kicker" id="res-title" data-res="section"></p>
    <h2 data-res="opening"></h2>
    <p data-res="thought"></p>
    <p class="muted" data-res="question"></p>`;
}
const trigger = document.createElement("button");
trigger.type = "button";
trigger.className = "res-trigger";
trigger.dataset.res = "share";
trigger.setAttribute("aria-haspopup", "dialog");
if (section) section.append(trigger);
else document.querySelector("#inquire").after(trigger);

const dialog = document.createElement("dialog");
dialog.id = "res-dialog";
dialog.setAttribute("aria-labelledby", "res-heading");
dialog.innerHTML = `
  <div class="res-bar">
    <strong>WTHO.ART</strong>
    <button type="button" data-choice="de">DE</button>
    <button type="button" data-choice="en">EN</button>
    <button type="button" id="res-close">×</button>
  </div>
  <h2 id="res-heading" data-res="heading"></h2>
  <p data-res="prompt"></p>
  <form method="dialog" autocomplete="off">
    <input type="text" name="_gotcha" tabindex="-1" autocomplete="off" style="display:none">
    <label><b data-res="work"></b><input id="res-work" maxlength="180"></label>
    <label><b data-res="heading"></b><textarea id="res-text" required maxlength="3000" rows="4"></textarea></label>
    <label><b data-res="name"></b><input id="res-name" maxlength="100"></label>
    <fieldset>
      <legend data-res="permission"></legend>
      <label><input type="radio" name="scope" value="private" checked><b data-res="private"></b></label>
      <label><input type="radio" name="scope" value="anonymous"><b data-res="anonymous"></b></label>
      <label><input type="radio" name="scope" value="named"><b data-res="named"></b></label>
    </fieldset>
    <p class="res-note" data-res="notice"></p>
    <p role="alert" hidden data-res="failed"></p>
    <a href="/datenschutz/#resonanzen" target="_blank" rel="noopener" data-res="privacy"></a>
    <button class="res-trigger" data-res="send"></button>
  </form>
  <p role="status" hidden data-res="thanks"></p>`;
document.body.append(dialog);

const copy = {
  de: {
    back: "← Zur Startseite", all: "» Alle Resonanzen lesen",
    empty: "Hier erscheinen persönlich freigegebene Resonanzen.", unavailable: "Resonanzen konnten nicht geladen werden.",
    anon: "Anonym", section: "Resonanzen", opening: "Kunst endet nicht auf der Leinwand.",
    thought: "Sie lebt in dem weiter, was sie im Betrachter bewegt.",
    question: "Was löst meine Kunst in dir aus?", share: "Resonanz hinterlassen",
    heading: "Deine Resonanz", prompt: "Was bewegt dich? Was fühlst du? Was bleibt?",
    work: "Kunstwerk / Serie (optional)", title: "Titel des Kunstwerks",
    thoughts: "Deine Gedanken und Empfindungen …", name: "Name (freiwillig)",
    placeholder: "Auch anonym möglich", permission: "Darf deine Resonanz veröffentlicht werden?",
    private: "Nein, nur für den Künstler.", anonymous: "Ja, anonym.", named: "Ja, mit meinem angegebenen Namen.",
    privacy: "Datenschutzhinweise ↗", send: "Resonanz senden", close: "Schließen",
    notice: "Deine Nachricht geht über Formspree an info@wtho.art. Nur mit deiner Erlaubnis und nach persönlicher Prüfung kann sie auf dieser Website erscheinen.",
    sending: "Wird gesendet …", failed: "Versand nicht bestätigt. Bitte versuche es später erneut oder schreibe an info@wtho.art.",
    thanks: "Vielen Dank für deine Resonanz.", missing: "Bitte fülle dieses Feld aus."
  },
  en: {
    back: "← Back to homepage", all: "» Read all responses",
    empty: "Personally approved responses will appear here.", unavailable: "Responses could not be loaded.",
    anon: "Anonymous", section: "Resonances", opening: "Art does not end on the canvas.",
    thought: "It lives on in what it stirs within the viewer.",
    question: "What does my art stir in you?", share: "Share your response",
    heading: "Your response", prompt: "What moves you? What do you feel? What stays with you?",
    work: "Artwork / series (optional)", title: "Title of the artwork",
    thoughts: "Your thoughts and feelings …", name: "Name (optional)",
    placeholder: "You can stay anonymous", permission: "May your response be published?",
    private: "No, for the artist only.", anonymous: "Yes, anonymously.", named: "Yes, with the name I provided.",
    privacy: "Privacy notice ↗", send: "Send response", close: "Close",
    notice: "Formspree forwards your message to info@wtho.art. It may appear on this website only with your permission and after personal review.",
    sending: "Sending …", failed: "Could not confirm submission. Please try again later or email info@wtho.art.",
    thanks: "Thank you for sharing your response.", missing: "Please fill in this field."
  }
};
const form = dialog.querySelector("form");
const submit = form.querySelector("button");
const failure = form.querySelector('[role="alert"]');
const status = dialog.querySelector('[role="status"]');
const work = dialog.querySelector("#res-work");
const response = dialog.querySelector("#res-text");
const name = dialog.querySelector("#res-name");
const close = dialog.querySelector("#res-close");
const choices = dialog.querySelectorAll("[data-choice]");
function validate() {
  name.required = form.elements.scope.value === "named";
  for (const field of [name, response]) {
    field.setCustomValidity(field.required && !field.value.trim() ? copy[dialog.lang].missing : "");
  }
}
function translate(lang) {
  const t = copy[lang];
  dialog.lang = lang;
  document.querySelectorAll("[data-res]").forEach(el => el.textContent = t[el.dataset.res]);
  choices.forEach(button => button.setAttribute("aria-pressed", button.dataset.choice === lang));
  close.setAttribute("aria-label", t.close);
  work.placeholder = t.title;
  response.placeholder = t.thoughts;
  name.placeholder = t.placeholder;
  validate();
}
const sync = () => translate(document.documentElement.lang === "en" ? "en" : "de");
new MutationObserver(sync).observe(document.documentElement, { attributeFilter: ["lang"] });
sync();
choices.forEach(button => button.addEventListener("click", () => {
  translate(button.dataset.choice);
}));
trigger.addEventListener("click", () => {
  work.value = section ? "" : document.querySelector("#title").textContent;
  dialog.showModal();
  dialog.scrollTop = 0;
});
close.onclick = () => dialog.close();
dialog.onclose = () => {
  sync();
  failure.hidden = true;
  form.reset();
  form.hidden = false;
  status.hidden = true;
  validate();
};
form.addEventListener("input", validate);
dialog.addEventListener("cancel", event => {
  if (submit.disabled) event.preventDefault();
});
form.addEventListener("submit", async event => {
  event.preventDefault();
  if (submit.disabled) return;
  validate();
  if (!form.reportValidity()) return;
  const scope = form.elements.scope.value;
  const payload = {
    subject: "WTHO.ART – Resonanz",
    work: work.value.trim(),
    message: response.value.trim(),
    name: name.value.trim(),
    permission: copy.de[scope],
    language: dialog.lang,
    _gotcha: form.elements._gotcha.value
  };
  failure.hidden = true;
  const controls = dialog.querySelectorAll("button, input, textarea");
  controls.forEach(control => control.disabled = true);
  submit.dataset.res = "sending";
  submit.textContent = copy[dialog.lang].sending;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 20000);
  try {
    const result = await fetch("https://formspree.io/f/xjyvwojq", {
      method: "POST",
      headers: { Accept: "application/json" },
      body: new URLSearchParams(payload),
      signal: controller.signal,
      redirect: "error"
    });
    if (!result.ok || payload._gotcha) throw new Error();
    const receipt = await result.json();
    if (receipt.ok === false || receipt.error || receipt.errors?.length) throw new Error();
    form.reset();
    form.hidden = true;
    status.hidden = false;
  } catch {
    failure.hidden = false;
  } finally {
    clearTimeout(timer);
    controls.forEach(control => control.disabled = false);
    submit.dataset.res = "send";
    submit.textContent = copy[dialog.lang].send;
    if (form.hidden) close.focus();
    else failure.scrollIntoView({block: "nearest"});
  }
});

// Only manually approved excerpts belong in this public file.
async function showQuotes() {
  const result = await fetch("/data/resonances.json");
  if (!result.ok) throw new Error("Resonances unavailable");
  const quotes = await result.json();
  if (!quotes.length && allQuotes) appendNotice("empty");
  const visible = allQuotes ? quotes : [
    ...quotes.filter(q => q.featured), ...quotes.filter(q => !q.featured)
  ].slice(0, 2);
  for (const quote of visible) {
    const figure = document.createElement("figure");
    const excerpt = document.createElement("blockquote");
    excerpt.textContent = quote.text;
    const caption = document.createElement("figcaption");
    const author = document.createElement("span");
    if (quote.name) author.textContent = quote.name;
    else {
      author.dataset.res = "anon";
      author.textContent = copy[dialog.lang].anon;
    }
    caption.append(author);
    if (quote.work) {
      caption.append(" · ");
      if (/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(quote.workId || "")) {
        const link = document.createElement("a");
        link.href = "/works/" + quote.workId + "/";
        link.textContent = quote.work;
        caption.append(link);
      } else caption.append(quote.work);
    }
    figure.append(excerpt, caption);
    section.append(figure);
  }
  if (!allQuotes && quotes.length > 2) {
    const more = document.createElement("a");
    more.href = "/resonanzen/";
    more.className = "res-all";
    more.dataset.res = "all";
    more.textContent = copy[dialog.lang].all;
    section.append(more);
  }
}
function appendNotice(key) {
  const note = document.createElement("p");
  note.className = "muted";
  note.dataset.res = key;
  note.textContent = copy[dialog.lang][key];
  section.append(note);
}
if (section) showQuotes().catch(() => {
  if (allQuotes) appendNotice("unavailable");
});
