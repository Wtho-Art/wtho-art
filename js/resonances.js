const styles = document.createElement("link");
styles.rel = "stylesheet";
styles.href = "/js/resonances.css";
document.head.append(styles);

const section = document.querySelector("#resonanzen");
if (section) {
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
  <p class="res-note" data-res="demo"></p>
  <form method="dialog" autocomplete="off">
    <label><b data-res="work"></b><input id="res-work" maxlength="180"></label>
    <label><b data-res="heading"></b><textarea id="res-text" required maxlength="3000" rows="4"></textarea></label>
    <label><b data-res="name"></b><input id="res-name" maxlength="100"></label>
    <fieldset>
      <legend data-res="permission"></legend>
      <label><input type="radio" name="scope" value="private" checked><b data-res="private"></b></label>
      <label><input type="radio" name="scope" value="anonymous"><b data-res="anonymous"></b></label>
      <label><input type="radio" name="scope" value="named"><b data-res="named"></b></label>
    </fieldset>
    <a href="/datenschutz/" target="_blank" rel="noopener" data-res="privacy"></a>
    <button class="res-trigger" data-res="send"></button>
  </form>
  <p role="status" hidden data-res="thanks"></p>`;
document.body.append(dialog);

const copy = {
  de: {
    anon: "Anonym", section: "Resonanzen", opening: "Kunst endet nicht auf der Leinwand.",
    thought: "Sie lebt in dem weiter, was sie im Betrachter bewegt.",
    question: "Was löst meine Kunst in dir aus?", share: "Resonanz hinterlassen",
    heading: "Deine Resonanz", prompt: "Was bewegt dich? Was fühlst du? Was bleibt?",
    work: "Kunstwerk / Serie (optional)", title: "Titel des Kunstwerks",
    thoughts: "Deine Gedanken und Empfindungen …", name: "Name (freiwillig)",
    placeholder: "Auch anonym möglich", permission: "Darf deine Resonanz veröffentlicht werden?",
    private: "Nein, nur für den Künstler.", anonymous: "Ja, anonym.", named: "Ja, mit meinem angegebenen Namen.",
    privacy: "Datenschutzhinweise ↗", send: "Resonanz senden", close: "Schließen",
    demo: "Interaktiver Entwurf · Deine Angaben werden weder verschickt noch gespeichert.",
    thanks: "Vielen Dank für deine Resonanz. Dies war eine Vorschau.", missing: "Bitte fülle dieses Feld aus."
  },
  en: {
    anon: "Anonymous", section: "Resonances", opening: "Art does not end on the canvas.",
    thought: "It lives on in what it stirs within the viewer.",
    question: "What does my art stir in you?", share: "Share your response",
    heading: "Your response", prompt: "What moves you? What do you feel? What stays with you?",
    work: "Artwork / series (optional)", title: "Title of the artwork",
    thoughts: "Your thoughts and feelings …", name: "Name (optional)",
    placeholder: "You can stay anonymous", permission: "May your response be published?",
    private: "No, for the artist only.", anonymous: "Yes, anonymously.", named: "Yes, with the name I provided.",
    privacy: "Privacy notice (in German) ↗", send: "Send response", close: "Close",
    demo: "Interactive preview · Your response will not be sent or saved.",
    thanks: "Thank you for sharing your response. This was a preview.", missing: "Please fill in this field."
  }
};
const form = dialog.querySelector("form");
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
  document.querySelector('button[data-lang="' + button.dataset.choice + '"]').click();
}));
trigger.addEventListener("click", () => {
  work.value = section ? "" : document.querySelector("#title").textContent;
  dialog.showModal();
  dialog.scrollTop = 0;
});
close.onclick = () => dialog.close();
dialog.onclose = () => {
  form.reset();
  form.hidden = false;
  status.hidden = true;
  validate();
};
form.addEventListener("input", validate);
form.addEventListener("submit", event => {
  event.preventDefault();
  form.hidden = true;
  status.hidden = false;
  close.focus();
});

// Only manually approved excerpts belong in this public file.
async function showQuotes() {
  const result = await fetch("/data/resonances.json");
  if (!result.ok) return;
  const quotes = await result.json();
  for (const quote of quotes) {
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
    if (quote.work) caption.append(" · " + quote.work);
    figure.append(excerpt, caption);
    section.append(figure);
  }
}
if (section) showQuotes().catch(console.warn);
