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
      ingredients: "Zutaten", steps: "Schritte", edit: "Bearbeiten", ai: "Mit KI ändern", addSet: "Maschinenstufen ergänzen", del: "Löschen",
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
    },
    en: {
      title: "My recipes", search: "Search", reload: "Reload", empty: "No recipes yet.",
      noHit: "No recipe found.", loading: "Loading …", draft: "Draft", min: "min", close: "Close", back: "Back",
      ingredients: "Ingredients", steps: "Steps", edit: "Edit", ai: "Change with AI", addSet: "Add machine settings", del: "Delete",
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
    dialog .hero { border-radius: 14px; max-height: 260px; }
    ul, ol { margin: 0; padding-left: 22px; } li { margin: 6px 0; overflow-wrap: anywhere; }
    .badge { display: inline-block; padding: 2px 8px; border-radius: 8px; font-size: .85rem; background: var(--secondary-background-color); }
    label { display: block; font-size: .85rem; color: var(--secondary-text-color); }
    input, textarea, select { width: 100%; min-height: 44px; font: inherit; font-size: 1rem; padding: 8px 10px; margin-top: 2px;
      border-radius: 10px; border: 1px solid var(--divider-color); background: var(--secondary-background-color); color: var(--primary-text-color); }
    input[type=checkbox] { width: 24px; min-height: 24px; }
    textarea { min-height: 88px; resize: vertical; }
    .fields { display: grid; gap: 8px; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); margin-top: 8px; }
    .ing { display: grid; gap: 6px; grid-template-columns: 70px 90px 1fr 44px; margin-top: 6px; }
    .box { padding: 12px; margin-top: 10px; border: 1px solid var(--divider-color); border-radius: 12px; }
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
  const picture = (url, cls) => (/^https:\/\//.test(url || "")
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
        this._recipes = (await this._call("list_recipes")).recipes;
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
        !full.not_editable && h("button", { class: "main", onclick: () => this._ai(full) }, t.ai),
        !full.not_editable && !r.steps.some((s) => s.setting && s.setting.weight === undefined)
          && h("button", { onclick: async (e) => {
            const res = await this._work(box, [e.currentTarget], t.thinking,
              () => this._call("suggest_recipe_change", { recipe_id: full.id, add_settings: true }));
            if (res) this._proposal(full, res, "");
          } }, t.addSet),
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
        h("h3", {}, t.steps),
        h("ol", {}, r.steps.map((s) => h("li", {}, h("strong", {}, s.title), " ",
          s.setting && h("span", { class: "badge" }, this._setting(s.setting)), s.text && h("div", {}, s.text)))));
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
    description: "Eigene Rezepte ansehen, bearbeiten, per KI ändern und löschen." });
})();
