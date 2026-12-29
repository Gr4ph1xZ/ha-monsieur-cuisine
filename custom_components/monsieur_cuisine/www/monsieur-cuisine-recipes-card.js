/* Monsieur Cuisine (inoffiziell) – Karte "Meine Rezepte".
 * Wird mit der Integration ausgeliefert: type: custom:monsieur-cuisine-recipes-card
 * Rezepttexte sind fremder Inhalt und werden nur als Text eingesetzt, nie als HTML.
 */
(() => {
  "use strict";
  const TAG = "monsieur-cuisine-recipes-card";
  if (customElements.get(TAG)) return;

  const TEXT = {
    de: {
      title: "Meine Rezepte", search: "Suchen", reload: "Neu laden", empty: "Noch keine Rezepte vorhanden.",
      noHit: "Kein Rezept gefunden.", loading: "Lädt …", draft: "Entwurf", min: "Min.", close: "Schließen", back: "Zurück",
      ingredients: "Zutaten", steps: "Schritte", edit: "Bearbeiten", ai: "Mit KI ändern", del: "Löschen",
      wish: "Was soll geändert werden?", wishHint: "z. B. „für 2 Personen“ oder „ohne Nüsse“",
      suggest: "Vorschlag erstellen", thinking: "Die KI arbeitet, das kann eine Minute dauern …",
      proposal: "Diese Änderungen schlägt die KI vor", noChange: "Nichts geändert.", apply: "Übernehmen",
      retry: "Anders formulieren", save: "Speichern", saving: "Speichert …", saved: "Gespeichert.",
      sure: "Dieses Rezept wirklich löschen? Es verschwindet auch von der Maschine.", yes: "Ja, löschen",
      cancel: "Abbrechen", name: "Titel", servings: "Portionen", prep: "Vorbereitung (Min.)", ready: "Gesamtzeit (Min.)",
      amount: "Menge", unit: "Einheit", ingredient: "Zutat", addIng: "Zutat hinzufügen", addStep: "Schritt hinzufügen",
      remove: "Entfernen", step: "Schritt", text: "Beschreibung", kind: "Maschine", none: "Ohne Maschine",
      cook: "Kochen/Mixen", scale: "Waage", time: "Zeit (Sek.)", temp: "Temperatur (°C)", speed: "Stufe",
      reverse: "Linkslauf", weight: "Gewicht (g)", setSpeed: "Stufe", deleted: "gelöscht.",
      adjust: "Vorschlag selbst anpassen", check: "Bitte vor dem Kochen prüfen.",
      add: "Rezept hinzufügen", addHint: "Link einfügen, Rezept hineinkopieren oder einfach beschreiben, was du kochen möchtest …",
      addHintLink: "Link zu einem Rezept einfügen …", create: "Hinzufügen",
      creating: "Das Rezept wird gelesen und gespeichert. Bei Videos und Wünschen kann das ein paar Minuten dauern.",
      created: "ist jetzt in deinen Rezepten.", open: "Ansehen", toList: "Zutaten auf die Einkaufsliste",
      shop: "Auf die Einkaufsliste", shopping: "Zutaten werden eingetragen …",
      shopped: (n) => (n ? `${n} Artikel auf der Einkaufsliste ergänzt.` : "Alles steht schon auf der Einkaufsliste."),
      speak: "Sprechen", stop: "Fertig", listening: "Ich höre zu … Tippe auf „Fertig“, wenn du alles gesagt hast.",
      hearing: "Aufnahme wird verstanden …", heard: "Bitte kurz prüfen und bei Bedarf verbessern, dann auf „Hinzufügen“ tippen.",
      nothing: "Ich habe nichts verstanden. Bitte noch einmal versuchen.",
      machine: "Küchenmaschine", classic: "Klassisch", version: "Version",
      versions: "Zweite Version erstellen", versionsHint: "Dieses Rezept gibt es erst in einer Version.",
      versionsAgain: "Klassische Version erneuern", outdated: "Die Zutaten wurden geändert, die klassische Version passt vielleicht nicht mehr.",
      noMachine: "Diese Version benutzt noch keine Waage und keine Stufen.",
      pictures: "Bilder aus Video", videoLink: "Link zum Video (Instagram, TikTok oder YouTube)", choose: "Bilder wählen",
      choosing: "Das Video wird geladen und die besten Bilder ausgesucht. Das kann ein paar Minuten dauern …",
      cover: (yes) => (yes ? "Neues Rezeptbild übernommen." : "Kein besseres Rezeptbild gefunden."),
      stepPics: (n) => (n ? `${n} Schrittbilder gefunden.` : "Keine passenden Schrittbilder gefunden."),
      what: "Was brauchst du?", whatHint: "Öl, Salz, Gewürze und kleine Mengen sind nicht vorgemerkt.",
      all: "Alle", noneSel: "Keine", onList: "steht schon auf der Liste",
      put: (n) => (n === 1 ? "1 Zutat eintragen" : `${n} Zutaten eintragen`),
      noMic: "Das Mikrofon ist hier nicht verfügbar. Es braucht eine sichere Verbindung (https) oder die Home-Assistant-App und deine Erlaubnis.",
    },
    en: {
      title: "My recipes", search: "Search", reload: "Reload", empty: "No recipes yet.",
      noHit: "No recipe found.", loading: "Loading …", draft: "Draft", min: "min", close: "Close", back: "Back",
      ingredients: "Ingredients", steps: "Steps", edit: "Edit", ai: "Change with AI", del: "Delete",
      wish: "What should be changed?", wishHint: "e.g. “for 2 people” or “without nuts”",
      suggest: "Create suggestion", thinking: "The AI is working, this can take a minute …",
      proposal: "The AI suggests these changes", noChange: "Nothing changed.", apply: "Apply",
      retry: "Rephrase", save: "Save", saving: "Saving …", saved: "Saved.",
      sure: "Really delete this recipe? It also disappears from the machine.", yes: "Yes, delete",
      cancel: "Cancel", name: "Title", servings: "Servings", prep: "Preparation (min)", ready: "Total time (min)",
      amount: "Amount", unit: "Unit", ingredient: "Ingredient", addIng: "Add ingredient", addStep: "Add step",
      remove: "Remove", step: "Step", text: "Description", kind: "Machine", none: "No machine",
      cook: "Cook/mix", scale: "Scale", time: "Time (sec)", temp: "Temperature (°C)", speed: "Speed",
      reverse: "Reverse", weight: "Weight (g)", setSpeed: "speed", deleted: "deleted.",
      adjust: "Adjust suggestion myself", check: "Please check before cooking.",
      add: "Add recipe", addHint: "Paste a link or a recipe, or just describe what you would like to cook …",
      addHintLink: "Paste a link to a recipe …", create: "Add",
      creating: "Reading and saving the recipe. Videos and wishes can take a few minutes.",
      created: "is now in your recipes.", open: "View", toList: "Put ingredients on the shopping list",
      shop: "Add to shopping list", shopping: "Adding ingredients …",
      shopped: (n) => (n ? `${n} shopping list items updated.` : "Everything is already on the shopping list."),
      speak: "Speak", stop: "Done", listening: "Listening … Tap “Done” when you are finished.",
      hearing: "Understanding the recording …", heard: "Please check and correct if needed, then tap “Add”.",
      nothing: "I did not understand anything. Please try again.",
      machine: "Machine", classic: "Classic", version: "Version",
      versions: "Create second version", versionsHint: "This recipe has only one version so far.",
      versionsAgain: "Renew classic version", outdated: "The ingredients have changed, the classic version may no longer fit.",
      noMachine: "This version does not use the scale or any speeds yet.",
      pictures: "Pictures from video", videoLink: "Link to the video (Instagram, TikTok or YouTube)", choose: "Choose pictures",
      choosing: "Loading the video and choosing the best pictures. This can take a few minutes …",
      cover: (yes) => (yes ? "New recipe picture set." : "No better recipe picture found."),
      stepPics: (n) => (n ? `${n} step pictures found.` : "No suitable step pictures found."),
      what: "What do you need?", whatHint: "Oil, salt, spices and small amounts are not preselected.",
      all: "All", noneSel: "None", onList: "already on the list",
      put: (n) => (n === 1 ? "Add 1 ingredient" : `Add ${n} ingredients`),
      noMic: "The microphone is not available here. It needs a secure connection (https) or the Home Assistant app, and your permission.",
    },
  };

  const CSS = `
    ha-card { padding: 16px; }
    * { box-sizing: border-box; }
    .head { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; }
    h2 { flex: 1; margin: 0; font-size: 1.25rem; font-weight: 500; overflow-wrap: anywhere; }
    h3 { margin: 20px 0 8px; font-size: 1.05rem; font-weight: 500; }
    h4 { margin: 12px 0 4px; font-size: .95rem; font-weight: 500; color: var(--secondary-text-color); }
    .grid { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); }
    button { font: inherit; min-height: 44px; padding: 8px 14px; border-radius: 12px; cursor: pointer;
      border: 1px solid var(--divider-color); background: var(--secondary-background-color); color: var(--primary-text-color); }
    button:focus-visible, input:focus-visible, textarea:focus-visible, select:focus-visible {
      outline: 2px solid var(--primary-color); outline-offset: 1px; }
    button:disabled { opacity: .5; cursor: default; }
    button.main { background: var(--primary-color); border-color: transparent; color: var(--text-primary-color, #fff); }
    button.danger { background: var(--error-color); border-color: transparent; color: #fff; }
    button.icon { min-width: 44px; padding: 8px; }
    .tile { padding: 0; overflow: hidden; text-align: left; display: flex; flex-direction: column; }
    .pic { width: 100%; aspect-ratio: 4 / 3; object-fit: cover; display: block; background: var(--divider-color); }
    .cap { padding: 8px 10px 10px; line-height: 1.3; overflow-wrap: anywhere; }
    .muted { color: var(--secondary-text-color); font-size: .9rem; }
    .row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
    .msg { padding: 10px 12px; border-radius: 10px; margin: 8px 0; background: var(--secondary-background-color); overflow-wrap: anywhere; }
    .msg.error { border-left: 4px solid var(--error-color); }
    .msg.warn { border-left: 4px solid var(--warning-color, #ffa600); }
    dialog { width: min(720px, 100vw); max-width: none; max-height: 92vh; padding: 20px; border: 0; border-radius: 20px;
      overflow: auto; overscroll-behavior: contain; background: var(--ha-card-background, var(--card-background-color, #fff));
      background-color: var(--mdc-theme-surface, var(--card-background-color, #fff)); color: var(--primary-text-color); }
    dialog::backdrop { background: rgba(0, 0, 0, .6); }
    dialog .hero { width: auto; max-width: 100%; height: auto; max-height: 340px; aspect-ratio: auto; margin: 0 auto; border-radius: 14px; }
    ul, ol { margin: 0; padding-left: 22px; } li { margin: 6px 0; overflow-wrap: anywhere; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 8px; font-size: .85rem; background: var(--secondary-background-color); }
    label { display: block; font-size: .85rem; color: var(--secondary-text-color); }
    input, textarea, select { width: 100%; min-height: 44px; font: inherit; font-size: 1rem; padding: 8px 10px; margin-top: 2px;
      border-radius: 10px; border: 1px solid var(--divider-color); background: var(--secondary-background-color); color: var(--primary-text-color); }
    input[type=checkbox] { width: 24px; min-height: 24px; }
    textarea { min-height: 88px; resize: vertical; }
    .fields { display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); margin-top: 8px; }
    .ing { display: grid; gap: 6px; grid-template-columns: 70px 90px 1fr 44px; margin-top: 6px; }
    .add { padding: 12px; margin-bottom: 16px; border: 1px solid var(--divider-color); border-radius: 14px; }
    .add .row { margin-top: 10px; align-items: center; }
    .tick { display: flex; align-items: center; gap: 10px; min-height: 44px; flex: 1 1 220px; font-size: 1rem;
      color: var(--primary-text-color); cursor: pointer; }
    .tick input { flex: none; margin: 0; accent-color: var(--primary-color); }
    button.rec { background: var(--error-color); border-color: transparent; color: #fff; }
    .box { padding: 12px; margin-top: 10px; border: 1px solid var(--divider-color); border-radius: 12px; }
    .tabs { display: flex; gap: 4px; padding: 4px; margin-top: 16px; border-radius: 14px; background: var(--secondary-background-color); }
    .tabs button { flex: 1; border-color: transparent; background: transparent; }
    .tabs button[aria-pressed=true] { background: var(--primary-color); color: var(--text-primary-color, #fff); }
    .steps li { margin: 14px 0; }
    .steps img { display: block; max-width: 100%; height: auto; max-height: 360px; margin-top: 8px; border-radius: 12px; }
    .choice { display: flex; align-items: center; gap: 12px; min-height: 48px; padding: 6px 4px; font-size: 1rem;
      color: var(--primary-text-color); border-bottom: 1px solid var(--divider-color); cursor: pointer; }
    .choice input { flex: none; margin: 0; accent-color: var(--primary-color); }
    .choice span { flex: 1; min-width: 0; overflow-wrap: anywhere; }
    @media (max-width: 480px) { .ing { grid-template-columns: 56px 68px 1fr 44px; } dialog { padding: 14px; } }`;

  // Element bauen; Kinder sind Elemente oder reiner Text
  const h = (tag, props = {}, ...children) => {
    const el = document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k === "class") el.className = v;
      else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
      else if (k.startsWith("aria-")) el.setAttribute(k, v);
      else el[k] = v;
    }
    el.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
    return el;
  };
  const picture = (url, cls) => (/^(https:\/\/|\/api\/monsieur_cuisine\/picture\/)/.test(url || "")
    ? h("img", { class: cls, src: url, alt: "", loading: "lazy" }) : h("div", { class: cls }));

  class RecipesCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._recipes = null;
      this._query = "";
      this._run = 0;
    }

    setConfig(config) {
      this._config = config || {};
      if (this._list) this._draw();
    }

    static getStubConfig() { return {}; }
    getCardSize() { return 6; }
    getGridOptions() { return { columns: "full", min_columns: 6 }; }

    set hass(hass) {
      this._hass = hass;
      const lang = (hass.locale?.language || hass.language || "en").startsWith("de") ? "de" : "en";
      this._t = TEXT[lang];
      if (!this._list) this._build();
      // Anzahl geändert (neues Rezept gesendet)? Dann Liste neu holen.
      const id = Object.keys(hass.entities || {}).find((e) => hass.entities[e].platform === "monsieur_cuisine"
        && hass.entities[e].translation_key === "own_recipes");
      const count = id && hass.states[id]?.state;
      if (this._recipes === null || (count !== this._count && !["unknown", "unavailable", undefined].includes(count))) {
        this._count = count;
        this._load();
      }
    }

    _build() {
      const t = this._t;
      this._status = h("div", { "aria-live": "polite" });
      this._list = h("div", { class: "grid" });
      this._dialog = h("dialog", { onclose: () => { this._run++; this._dialog.replaceChildren(); } });
      this.shadowRoot.append(
        h("style", { textContent: CSS }),
        h("ha-card", {},
          h("div", { class: "head" }, h("h2", {}, this._config?.title || t.title),
            h("button", { class: "icon", title: t.reload, "aria-label": t.reload, onclick: () => this._load() }, "↻")),
          this._config?.add === false ? "" : this._addForm(),
          h("input", { type: "search", placeholder: t.search, "aria-label": t.search, style: "margin-bottom:12px",
            oninput: (e) => { this._query = e.target.value.trim().toLowerCase(); this._draw(); } }),
          this._status, this._list),
        this._dialog);
    }

    async _call(service, data = {}) {
      const res = await this._hass.callWS({
        type: "call_service", domain: "monsieur_cuisine", service, service_data: data, return_response: true,
      });
      return res.response;
    }

    _error(err) { return h("div", { class: "msg error", role: "alert" }, err?.message || String(err)); }

    async _load() {
      this._recipes = this._recipes || [];
      if (!this._recipes.length) this._status.replaceChildren(h("div", { class: "muted" }, this._t.loading));
      try {
        const res = await this._call("list_recipes");
        this._recipes = res.recipes;
        this._features = res.features || {};
        this._updateForm?.();
        this._status.replaceChildren();
        this._draw();
      } catch (err) {
        this._status.replaceChildren(this._error(err));
      }
    }

    _draw() {
      const t = this._t;
      const hits = (this._recipes || []).filter((r) => r.title.toLowerCase().includes(this._query));
      this._list.replaceChildren(...hits.map((r) => h("button", { class: "tile", onclick: () => this._open(r) },
        picture(r.image, "pic"),
        h("div", { class: "cap" }, r.title,
          h("div", { class: "muted" }, [r.ready_in_min ? `${r.ready_in_min} ${t.min}` : "", r.status === "draft" ? t.draft : ""]
            .filter(Boolean).join(" · "))))));
      if (!hits.length) this._list.append(h("div", { class: "muted" }, this._query ? t.noHit : t.empty));
    }

    // --- Hinzufügen ---------------------------------------------------------
    _addForm() {
      const t = this._t;
      const text = h("textarea", { "aria-label": t.add, placeholder: t.addHintLink, maxLength: 19000 });
      const tick = h("input", { type: "checkbox" });
      const label = h("label", { class: "tick", hidden: true }, tick, t.toList);
      const box = h("div", { "aria-live": "polite" });
      const say = (cls, ...c) => box.replaceChildren(h("div", { class: `msg ${cls}` }, ...c));
      const mic = h("button", { hidden: true, onclick: () => this._speak(mic, text, say, go) }, t.speak);
      const go = h("button", { class: "main", onclick: async () => {
        const request = text.value.trim();
        if (request.length < 3) { text.focus(); return; }
        [go, mic, text, tick].forEach((e) => { e.disabled = true; });
        say("", t.creating);
        try {
          const res = await this._call("send_recipe", { request });
          const shop = tick.checked;
          text.value = "";
          tick.checked = false;
          say("", h("strong", {}, `„${res.title}“ `), t.created,
            ...(res.warnings || []).map((w) => h("div", { class: "muted", style: "margin-top:6px" }, w)),
            h("div", { class: "row" }, h("button", { onclick: () => this._open({ id: res.recipe_id, title: res.title }) }, t.open)));
          this._load();
          // Auswahl statt alles: nicht dazwischenfunken, wenn gerade etwas offen ist
          if (shop && !this._dialog.open) this._shop({ id: res.recipe_id, title: res.title });
        } catch (err) {
          box.replaceChildren(this._error(err));
        } finally {
          [go, mic, text, tick].forEach((e) => { e.disabled = false; });
        }
      } }, t.create);
      this._updateForm = () => {
        const f = this._features;
        label.style.display = f.shopping_list ? "" : "none";
        mic.style.display = f.speech && f.ai ? "" : "none";
        label.hidden = mic.hidden = false;
        text.placeholder = f.ai ? t.addHint : t.addHintLink;
      };
      label.style.display = mic.style.display = "none";
      return h("div", { class: "add" }, text, h("div", { class: "row" }, label, mic, go), box);
    }

    // Aufnehmen, bis noch einmal getippt wird; der Text landet zum Prüfen im Feld
    async _speak(mic, text, say, go) {
      const t = this._t;
      if (this._recorder) { this._recorder.stop(); return; }
      let stream;
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, echoCancellation: true } });
      } catch { say("error", t.noMic); return; }
      const parts = [];
      const recorder = this._recorder = new MediaRecorder(stream);
      const limit = setTimeout(() => recorder.state !== "inactive" && recorder.stop(), 120000);
      recorder.ondataavailable = (e) => parts.push(e.data);
      recorder.onstop = async () => {
        clearTimeout(limit);
        this._recorder = null;
        stream.getTracks().forEach((track) => track.stop());
        mic.textContent = t.speak;
        mic.classList.remove("rec");
        mic.disabled = true;
        say("", t.hearing);
        try {
          const heard = await this._transcribe(await this._pcm(new Blob(parts, { type: recorder.mimeType })));
          if (!heard) { say("warn", t.nothing); return; }
          text.value = `${text.value.trim()} ${heard}`.trim();
          say("", t.heard);
          text.focus();
        } catch (err) {
          say("error", err?.message || String(err));
        } finally {
          mic.disabled = go.disabled = false;
        }
      };
      recorder.start();
      go.disabled = true;
      mic.textContent = t.stop;
      mic.classList.add("rec");
      say("", t.listening);
    }

    // Spracherkennungen erwarten 16 kHz, mono, 16 Bit
    async _pcm(blob) {
      const context = new (window.AudioContext || window.webkitAudioContext)();
      try {
        const sound = await context.decodeAudioData(await blob.arrayBuffer());
        const off = new OfflineAudioContext(1, Math.max(1, Math.ceil(sound.duration * 16000)), 16000);
        const source = off.createBufferSource();
        source.buffer = sound;
        source.connect(off.destination);
        source.start();
        const data = (await off.startRendering()).getChannelData(0);
        const out = new DataView(new ArrayBuffer(data.length * 2));
        data.forEach((v, i) => out.setInt16(i * 2, Math.max(-1, Math.min(1, v)) * 32767, true));
        return out.buffer;
      } finally {
        context.close();
      }
    }

    async _transcribe(pcm) {
      const path = `/api/stt/${this._features.speech}`;
      const info = await this._hass.fetchWithAuth(path);
      if (!info.ok) throw new Error(this._t.nothing);
      const { languages } = await info.json();
      const wanted = (this._hass.locale?.language || this._hass.language || "en").toLowerCase();
      const language = languages.find((l) => l.toLowerCase() === wanted)
        || languages.find((l) => l.toLowerCase().split(/[-_]/)[0] === wanted.split("-")[0]) || languages[0];
      const res = await this._hass.fetchWithAuth(path, { method: "POST", body: pcm, headers: {
        "X-Speech-Content": `format=wav; codec=pcm; sample_rate=16000; bit_rate=16; channel=1; language=${language}` } });
      if (!res.ok) throw new Error(this._t.nothing);
      return ((await res.json()).text || "").trim();
    }

    // --- Dialog ------------------------------------------------------------
    _show(title, ...content) {
      this._dialog.replaceChildren(
        h("div", { class: "head" }, h("h2", {}, title),
          h("button", { class: "icon", title: this._t.close, "aria-label": this._t.close, onclick: () => this._dialog.close() }, "✕")),
        ...content.flat().filter(Boolean));
      if (!this._dialog.open) this._dialog.showModal();
      this._dialog.scrollTop = 0;
    }

    // Führt aus und zeigt nichts mehr an, wenn inzwischen geschlossen wurde
    async _work(box, buttons, text, action) {
      const run = ++this._run;
      buttons.forEach((b) => { b.disabled = true; });
      box.replaceChildren(h("div", { class: "msg" }, text));
      try {
        const result = await action();
        return run === this._run ? result : null;
      } catch (err) {
        if (run === this._run) box.replaceChildren(this._error(err));
        return null;
      } finally {
        buttons.forEach((b) => { b.disabled = false; });
      }
    }

    async _open(item, notes = []) {
      const box = h("div", { "aria-live": "polite" });
      this._show(item.title, box);
      const full = await this._work(box, [], this._t.loading, () => this._call("get_recipe", { recipe_id: item.id }));
      if (full) this._view(full, notes);
    }

    _setting(s) {
      if (!s) return null;
      const t = this._t;
      if (s.weight !== undefined) return `${t.scale} ${s.weight} g`;
      const m = Math.floor(s.time_s / 60);
      const time = [m && `${m} ${t.min}`, s.time_s % 60 && `${s.time_s % 60} s`].filter(Boolean).join(" ");
      return [time, s.temperature && `${s.temperature} °C`, `${t.setSpeed} ${s.speed}`, s.reverse && t.reverse].filter(Boolean).join(" · ");
    }

    _view(full, notes = []) {
      const t = this._t;
      const r = full.recipe;
      const box = h("div", { "aria-live": "polite" });
      const actions = h("div", { class: "row" },
        this._features?.shopping_list && h("button", { class: "main", onclick: () => this._shop(full) }, t.shop),
        !full.not_editable && h("button", { onclick: () => this._ai(full) }, t.ai),
        !full.not_editable && this._features?.pictures && h("button", { onclick: () => this._pictures(full) }, t.pictures),
        !full.not_editable && h("button", { onclick: () => this._edit(full, r) }, t.edit),
        h("button", { onclick: () => {
          const yes = h("button", { class: "danger", onclick: async () => {
            const done = await this._work(box, [yes], t.saving, () => this._call("delete_recipe", { recipe_id: full.id }));
            if (!done) return;
            this._dialog.close();
            await this._load();
            this._status.replaceChildren(h("div", { class: "msg" }, `„${full.title}“ ${t.deleted}`));
          } }, t.yes);
          box.replaceChildren(h("div", { class: "msg warn" }, t.sure,
            h("div", { class: "row" }, yes, h("button", { onclick: () => box.replaceChildren() }, t.cancel))));
          yes.scrollIntoView({ block: "nearest" });
        } }, t.del));
      const classic = full.classic || [];
      const steps = h("div");
      const create = (label) => !full.not_editable && !full.private && this._features?.ai && h("button", { onclick: async (e) => {
        const res = await this._work(box, [e.currentTarget], t.thinking, () => this._call("create_versions", { recipe_id: full.id }));
        if (res) { this._load(); this._view(res, res.warnings); }
      } }, label);
      const hint = (text, button) => h("div", { class: "msg" }, text, button && h("div", { class: "row", style: "margin-top:8px" }, button));
      const draw = (version) => {
        this._version = version;
        const old = version === "classic";
        const list = old ? classic : r.steps.map((s, n) => ({ ...s, picture: full.pictures?.[n] }));
        steps.replaceChildren(...[
          classic.length > 0 && h("div", { class: "tabs", role: "group", "aria-label": t.version }, ["machine", "classic"].map((v) =>
            h("button", { "aria-pressed": String(v === version), onclick: () => draw(v) }, t[v]))),
          old && full.outdated && hint(t.outdated, create(t.versionsAgain)),
          !old && classic.length > 0 && !r.steps.some((s) => s.setting) && hint(t.noMachine, create(t.versions)),
          !classic.length && create(t.versions) && hint(t.versionsHint, create(t.versions)),
          h("ol", { class: "steps" }, list.map((s) => h("li", {}, h("strong", {}, s.title), " ",
            s.setting && h("span", { class: "badge" }, this._setting(s.setting)), s.text && s.text !== s.title && h("div", {}, s.text),
            s.picture && picture(s.picture, ""))))].filter(Boolean));
      };
      draw(classic.length && this._version === "classic" ? "classic" : "machine");
      this._show(full.title,
        notes.map((n) => h("div", { class: "msg" }, n)),
        full.image && picture(full.image, "pic hero"),
        h("div", { class: "muted", style: "margin-top:8px" },
          [`${r.servings} ${r.serving_unit}`, r.ready_in_min && `${r.ready_in_min} ${t.min}`, full.status === "draft" && t.draft].filter(Boolean).join(" · ")),
        actions, box,
        full.not_editable && h("div", { class: "msg warn" }, full.not_editable),
        h("h3", {}, t.ingredients),
        r.groups.map((g) => [r.groups.length > 1 && h("h4", {}, g.name),
          h("ul", {}, g.ingredients.map((i) => h("li", {}, [i.amount, i.unit, i.name].filter(Boolean).join(" "))))]).flat().filter(Boolean),
        h("h3", {}, t.steps), steps);
    }

    // --- Einkaufsliste: erst auswählen, dann eintragen -----------------------
    async _shop(item) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" });
      this._show(item.title, box);
      const res = await this._work(box, [], t.loading, () => this._call("add_to_shopping_list", { recipe_id: item.id, dry_run: true }));
      if (!res) return;
      const back = h("button", { onclick: () => this._open(item) }, t.back);
      const ticks = res.ingredients.map((i) => h("input", { type: "checkbox", checked: i.selected, onchange: () => count() }));
      const go = h("button", { class: "main", onclick: async () => {
        const selected = res.ingredients.filter((_, n) => ticks[n].checked).map((i) => i.index);
        const done = await this._work(box, [go, back, ...ticks], t.shopping,
          () => this._call("add_to_shopping_list", { recipe_id: item.id, selected }));
        if (done) this._show(item.title, h("div", { class: "msg", role: "status" }, t.shopped(done.items)),
          h("div", { class: "row" }, h("button", { onclick: () => this._dialog.close() }, t.close), h("button", { onclick: () => this._open(item) }, t.open)));
      } });
      const count = () => {
        const n = ticks.filter((x) => x.checked).length;
        go.textContent = t.put(n);
        go.disabled = !n;
      };
      const set = (value) => { ticks.forEach((x) => { x.checked = value; }); count(); };
      box.replaceChildren();
      this._show(item.title, h("h3", {}, t.what), h("div", { class: "muted" }, t.whatHint),
        h("div", { class: "row", style: "margin:12px 0 4px" },
          h("button", { onclick: () => set(true) }, t.all), h("button", { onclick: () => set(false) }, t.noneSel)),
        res.ingredients.map((i, n) => h("label", { class: "choice" }, ticks[n],
          h("span", {}, [i.amount, i.unit, i.name].filter(Boolean).join(" "), i.on_list && h("div", { class: "muted" }, t.onList)))),
        box, h("div", { class: "row" }, go, back));
      count();
    }

    _pictures(full) {
      const t = this._t;
      const input = h("input", { type: "url", value: full.video || "", placeholder: "https://" });
      const box = h("div", { "aria-live": "polite" });
      const back = h("button", { onclick: () => this._open(full) }, t.back);
      const go = h("button", { class: "main", onclick: async () => {
        const url = input.value.trim();
        if (!url) { input.focus(); return; }
        const res = await this._work(box, [go], t.choosing, () => this._call("refresh_pictures", { recipe_id: full.id, url }));
        if (!res) return;
        this._load();
        this._view(res, [`${t.cover(res.cover_changed)} ${t.stepPics(res.step_pictures)}`]);
      } }, t.choose);
      this._show(full.title, h("label", {}, t.videoLink, input), box, h("div", { class: "row" }, go, back));
    }

    async _save(full, recipe, box, buttons) {
      const res = await this._work(box, buttons, this._t.saving,
        () => this._call("update_recipe", { recipe_id: full.id, recipe }));
      if (!res) return;
      this._load();
      this._open({ id: full.id, title: res.title }, [res.changes.length ? this._t.saved : this._t.noChange, ...res.warnings]);
    }

    _ai(full, wish = "") {
      const t = this._t;
      const input = h("textarea", { value: wish, placeholder: t.wishHint, maxLength: 1000 });
      const box = h("div", { "aria-live": "polite" });
      const go = h("button", { class: "main", onclick: async () => {
        const text = input.value.trim();
        if (!text) { input.focus(); return; }
        const res = await this._work(box, [go], t.thinking,
          () => this._call("suggest_recipe_change", { recipe_id: full.id, instruction: text }));
        if (res) this._proposal(full, res, text);
      } }, t.suggest);
      this._show(full.title, h("label", {}, t.wish, input), box,
        h("div", { class: "row" }, go, h("button", { onclick: () => this._open(full) }, t.back)));
      input.focus();
    }

    _proposal(full, res, wish) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" });
      const some = res.changes.length > 0;
      const apply = h("button", { class: "main", onclick: () => this._save(full, res.recipe, box, [apply]) }, t.apply);
      this._show(full.title, h("h3", {}, some ? t.proposal : t.noChange),
        some && h("ul", {}, res.changes.map((c) => h("li", {}, c))),
        res.warnings.map((w) => h("div", { class: "msg warn" }, w)),
        some && h("div", { class: "muted", style: "margin-top:8px" }, t.check), box,
        h("div", { class: "row" }, some && apply,
          some && h("button", { onclick: () => this._edit(full, res.recipe) }, t.adjust),
          h("button", { onclick: () => this._ai(full, wish) }, t.retry),
          h("button", { onclick: () => this._open(full) }, t.cancel)));
    }

    _edit(full, start) {
      const t = this._t;
      const r = JSON.parse(JSON.stringify(start));
      const field = (label, obj, key, props = {}) => h("label", {}, label,
        h(props.multi ? "textarea" : "input", {
          // textarea.type ist schreibgeschützt und wirft im Modul-Modus
          ...(props.multi ? {} : { type: props.number ? "number" : "text" }), value: obj[key] ?? "", ...(props.max ? { maxLength: props.max } : {}),
          ...(props.number ? { min: props.number[0], max: props.number[1], inputMode: "numeric" } : {}),
          oninput: (e) => { obj[key] = props.number ? Number(e.target.value) : e.target.value; },
        }));
      const body = h("div");
      const box = h("div", { "aria-live": "polite" });
      const draw = () => body.replaceChildren(
        h("h3", {}, t.ingredients),
        ...r.groups.flatMap((g) => [
          r.groups.length > 1 && h("h4", {}, g.name),
          ...g.ingredients.map((i, n) => h("div", { class: "ing" },
            ...[["amount", t.amount], ["unit", t.unit], ["name", t.ingredient]].map(([k, label]) => h("input", {
              value: i[k] ?? "", placeholder: label, "aria-label": label, oninput: (e) => { i[k] = e.target.value; } })),
            h("button", { class: "icon", title: t.remove, "aria-label": `${t.remove}: ${i.name}`,
              onclick: () => { g.ingredients.splice(n, 1); draw(); } }, "✕"))),
          h("div", { class: "row", style: "margin-top:8px" }, h("button", {
            onclick: () => { g.ingredients.push({ amount: "", unit: "", name: "" }); draw(); } }, `+ ${t.addIng}`)),
        ].filter(Boolean)),
        h("h3", {}, t.steps),
        ...r.steps.map((s, n) => {
          const kind = !s.setting ? "none" : s.setting.weight !== undefined ? "scale" : "cook";
          return h("div", { class: "box" },
            h("div", { class: "head" }, h("strong", { style: "flex:1" }, `${t.step} ${n + 1}`),
              h("button", { class: "icon", title: t.remove, "aria-label": `${t.remove}: ${t.step} ${n + 1}`,
                onclick: () => { r.steps.splice(n, 1); draw(); } }, "✕")),
            field(t.name, s, "title", { max: 80 }), field(t.text, s, "text", { multi: true }),
            h("div", { class: "fields" },
              h("label", {}, t.kind, h("select", { onchange: (e) => {
                s.setting = { none: null, scale: { weight: 0 }, cook: { time_s: 0, temperature: 0, speed: 1, reverse: false } }[e.target.value];
                draw();
              } }, ["none", "cook", "scale"].map((k) => h("option", { value: k, selected: k === kind }, t[k])))),
              kind === "scale" && field(t.weight, s.setting, "weight", { number: [0, 5000] }),
              kind === "cook" && field(t.time, s.setting, "time_s", { number: [0, 43200] }),
              kind === "cook" && field(t.temp, s.setting, "temperature", { number: [0, 130] }),
              kind === "cook" && field(t.speed, s.setting, "speed", { number: [0, 10] }),
              kind === "cook" && h("label", {}, t.reverse, h("div", {}, h("input", {
                type: "checkbox", checked: s.setting.reverse, onchange: (e) => { s.setting.reverse = e.target.checked; } })))));
        }),
        h("div", { class: "row" }, h("button", {
          onclick: () => { r.steps.push({ title: "", text: "", setting: null }); draw(); } }, `+ ${t.addStep}`)));
      draw();
      const save = h("button", { class: "main", onclick: () => {
        // leere neue Zeilen nicht als Fehler melden
        r.groups.forEach((g) => { g.ingredients = g.ingredients.filter((i) => i.name || i.amount || i.unit); });
        this._save(full, r, box, [save]);
      } }, t.save);
      this._show(t.edit, field(t.name, r, "title", { max: 80 }),
        h("div", { class: "fields" }, field(t.servings, r, "servings", { number: [1, 100] }),
          field(t.prep, r, "preparation_min", { number: [0, 10000] }), field(t.ready, r, "ready_in_min", { number: [0, 10000] })),
        body, box, h("div", { class: "row" }, save, h("button", { onclick: () => this._open(full) }, t.cancel)));
    }
  }

  customElements.define(TAG, RecipesCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: TAG, name: "Monsieur Cuisine: Meine Rezepte",
    description: "Rezepte hinzufügen (Link, Text oder Sprache), ansehen, bearbeiten, per KI ändern und löschen." });
})();
