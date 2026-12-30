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
      shoot: "Kamera", pickPicture: "Bild wählen", photoWish: "Wunsch zum Foto (freiwillig), z. B. „ohne Paprika“", photos: (n) => (n === 1 ? "1 Foto" : `${n} Fotos`), dropPhoto: "Foto entfernen", max6p: "Höchstens sechs Fotos auf einmal.", badPhoto: "Das Foto ließ sich nicht hochladen.",
      seeing: "Die Fotos werden angesehen. Das dauert meist unter einer Minute …", seen: "Das habe ich erkannt", seenHint: "Bitte kurz prüfen. Eingetragen wird nur, was angehakt ist.", seenNone: "Auf dem Foto habe ich keine Lebensmittel erkannt. Am besten näher ran und bei gutem Licht.",
      printed: "Datum gelesen", guessedDate: "geschätzt", alreadyThere: "steht schon im Vorrat", enterN: (n) => `${n} eintragen`, fridgeLook: "Kühlschrank ansehen",
      shelf: "Haltbarkeiten", shelfHint: "Tage ab dem Eintragen. 0 heißt: hält monatelang, kein Datum. Ein Datum von der Packung geht immer vor.", shelfOwn: "Von dir festgelegt", shelfLearned: "Dazugelernt", shelfAll: "Eingebaute Richtwerte", shelfGeneral: "Allgemein", shelfFind: "Lebensmittel suchen", shelfNew: "Neues Lebensmittel", daysUnit: "Tage", reset: "Zurücksetzen", standard: (n) => `Standard: ${n}`, byYou: "aus deiner Korrektur", byAi: "von der KI geschätzt", quick: "verdirbt schnell", showAll: (n) => `Alle ${n} anzeigen`, storedOk: "Gespeichert.",
      special: { frozen: "Tiefgekühltes", opened: "Angebrochenes höchstens", cooked: "Gekochtes und Reste", soon: "Als bald fällig melden, so viele Tage vorher" },
      pantry: "Vorrat", pantryHint: "z. B. 3 Tomaten, Milch bis 5.1.", enter: "Eintragen", putTitle: "In den Vorrat", pantryEmpty: "Noch nichts eingetragen.", noDate: "ohne Datum", keeps: "lange haltbar",
      guessing: "wird geschätzt …", left: (n, about) => (n < 0 && about ? "bitte prüfen" : n < -1 ? `seit ${-n} Tagen abgelaufen` : n === -1 ? "gestern abgelaufen" : n === 0 ? "heute" : n === 1 ? "morgen" : `noch ${about ? "ca. " : ""}${n} Tage`), until: "bis",
      onPack: "Richtwert. Steht auf der Packung ein Datum, gilt das.", askAi: "Kenne ich noch nicht. Die KI schätzt nach dem Eintragen.", setLater: "Kenne ich nicht. Du kannst danach ein Datum setzen.",
      usedUp: "Aufgebraucht", rebuy: "Aufgebraucht und nachkaufen", rebought: (x) => `„${x}“ steht auf der Einkaufsliste.`, usedNow: (x) => `„${x}“ ist raus.`, undo: "Rückgängig", cookWith: "Rezepte damit",
      bestBefore: "Haltbar bis", added: (x) => `Eingetragen: ${x}`, moreItems: (n) => `+ ${n} weitere`, pantrySetup: "Bitte in den Einstellungen der Integration eine Vorratsliste auswählen.",
      title: "Meine Rezepte", search: "Suchen", reload: "Neu laden", empty: "Noch keine Rezepte vorhanden.",
      noHit: "Kein Rezept gefunden.", loading: "Lädt …", draft: "Entwurf", min: "Min.", close: "Schließen", back: "Zurück",
      ingredients: "Zutaten", steps: "Schritte", edit: "Bearbeiten", ai: "Mit KI ändern", del: "Löschen",
      wish: "Was soll geändert werden?", wishHint: "z. B. „für 2 Personen“ oder „ohne Nüsse“",
      suggest: "Vorschlag erstellen", thinking: "Die KI arbeitet, das kann eine Minute dauern …",
      proposal: "Diese Änderungen schlägt die KI vor", noChange: "Nichts geändert.", apply: "Übernehmen",
      retry: "Anders formulieren", save: "Speichern", saving: "Speichert …", saved: "Gespeichert.",
      sure: "Dieses Rezept wirklich löschen? Es verschwindet auch von der Maschine.", yes: "Ja, löschen",
      cancel: "Abbrechen", name: "Titel", servings: "Portionen", prep: "Vorbereitung (Min.)", total: "Gesamtzeit (Min.)",
      amount: "Menge", unit: "Einheit", ingredient: "Zutat", addIng: "Zutat hinzufügen", addStep: "Schritt hinzufügen",
      remove: "Entfernen", step: "Schritt", text: "Beschreibung", kind: "Maschine", none: "Ohne Maschine",
      machineStep: "Kochen/Mixen", scale: "Waage", time: "Zeit (Sek.)", temp: "Temperatur (°C)", speed: "Stufe",
      reverse: "Linkslauf", weight: "Gewicht (g)", setSpeed: "Stufe", deleted: "gelöscht.",
      adjust: "Vorschlag selbst anpassen", check: "Bitte vor dem Kochen prüfen.",
      add: "Rezept hinzufügen", addHint: "Link einfügen, gern mit Wunsch dahinter wie „ohne Paprika“ oder „Tofu statt Hack“. Oder ein Rezept hineinkopieren oder beschreiben, was du kochen möchtest …",
      addHintLink: "Link zu einem Rezept einfügen …", create: "Hinzufügen",
      creating: "Das Rezept wird gelesen und gespeichert. Bei Videos und Wünschen kann das ein paar Minuten dauern.",
      created: "ist jetzt in deinen Rezepten.", open: "Ansehen", toList: "Zutaten auf die Einkaufsliste",
      shop: "Auf die Einkaufsliste", shopping: "Zutaten werden eingetragen …",
      shopped: (n) => (n ? `${n} Artikel auf der Einkaufsliste ergänzt.` : "Alles steht schon auf der Einkaufsliste."),
      speak: "Sprechen", stop: "Fertig", listening: "Ich höre zu … Tippe auf „Fertig“, wenn du alles gesagt hast.",
      hearing: "Aufnahme wird verstanden …", heard: "Bitte kurz prüfen und bei Bedarf verbessern, dann auf „Hinzufügen“ tippen.",
      nothing: "Ich habe nichts verstanden. Bitte noch einmal versuchen.",
      video: "Video ansehen", original: "Original öffnen", noClip: "Das Video ist nicht gespeichert. Es lässt sich über „Bilder aus Video“ nachladen.",
      cook: "Kochanleitung starten", resume: "Weiterkochen", ready2: "Alles bereitlegen", start: "Los geht’s", next: "Weiter", prev: "Zurück",
      finish: "Fertig", done: "Guten Appetit!", doneHint: "Alle Schritte sind geschafft.", of: "von", quit: "Kochmodus beenden", need: "Dafür brauchst du",
      timer: "Timer", timerDone: "Zeit ist um", stopIt: "Ausschalten", cancelTimer: "Timer abbrechen", h: "Std.", sec: "Sek.",
      fry: (f, v) => `${f.name} einstellen${v}`, frySet: (v) => `Eingestellt${v}`, frying: "Wird eingestellt … Ist das Gerät nicht erreichbar, startet zuerst die Steckdose neu. Das kann anderthalb Minuten dauern.",
      ready: { air_fryer: "Ist der Korb gefüllt und eingesetzt?", kettle: "Ist genug Wasser drin und steht der Wasserkocher auf der Station?", oven: "Ist der Backofen leer und zu?", other: "Ist das Gerät bereit?" },
      volume: (x) => `Du brauchst ${x} Wasser.`, fryStart: "Jetzt starten", fryRuns: (n) => `${n} läuft.`, fryHand: "Bitte am Gerät starten.", guess: "Richtwert",
      jobs: "In Arbeit", again: "Erneut versuchen", drop: "Entfernen", halt: "Abbrechen", dropSure: "Noch einmal tippen zum Abbrechen", failed: "Fehlgeschlagen",
      queued: "Wird unten verarbeitet. Du kannst schon das nächste Rezept hinzufügen.", since: (n) => (n < 1 ? "gerade eben" : `seit ${n} Min.`),
      stages: { photo: "Foto wird gelesen", waiting: "Wartet", reading: "Rezept wird gelesen", video: "Video wird ausgewertet", creating: "Rezept wird geschrieben", wish: "Änderungswunsch wird eingearbeitet", writing: "Mengen und Maschinenschritte werden geschrieben", saving: "Wird gespeichert" },
      wake: "Küchenmaschine wecken", waking: "Der Strom wird kurz unterbrochen, dann startet die Maschine. Das dauert etwa eine Minute …", awake: "Die Küchenmaschine ist bereit.",
      plan: "Einplanen", planTitle: "Essensplan", todayPlan: "Heute geplant", nothingToday: "Für heute ist nichts geplant.", nothingWeek: "In den nächsten Tagen ist nichts geplant.",
      addMeal: "Mahlzeit einplanen", which: "Für welchen Tag?", otherDay: "Anderer Tag", today: "Heute", tomorrow: "Morgen", meal: "Was gibt es?", mealHint: "Rezept suchen oder etwas anderes eintragen …",
      mealOnly: "Rezept suchen …", asText: (x) => `„${x}“ eintragen`, planned: (d) => `Eingeplant für ${d}.`, synced: "Steht auch im Wochenplaner der Küchenmaschine.", planning: "Wird eingeplant …",
      unplan: "Aus dem Plan nehmen", unplanSure: "Noch einmal tippen zum Entfernen", cookNow: "Kochen",
      what2: "Was kann ich kochen?", addIngr: "Zutat eingeben …", findIt: "Rezepte suchen", finding: "Deine Rezepte und der Monsieur-Cuisine-Katalog werden durchsucht …",
      ownHits: "Deine Rezepte", catHits: "Aus dem Monsieur-Cuisine-Katalog", noOwn: "Keines deiner Rezepte passt.", noCat: "Nichts Passendes gefunden.", usesIt: "Verbraucht", missing: (n, x) => (n ? `Fehlt noch: ${x}` : "Alles da."), more: (n) => ` und ${n} weitere`,
      invent: "Neues Rezept erfinden", inventHint: "Die KI denkt sich etwas mit diesen Zutaten aus und speichert es bei deinen Rezepten. Das dauert einige Minuten.", inventWish: (x) => `Ein Gericht, das diese Zutaten aufbraucht: ${x}`,
      soon: "Bald aufbrauchen", inDays: (n) => (n < 0 ? "abgelaufen" : n === 0 ? "heute" : n === 1 ? "morgen" : `${n} Tage`), pickIngr: "Bitte mindestens eine Zutat wählen.", max6: "Höchstens sechs Zutaten auf einmal.",
      inCatalog: (x) => `Im Katalog nach „${x}“ suchen`, searchIngr: "Name oder Zutat suchen", website: "Auf der Website öffnen", official: "Koch-Team", reviews: (r, n) => `★ ${String(r).replace(".", ",")} (${n})`,
      instead: (f, v) => `Statt Backofen: ${f.name}${v}`, converted: (o) => `Umgerechnet aus ${o.temperature} °C, ${o.minutes} Min. im Backofen, also ein Richtwert. Passt es nicht nebeneinander in den Korb, in Portionen garen. Kurz vor Schluss nachsehen.`,
      machine: "Küchenmaschine", classic: "Klassisch", version: "Version",
      versions: "Zweite Version erstellen", versionsHint: "Dieses Rezept gibt es erst in einer Version.",
      versionsAgain: "Klassische Version erneuern", outdated: "Die Zutaten wurden geändert, die klassische Version passt vielleicht nicht mehr.",
      rewrite: "Maschinenversion neu schreiben",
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
      shoot: "Camera", pickPicture: "Choose picture", photoWish: "Wish for the photo (optional), e.g. “without peppers”", photos: (n) => (n === 1 ? "1 photo" : `${n} photos`), dropPhoto: "Remove photo", max6p: "Six photos at most.", badPhoto: "The photo could not be uploaded.",
      seeing: "Looking at the photos. This usually takes less than a minute …", seen: "This is what I found", seenHint: "Please check. Only ticked items are added.", seenNone: "I could not see any food in the photo. Try closer up and in good light.",
      printed: "date read", guessedDate: "estimated", alreadyThere: "already in the pantry", enterN: (n) => `Add ${n}`, fridgeLook: "Look into the fridge",
      shelf: "Shelf lives", shelfHint: "Days from adding. 0 means: keeps for months, no date. A date on the package always wins.", shelfOwn: "Set by you", shelfLearned: "Learned", shelfAll: "Built-in guide values", shelfGeneral: "General", shelfFind: "Search food", shelfNew: "New food", daysUnit: "days", reset: "Reset", standard: (n) => `Default: ${n}`, byYou: "from your correction", byAi: "estimated by the AI", quick: "spoils quickly", showAll: (n) => `Show all ${n}`, storedOk: "Saved.",
      special: { frozen: "Frozen food", opened: "Opened food, at most", cooked: "Cooked food and leftovers", soon: "Report as due soon, this many days ahead" },
      pantry: "Pantry", pantryHint: "e.g. 3 tomatoes, milk until 5.1.", enter: "Add", putTitle: "Add to pantry", pantryEmpty: "Nothing added yet.", noDate: "no date", keeps: "keeps for long",
      guessing: "being estimated …", left: (n, about) => (n < 0 && about ? "please check" : n < -1 ? `expired ${-n} days ago` : n === -1 ? "expired yesterday" : n === 0 ? "today" : n === 1 ? "tomorrow" : `${about ? "about " : ""}${n} days left`), until: "until",
      onPack: "Guide value. A date on the package takes precedence.", askAi: "I don’t know this one yet. The AI estimates it after adding.", setLater: "I don’t know this one. You can set a date afterwards.",
      usedUp: "Used up", rebuy: "Used up, buy again", rebought: (x) => `“${x}” is on the shopping list.`, usedNow: (x) => `“${x}” removed.`, undo: "Undo", cookWith: "Recipes with it",
      bestBefore: "Best before", added: (x) => `Added: ${x}`, moreItems: (n) => `+ ${n} more`, pantrySetup: "Please choose a pantry list in the integration’s options.",
      title: "My recipes", search: "Search", reload: "Reload", empty: "No recipes yet.",
      noHit: "No recipe found.", loading: "Loading …", draft: "Draft", min: "min", close: "Close", back: "Back",
      ingredients: "Ingredients", steps: "Steps", edit: "Edit", ai: "Change with AI", del: "Delete",
      wish: "What should be changed?", wishHint: "e.g. “for 2 people” or “without nuts”",
      suggest: "Create suggestion", thinking: "The AI is working, this can take a minute …",
      proposal: "The AI suggests these changes", noChange: "Nothing changed.", apply: "Apply",
      retry: "Rephrase", save: "Save", saving: "Saving …", saved: "Saved.",
      sure: "Really delete this recipe? It also disappears from the machine.", yes: "Yes, delete",
      cancel: "Cancel", name: "Title", servings: "Servings", prep: "Preparation (min)", total: "Total time (min)",
      amount: "Amount", unit: "Unit", ingredient: "Ingredient", addIng: "Add ingredient", addStep: "Add step",
      remove: "Remove", step: "Step", text: "Description", kind: "Machine", none: "No machine",
      machineStep: "Cook/mix", scale: "Scale", time: "Time (sec)", temp: "Temperature (°C)", speed: "Speed",
      reverse: "Reverse", weight: "Weight (g)", setSpeed: "speed", deleted: "deleted.",
      adjust: "Adjust suggestion myself", check: "Please check before cooking.",
      add: "Add recipe", addHint: "Paste a link, with a wish after it if you like, such as “without peppers” or “tofu instead of mince”. Or paste a recipe or describe what you would like to cook …",
      addHintLink: "Paste a link to a recipe …", create: "Add",
      creating: "Reading and saving the recipe. Videos and wishes can take a few minutes.",
      created: "is now in your recipes.", open: "View", toList: "Put ingredients on the shopping list",
      shop: "Add to shopping list", shopping: "Adding ingredients …",
      shopped: (n) => (n ? `${n} shopping list items updated.` : "Everything is already on the shopping list."),
      speak: "Speak", stop: "Done", listening: "Listening … Tap “Done” when you are finished.",
      hearing: "Understanding the recording …", heard: "Please check and correct if needed, then tap “Add”.",
      nothing: "I did not understand anything. Please try again.",
      video: "Watch video", original: "Open original", noClip: "The video is not saved. You can load it with “Pictures from video”.",
      cook: "Start cooking guide", resume: "Continue cooking", ready2: "Get everything ready", start: "Let’s go", next: "Next", prev: "Back",
      finish: "Finish", done: "Enjoy your meal!", doneHint: "All steps are done.", of: "of", quit: "Leave cooking mode", need: "You need",
      timer: "Timer", timerDone: "Time is up", stopIt: "Turn off", cancelTimer: "Cancel timer", h: "h", sec: "sec",
      fry: (f, v) => `Set ${f.name}${v}`, frySet: (v) => `Set${v}`, frying: "Setting … If the appliance cannot be reached, its plug is restarted first. This can take a minute and a half.",
      ready: { air_fryer: "Is the basket filled and in place?", kettle: "Is there enough water, and is the kettle on its base?", oven: "Is the oven empty and closed?", other: "Is the appliance ready?" },
      volume: (x) => `You need ${x} of water.`, fryStart: "Start now", fryRuns: (n) => `${n} is running.`, fryHand: "Please start it at the device.", guess: "Estimate",
      jobs: "In progress", again: "Try again", drop: "Remove", halt: "Cancel", dropSure: "Tap again to cancel", failed: "Failed",
      queued: "Processing below. You can already add the next recipe.", since: (n) => (n < 1 ? "just now" : `for ${n} min`),
      stages: { photo: "Reading the photo", waiting: "Waiting", reading: "Reading the recipe", video: "Analysing the video", creating: "Writing the recipe", wish: "Applying your change", writing: "Writing amounts and machine steps", saving: "Saving" },
      wake: "Wake the machine", waking: "Power is cut briefly, then the machine starts. This takes about a minute …", awake: "The machine is ready.",
      plan: "Plan", planTitle: "Meal plan", todayPlan: "Planned today", nothingToday: "Nothing planned for today.", nothingWeek: "Nothing planned for the next days.",
      addMeal: "Plan a meal", which: "For which day?", otherDay: "Other day", today: "Today", tomorrow: "Tomorrow", meal: "What are you having?", mealHint: "Search a recipe or enter something else …",
      mealOnly: "Search a recipe …", asText: (x) => `Enter “${x}”`, planned: (d) => `Planned for ${d}.`, synced: "Also in the weekly planner of the machine.", planning: "Planning …",
      unplan: "Remove from plan", unplanSure: "Tap again to remove", cookNow: "Cook",
      what2: "What can I cook?", addIngr: "Enter an ingredient …", findIt: "Find recipes", finding: "Searching your recipes and the Monsieur Cuisine catalog …",
      ownHits: "Your recipes", catHits: "From the Monsieur Cuisine catalog", noOwn: "None of your recipes fits.", noCat: "Nothing suitable found.", usesIt: "Uses", missing: (n, x) => (n ? `Still needed: ${x}` : "You have everything."), more: (n) => ` and ${n} more`,
      invent: "Invent a new recipe", inventHint: "The AI makes something up with these ingredients and saves it to your recipes. This takes a few minutes.", inventWish: (x) => `A dish that uses up these ingredients: ${x}`,
      soon: "Use up soon", inDays: (n) => (n < 0 ? "expired" : n === 0 ? "today" : n === 1 ? "tomorrow" : `${n} days`), pickIngr: "Please choose at least one ingredient.", max6: "Six ingredients at most.",
      inCatalog: (x) => `Search the catalog for “${x}”`, searchIngr: "Search name or ingredient", website: "Open on the website", official: "Chef team", reviews: (r, n) => `★ ${r} (${n})`,
      instead: (f, v) => `Instead of the oven: ${f.name}${v}`, converted: (o) => `Converted from ${o.temperature} °C, ${o.minutes} min in the oven, so this is an estimate. If it does not fit side by side, cook in batches. Check shortly before the end.`,
      machine: "Machine", classic: "Classic", version: "Version",
      versions: "Create second version", versionsHint: "This recipe has only one version so far.",
      versionsAgain: "Renew classic version", outdated: "The ingredients have changed, the classic version may no longer fit.",
      rewrite: "Rewrite machine version",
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
    .fry { margin: 8px 0; }
    .plan:not(:empty) { margin-bottom: 16px; }
    .jobs { margin: 0 0 16px; }
    .job { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; padding: 10px 12px; margin-top: 8px; border-radius: 12px; background: var(--secondary-background-color); border-left: 4px solid var(--primary-color); }
    .job.failed { border-left-color: var(--error-color); }
    .job > div { flex: 1 1 220px; min-width: 0; overflow-wrap: anywhere; }
    .job .row { flex: 0 1 auto; margin: 0; }
    .food { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(min(100%, 190px), 1fr)); }
    .food button { display: flex; flex-direction: column; justify-content: center; align-items: flex-start; gap: 1px; min-width: 0; min-height: 52px; padding: 6px 12px; text-align: left; border-left: 4px solid var(--success-color, #43a047); }
    .food button.soon { border-left-color: var(--warning-color, #ffa600); }
    .food button.over { border-left-color: var(--error-color); }
    .food button.none { border-left-color: var(--divider-color); }
    .food strong { max-width: 100%; font-weight: 500; line-height: 1.25; overflow-wrap: anywhere; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .food small, .guessed small { color: var(--secondary-text-color); font-size: .85rem; }
    .guessed { display: flex; flex-wrap: wrap; gap: 4px 16px; padding: 8px 2px 0; }
    .put { display: flex; flex-wrap: wrap; gap: 8px; }
    .put input { flex: 1 1 180px; width: auto; margin: 0; }
    .shots { display: flex; flex-wrap: wrap; gap: 8px; }
    .shots:not(:empty) { margin-top: 10px; }
    .shots button { position: relative; padding: 0; width: 76px; height: 76px; overflow: hidden; }
    .shots img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .shots span { position: absolute; top: 2px; right: 2px; width: 24px; height: 24px; line-height: 24px; text-align: center; border-radius: 50%; background: rgba(0, 0, 0, .65); color: #fff; font-size: .8rem; }
    .found { display: grid; grid-template-columns: auto minmax(0, 1fr) 150px; gap: 4px 10px; align-items: center; padding: 8px 0; border-bottom: 1px solid var(--divider-color); }
    .found input { margin: 0; }
    .found small { grid-column: 2 / -1; color: var(--secondary-text-color); }
    .life { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; padding: 6px 0; border-bottom: 1px solid var(--divider-color); }
    .life > span:first-child { flex: 1 1 150px; min-width: 0; overflow-wrap: anywhere; }
    .life small { display: block; color: var(--secondary-text-color); font-size: .85rem; }
    .life input { width: 84px; margin: 0; text-align: right; }
    .life button { padding: 6px 10px; }
    @media (max-width: 480px) { .found { grid-template-columns: auto 1fr; } .found input[type=date] { grid-column: 2; } }
    .spin { flex: none; width: 20px; height: 20px; border-radius: 50%; border: 3px solid var(--divider-color); border-top-color: var(--primary-color); animation: spin 1s linear infinite; }
    .waiting .spin { animation: none; border-top-color: var(--divider-color); }
    @keyframes spin { to { transform: rotate(1turn); } }
    @media (prefers-reduced-motion: reduce) { .spin { animation-duration: 4s; } }
    .meal { display: flex; align-items: center; gap: 10px; padding: 6px 0; border-bottom: 1px solid var(--divider-color); }
    .meal > img, .meal > div:empty { flex: none; width: 56px; height: 44px; object-fit: cover; border-radius: 10px; background: var(--divider-color); }
    .meal.big > img { width: 92px; height: 72px; }
    .meal .name { flex: 1; min-width: 0; text-align: left; background: none; border-color: transparent; padding: 6px 4px; overflow-wrap: anywhere; }
    .meal.big .name { font-size: 1.1rem; font-weight: 500; }
    .meal .when { flex: none; width: 84px; color: var(--secondary-text-color); font-size: .9rem; }
    .meal > button:not(.name) { flex: none; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 12px; }
    .chips button { min-height: 44px; padding: 6px 14px; border-radius: 22px; }
    .chips button[aria-pressed=true] { background: var(--primary-color); border-color: transparent; color: var(--text-primary-color, #fff); }
    .chips small { opacity: .8; }
    .hit .name small { display: block; font-size: .85rem; font-weight: 400; color: var(--secondary-text-color); }
    .hit > img { width: 92px; height: 72px; }
    .days { display: grid; gap: 8px; grid-template-columns: repeat(auto-fill, minmax(120px, 1fr)); }
    .days button { min-height: 56px; }
    .guide .fry button { font-size: 1.1em; min-height: 56px; }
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
    dialog.cook { width: 100vw; height: 100dvh; max-width: none; max-height: none; margin: 0; padding: 0; border-radius: 0; overflow: hidden; container-type: size; }
    .guide { height: 100%; display: grid; grid-template-rows: auto auto 1fr auto auto; --s: clamp(16px, 3.2cqmin, 40px); font-size: var(--s); }
    .guide header { display: flex; align-items: center; gap: 1em; padding: .8em 1.2em; }
    .guide header div { flex: 1; min-width: 0; overflow-wrap: anywhere; }
    .film { display: block; width: 100%; max-height: 70vh; border-radius: 14px; background: #000; }
    .guide .film { max-height: none; height: 100%; min-height: 0; flex: 1; object-fit: contain; }
    a.button { display: inline-flex; align-items: center; min-height: 44px; padding: 8px 14px; border-radius: 12px; text-decoration: none;
      border: 1px solid var(--divider-color); background: var(--secondary-background-color); color: var(--primary-text-color); }
    .guide header strong { font-weight: 500; }
    .guide .muted { font-size: .85em; }
    .guide button { font-size: 1em; min-height: 3em; min-width: 3em; border-radius: .9em; padding: .5em 1.2em; }
    .bar { display: flex; gap: 6px; padding: 0 1.2em; }
    .bar i { flex: 1; height: 8px; border-radius: 4px; background: var(--divider-color); }
    .bar i.on { background: var(--primary-color); }
    .page { min-height: 0; overflow: auto; overscroll-behavior: contain; padding: 1.2em; display: flex; flex-direction: column; gap: 1.2em; }
    .page > img { flex: 0 1 auto; min-height: 0; max-width: 100%; max-height: 46cqh; margin: 0 auto; object-fit: contain; border-radius: .8em; }
    .page .words { flex: 1; display: flex; flex-direction: column; gap: 1em; justify-content: safe center; }
    .page h1 { margin: 0; font-size: 1.7em; line-height: 1.2; font-weight: 600; text-wrap: balance; overflow-wrap: anywhere; }
    .page p { margin: 0; font-size: 1.35em; line-height: 1.5; max-width: 34em; overflow-wrap: anywhere; }
    .facts { display: flex; flex-wrap: wrap; gap: .7em; }
    .fact { display: inline-flex; align-items: center; gap: .5em; padding: .5em 1em; min-height: 3em; border-radius: .9em; font-size: 1.25em; font-weight: 600;
      background: var(--secondary-background-color); font-variant-numeric: tabular-nums; }
    .guide .fact.time { font-size: 1.25em; min-height: 3em; background: transparent; border: 2px solid var(--primary-color); color: inherit; font-weight: 600; }
    .fact ha-icon { --mdc-icon-size: 1.4em; }
    .need { padding: .9em 1.1em; border-radius: .9em; background: var(--secondary-background-color); }
    .need ul { list-style: none; padding: 0; display: flex; flex-wrap: wrap; gap: .2em 1.6em; font-size: 1.15em; }
    .need li { margin: .2em 0; }
    .lay { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 15em), 1fr)); gap: 0 1.5em; }
    .lay .choice { font-size: 1.1em; min-height: 3em; }
    .lay .choice:has(:checked) span { opacity: .5; text-decoration: line-through; }
    .clocks { display: flex; flex-wrap: wrap; gap: .6em; padding: 0 1.2em; }
    .clocks:empty { display: none; }
    .clocks button { display: flex; gap: .6em; align-items: center; margin-top: .6em; font-variant-numeric: tabular-nums; border: 2px solid var(--primary-color); }
    .clocks button.over { background: var(--error-color); border-color: transparent; color: #fff; }
    .guide footer { display: flex; gap: 1em; padding: 1em 1.2em max(1em, env(safe-area-inset-bottom)); }
    .guide footer button { flex: 1; min-height: 3.6em; font-size: 1.15em; font-weight: 600; }
    .guide footer button.main { flex: 2; }
    @container (min-aspect-ratio: 5/4) { .guide { --s: clamp(15px, 2.7cqmin, 40px); } .page { flex-direction: row; align-items: center; } .page > img { max-width: 46cqw; max-height: 100%; }
      .page .words { max-height: 100%; } .page.top { align-items: flex-start; } }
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
  // "0.5" → "½", "1.25" → "1¼"
  const nice = (a) => String(a || "").replace(/^(\d*)[.,](5|25|75)$/, (_, n, f) => `${n === "0" ? "" : n}${{ 5: "½", 25: "¼", 75: "¾" }[f]}`);
  const picture = (url, cls) => (/^(https:\/\/|\/api\/monsieur_cuisine\/picture\/)/.test(url || "")
    ? h("img", { class: cls, src: url, alt: "", loading: "lazy" }) : h("div", { class: cls }));

  // Fotos: am Handy direkt mit der Kamera, sonst aus der Galerie oder vom PC
  const photoButtons = (t, take) => {
    const pick = (camera) => {
      const input = h("input", { type: "file", accept: "image/*", hidden: true, multiple: !camera, onchange: () => { const files = [...input.files]; input.value = ""; if (files.length) take(files); } });
      if (camera) input.setAttribute("capture", "environment");
      return [input, h("button", { onclick: () => input.click() }, h("ha-icon", { icon: camera ? "mdi:camera" : "mdi:image-plus", "aria-hidden": "true" }), " ", camera ? t.shoot : t.pickPicture)];
    };
    return [...(matchMedia("(pointer: coarse)").matches ? pick(true) : []), ...pick(false)];
  };
  // Vor dem Hochladen verkleinern: schneller unterwegs, und Ort und Kameradaten bleiben auf dem Gerät
  const upload = async (hass, file, t) => {
    let body = file;
    try {
      const picture = await createImageBitmap(file, { imageOrientation: "from-image" });
      const scale = Math.min(1, 2200 / Math.max(picture.width, picture.height));
      const canvas = h("canvas", { width: Math.round(picture.width * scale), height: Math.round(picture.height * scale) });
      canvas.getContext("2d").drawImage(picture, 0, 0, canvas.width, canvas.height);
      body = await new Promise((done) => canvas.toBlob(done, "image/jpeg", 0.88)) || file;
    } catch { /* dann eben das Original */ }
    const res = await hass.fetchWithAuth("/api/monsieur_cuisine/photo", { method: "POST", body });
    const answer = await res.json().catch(() => ({}));
    if (!res.ok || !answer.id) throw new Error(answer.message || t.badPhoto);
    return answer.id;
  };

  let pending = null;  // Zutaten, mit denen die Rezeptkarte gleich suchen soll
  const cooks = new Set();  // sichtbare Rezeptkarten, die suchen können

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
      if (this._list && lang !== this._lang && !this._dialog.open) {  // Sprache kommt manchmal erst nach dem ersten Aufbau
        this.shadowRoot.replaceChildren();
        this._list = null;
        this._recipes = null;
      }
      if (!this._list) {
        this._lang = lang;
        this._t = TEXT[lang];
        this._build();
      }
      this._drawWake();
      this._drawJobs();
      // Anzahl geändert (neues Rezept gesendet)? Dann Liste neu holen.
      const id = Object.keys(hass.entities || {}).find((e) => hass.entities[e].platform === "monsieur_cuisine"
        && hass.entities[e].translation_key === "own_recipes");
      const count = id && hass.states[id]?.state;
      if (this._recipes === null || (count !== this._count && !["unknown", "unavailable", undefined].includes(count))) {
        this._count = count;
        this._load();
      } else if (this._planAt && !this._dialog.open && (Date.now() - this._planAt > 15 * 60e3 || new Date(this._planAt).getDate() !== new Date().getDate())) {
        this._loadPlan();  // auch auf Wandtablets, die nie neu laden, stimmt "heute"
      }
    }

    _build() {
      const t = this._t;
      this._status = h("div", { "aria-live": "polite" });
      this._list = h("div", { class: "grid" });
      this._dialog = h("dialog", { onclose: () => { this._run++; this._dialog.replaceChildren(); this._leave(); } });
      this._resume = h("div");
      this._planBox = h("div", { class: "plan" });
      this._wakeBox = h("div", { "aria-live": "polite" });
      this._cookBox = h("div");
      this._jobBox = h("div", { "aria-live": "polite" });
      this._jobsSeen = undefined;
      this._mine = this._mine || new Map();
      this._chips = h("div", { class: "chips" });
      this._search = h("input", { type: "search", placeholder: t.searchIngr, "aria-label": t.searchIngr, style: "margin-bottom:12px",
        oninput: (e) => { this._query = e.target.value.trim().toLowerCase(); this._draw(); } });
      const only = ["plan", "today"].includes(this._config?.show);
      this.shadowRoot.append(
        h("style", { textContent: CSS }),
        h("ha-card", {},
          h("div", { class: "head" }, h("h2", {}, this._config?.title || (this._config?.show === "today" ? t.todayPlan : only ? t.planTitle : t.title)),
            h("button", { class: "icon", title: t.reload, "aria-label": t.reload, onclick: () => this._load() }, "↻")),
          this._resume, this._wakeBox, this._planBox,
          this._config?.add === false || only ? "" : this._addForm(),
          only ? "" : this._jobBox,
          only ? "" : this._cookBox,
          only ? "" : this._search,
          only ? "" : this._chips,
          this._status, only ? "" : this._list),
        this._dialog);
      this._restore();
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
        this._expiring = res.expiring || [];
        // Zutaten neuer Rezepte lädt der Server nach, dann noch einmal holen
        clearTimeout(this._again);
        if (res.indexing && (this._tries = (this._tries || 0) + 1) < 4) this._again = setTimeout(() => this.isConnected && this._load(), (res.indexing + 4) * 1300);
        this._drawCook();
        this._updateForm?.();
        this._drawWake();
        this._status.replaceChildren();
        this._draw();
        await this._loadPlan();
        this._fromPantry();
      } catch (err) {
        this._status.replaceChildren(this._error(err));
      }
    }

    // Knopf nur, solange die Maschine schläft und ihre Steckdose bekannt ist
    _asleep() {
      const id = Object.keys(this._hass.entities || {}).find((e) => this._hass.entities[e].platform === "monsieur_cuisine"
        && this._hass.entities[e].translation_key === "cloud_connection");
      return id && this._hass.states[id]?.state === "off";
    }

    _drawWake() {
      const show = Boolean(this._features?.wake && this._asleep());
      if (this._waking || show === this._wakeShown) return;
      this._wakeShown = show;
      this._wakeBox.replaceChildren(...(show ? [h("div", { class: "row", style: "margin:0 0 16px" }, h("button", { onclick: async () => {
        this._waking = true;
        this._wakeBox.replaceChildren(h("div", { class: "msg", style: "margin:0 0 16px" }, this._t.waking));
        try {
          await this._call("wake_machine");
          this._wakeBox.replaceChildren(h("div", { class: "msg", role: "status", style: "margin:0 0 16px" }, this._t.awake));
          setTimeout(() => { this._waking = false; this._wakeShown = null; this._drawWake(); }, 8000);
        } catch (err) {
          this._waking = false;
          this._wakeShown = null;
          this._drawWake();
          this._wakeBox.prepend(this._error(err));
        }
      } }, h("ha-icon", { icon: "mdi:power", "aria-hidden": "true" }), " ", this._t.wake))] : []));
    }

    // --- Rezepte in Arbeit ----------------------------------------------------
    _drawJobs(force) {
      const t = this._t;
      const id = Object.keys(this._hass.entities || {}).find((e) => this._hass.entities[e].platform === "monsieur_cuisine"
        && this._hass.entities[e].translation_key === "jobs");
      const state = id && this._hass.states[id];
      if (!this._jobBox || (state === this._jobsSeen && !force)) return;
      this._jobsSeen = state;
      const jobs = state?.attributes?.jobs || [];
      for (const d of state?.attributes?.done || []) {
        if (!this._mine.has(d.id)) continue;
        const shop = this._mine.get(d.id);
        this._mine.delete(d.id);
        this._finished?.(d, shop);
      }
      const act = (service, job, text, cls, sure) => h("button", { class: cls, onclick: async (e) => {
        const b = e.currentTarget;
        if (sure && !b.classList.contains("danger")) {
          b.classList.add("danger");
          b.textContent = sure;
          setTimeout(() => { b.classList.remove("danger"); b.textContent = text; }, 4000);
          return;
        }
        b.disabled = true;
        try {
          await this._hass.callWS({ type: "call_service", domain: "monsieur_cuisine", service, service_data: { job_id: job.id } });
          if (service === "retry_job") this._mine.set(job.id, false);
        } catch (err) {
          b.disabled = false;
          b.closest(".job").append(this._error(err));
        }
      } }, text);
      this._jobBox.replaceChildren(...(jobs.length ? [h("div", { class: "jobs" }, h("h3", { style: "margin:0" }, t.jobs), ...jobs.map((j) => {
        const failed = j.state === "failed";
        const minutes = Math.floor((Date.now() - new Date(j.since)) / 60e3);
        return h("div", { class: `job ${j.state}` }, failed ? h("ha-icon", { icon: "mdi:alert-circle-outline", "aria-hidden": "true" }) : h("span", { class: "spin", "aria-hidden": "true" }),
          h("div", {}, h("strong", {}, j.title), h("div", { class: "muted" }, failed ? `${t.failed}: ${j.error}`
            : `${t.stages[j.state === "waiting" ? "waiting" : j.stage] || t.stages.reading} · ${t.since(minutes)}`)),
          h("div", { class: "row" }, failed && act("retry_job", j, t.again, "main"),
            j.stage !== "saving" && act("remove_job", j, failed ? t.drop : t.halt, "", failed ? "" : t.dropSure)));
      }))] : []));
      clearTimeout(this._jobTimer);
      if (jobs.some((j) => j.state !== "failed")) this._jobTimer = setTimeout(() => this.isConnected && !this._jobBox.querySelector(".danger") && this._drawJobs(true), 20000);
    }

    // --- Essensplan ----------------------------------------------------------
    async _loadPlan() {
      if (this._config?.show === "recipes") return;
      this._planAt = Date.now();
      try { this._drawPlan(await this._call("get_meal_plan", { days: 7 })); } catch (err) { this._planBox.replaceChildren(this._error(err)); }
    }

    // "2027-01-02" → "Sa., 2. Jan."; heute und morgen als Wort
    _day(iso) {
      const t = this._t;
      const [y, m, d] = iso.split("-").map(Number);
      const now = new Date();
      const days = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
      return days === 0 ? t.today : days === 1 ? t.tomorrow
        : new Date(y, m - 1, d).toLocaleDateString(this._hass.locale?.language || "de", { weekday: "short", day: "numeric", month: "short" });
    }

    _iso(offset) {
      const d = new Date();
      d.setDate(d.getDate() + offset);
      return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }

    _drawPlan(plan) {
      const t = this._t;
      this._plan = plan;
      const today = plan.meals.filter((m) => m.date <= this._iso(0));
      const later = this._config?.show === "today" ? [] : plan.meals.filter((m) => m.date > this._iso(0) && m.date <= this._iso(6));
      const row = (m, big) => {
        const own = this._recipes?.find((r) => r.id === m.recipe_id);
        const off = m.id && h("button", { class: "icon", title: t.unplan, "aria-label": `${t.unplan}: ${m.title}`, onclick: async (e) => {
          const b = e.currentTarget;
          if (!b.classList.contains("danger")) {  // zweites Tippen bestätigt
            b.classList.add("danger");
            b.title = t.unplanSure;
            b.setAttribute("aria-label", t.unplanSure);
            setTimeout(() => { b.classList.remove("danger"); b.title = t.unplan; b.setAttribute("aria-label", `${t.unplan}: ${m.title}`); }, 4000);
            return;
          }
          b.disabled = true;
          try { this._drawPlan(await this._call("unplan_meal", { meal_id: m.id })); } catch (err) { this._planBox.prepend(this._error(err)); b.disabled = false; }
        } }, "✕");
        const open = (cook) => this._open(own || { id: m.recipe_id, title: m.title }, [], cook);
        return h("div", { class: `meal${big ? " big" : ""}` },
          !big && h("div", { class: "when" }, this._day(m.date)),
          (own?.image || m.image) && picture(own?.image || m.image, ""),
          m.recipe_id ? h("button", { class: "name", onclick: () => open(false) }, m.title, m.minutes > 0 && h("div", { class: "muted" }, `${m.minutes} ${t.min}`)) : h("div", { class: "name" }, m.title),
          big && m.recipe_id && h("button", { class: "main", onclick: () => open(true) }, t.cookNow), off);
      };
      this._planBox.replaceChildren(...[
        this._config?.show !== "today" && h("h3", { style: "margin-top:0" }, t.todayPlan),
        ...(today.length ? today.map((m) => row(m, true)) : [h("div", { class: "muted" }, t.nothingToday)]),
        ...later.map((m) => row(m, false)),
        h("div", { class: "row", style: "margin-top:10px" }, h("button", { onclick: () => this._planMeal() }, `+ ${t.addMeal}`))].filter(Boolean));
    }

    // Sieben Tage zum Antippen, dazu ein Datumsfeld
    _days(pick) {
      const t = this._t;
      const other = h("input", { type: "date", min: this._iso(0), "aria-label": t.otherDay, onchange: (e) => e.target.value && pick(e.target.value) });
      return h("div", {}, h("div", { class: "days" }, [0, 1, 2, 3, 4, 5, 6].map((n) => h("button", { onclick: () => pick(this._iso(n)) }, this._day(this._iso(n))))),
        h("label", { style: "margin-top:12px;max-width:260px" }, t.otherDay, other));
    }

    async _savePlan(box, title, data, back) {
      const t = this._t;
      const res = await this._work(box, [], t.planning, () => this._call("plan_meal", data));
      if (!res) return;
      this._drawPlan(res);
      this._show(title, h("div", { class: "msg", role: "status" }, t.planned(this._day(res.date)), res.synced && h("div", {}, t.synced)),
        h("div", { class: "row" }, h("button", { class: "main", onclick: () => this._dialog.close() }, t.close), back && h("button", { onclick: back }, t.open)));
    }

    _planDay(full) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" });
      this._show(full.title, h("h3", {}, t.which), this._days((date) => this._savePlan(box, full.title, { date, recipe_id: full.id }, () => this._open(full))),
        box, h("div", { class: "row" }, h("button", { onclick: () => this._open(full) }, t.back)));
    }

    _planMeal() {
      const t = this._t;
      const choose = (title, data) => {
        const box = h("div", { "aria-live": "polite" });
        this._show(title, h("h3", {}, t.which), this._days((date) => this._savePlan(box, title, { date, ...data })), box,
          h("div", { class: "row" }, h("button", { onclick: () => this._planMeal() }, t.back)));
      };
      const free = this._features?.meal_calendar;
      const list = h("div");
      const input = h("input", { type: "search", placeholder: free ? t.mealHint : t.mealOnly, "aria-label": t.meal, oninput: () => draw() });
      const draw = () => {
        const text = input.value.trim();
        const hits = (this._recipes || []).filter((r) => r.title.toLowerCase().includes(text.toLowerCase()));
        list.replaceChildren(...[
          free && text && h("div", { class: "row", style: "margin-top:10px" }, h("button", { class: "main", onclick: () => choose(text, { title: text }) }, t.asText(text))),
          ...hits.map((r) => h("div", { class: "meal" }, picture(r.image, ""), h("button", { class: "name", onclick: () => choose(r.title, { recipe_id: r.id }) }, r.title))),
          !hits.length && !free && h("div", { class: "muted" }, t.noHit)].filter(Boolean));
      };
      draw();
      this._show(t.addMeal, h("h3", {}, t.meal), input, list);
    }

    _draw() {
      const t = this._t;
      const has = (r) => r.title.toLowerCase().includes(this._query) || (r.ingredients || []).some((i) => i.toLowerCase().includes(this._query));
      const hits = (this._recipes || []).filter(has);
      this._drawChips();
      this._list.replaceChildren(...hits.map((r) => h("button", { class: "tile", onclick: () => this._open(r) },
        picture(r.image, "pic"),
        h("div", { class: "cap" }, r.title,
          h("div", { class: "muted" }, [r.ready_in_min ? `${r.ready_in_min} ${t.min}` : "", r.status === "draft" ? t.draft : ""]
            .filter(Boolean).join(" · "))))));
      if (!hits.length) this._list.append(h("div", { class: "muted" }, this._query ? t.noHit : t.empty));
      if (this._query.length > 2) this._list.append(h("button", { style: "grid-column:1/-1", onclick: () => this._whatToCook([this._search.value.trim()], true) }, t.inCatalog(this._search.value.trim())));
    }

    // Häufigste Zutaten der eigenen Rezepte zum Antippen
    _drawChips() {
      const count = new Map();
      for (const r of this._recipes || []) {
        const seen = new Set((r.ingredients || []).map((i) => i.replace(/\(.*?\)/g, "").split(",")[0].trim())
          .filter((i) => i && !/salz|pfeffer|öl\b|wasser|zucker|pulver|gewürz|essig|natron/i.test(i)));
        seen.forEach((i) => count.set(i, (count.get(i) || 0) + 1));
      }
      const top = [...count].filter(([, n]) => n > 1).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).slice(0, 10);
      this._chips.style.display = top.length ? "" : "none";
      this._chips.replaceChildren(...top.map(([name, n]) => {
        const on = this._query === name.toLowerCase();
        return h("button", { "aria-pressed": String(on), onclick: () => {
          this._search.value = on ? "" : name;
          this._query = this._search.value.toLowerCase();
          this._draw();
        } }, name, " ", h("small", {}, n));
      }));
    }

    // Auf der Vorratskarte „Rezepte damit“ getippt, dort oder auf einer anderen Seite
    _fromPantry() {
      if (!pending || !this._recipes || !this._cookBox?.isConnected) return;
      const list = pending;
      pending = null;
      this._whatToCook(list, true);
    }

    // --- Was kann ich kochen? --------------------------------------------------
    _drawCook() {
      const t = this._t;
      const soon = this._expiring || [];
      this._cookBox.replaceChildren(h("div", { class: soon.length ? "msg warn row" : "row", style: "margin:0 0 12px;align-items:center" },
        soon.length > 0 && h("div", { style: "flex:1 1 200px" }, h("strong", {}, t.soon), h("div", {}, soon.map((i) => `${i.name} (${t.inDays(i.days)})`).join(", "))),
        h("button", { class: soon.length ? "main" : "", onclick: () => this._whatToCook() }, h("ha-icon", { icon: "mdi:fridge-outline", "aria-hidden": "true" }), " ", t.what2)));
    }

    async _whatToCook(chosen, now) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" });
      const chips = h("div", { class: "chips" });
      const results = h("div");
      let stock = [];
      const picked = new Set(chosen || (this._expiring || []).slice(0, 6).map((i) => i.name));
      const others = new Set(chosen || []);
      const draw = () => {
        const all = [...stock, ...[...others].filter((n) => !stock.some((i) => i.name === n)).map((name) => ({ name, days: null }))];
        chips.replaceChildren(...all.map((i) => h("button", { "aria-pressed": String(picked.has(i.name)), onclick: () => {
          if (picked.has(i.name)) picked.delete(i.name);
          else if (picked.size >= 6) { box.replaceChildren(h("div", { class: "msg warn" }, t.max6)); return; } else picked.add(i.name);
          box.replaceChildren();
          draw();
        } }, i.name, i.days !== null && [" ", h("small", {}, t.inDays(i.days))])));
      };
      const input = h("input", { type: "text", placeholder: t.addIngr, "aria-label": t.addIngr, maxLength: 60, onkeydown: (e) => { if (e.key === "Enter") add(); } });
      const add = () => {
        input.value.split(/,| und | and /).map((x) => x.trim()).filter(Boolean).forEach((name) => { others.add(name); if (picked.size < 6) picked.add(name); });
        input.value = "";
        draw();
      };
      const back = () => this._whatToCook([...picked], true);
      const search = async () => {
        add();
        if (!picked.size) { box.replaceChildren(h("div", { class: "msg warn" }, t.pickIngr)); return; }
        const list = [...picked];
        results.replaceChildren();
        const res = await this._work(box, [go], t.finding, () => this._call("suggest_recipes", { ingredients: list }));
        if (!res) return;
        this._found = { key: JSON.stringify(list), res };
        show(res);
      };
      const show = (res) => {
        box.replaceChildren();
        const row = (r, catalog) => h("div", { class: "meal hit" }, picture(r.image, ""),
          h("button", { class: "name", onclick: () => this._open({ ...r, catalog, back }) }, r.title,
            h("small", {}, [r.ready_in_min && `${r.ready_in_min} ${t.min}`, r.ratings > 0 && t.reviews(r.rating, r.ratings), r.official && t.official].filter(Boolean).join(" · ")),
            h("small", {}, `${t.usesIt}: ${r.uses.join(", ")}`),
            h("small", {}, t.missing(r.missing.length, r.missing.slice(0, 4).join(", ") + (r.missing.length > 4 ? t.more(r.missing.length - 4) : "")))));
        results.replaceChildren(
          h("h3", {}, t.ownHits), ...(res.own.length ? res.own.slice(0, 6).map((r) => row(r, false)) : [h("div", { class: "muted" }, t.noOwn)]),
          h("h3", {}, t.catHits), ...(res.catalog.length ? res.catalog.map((r) => row(r, true)) : [h("div", { class: "muted" }, res.problem || t.noCat)]),
          ...(this._features?.ai ? [h("h3", {}, t.invent), h("div", { class: "muted" }, t.inventHint), h("div", { class: "row" }, invent)] : []));
      };
      const invent = h("button", { onclick: async () => {
        const made = await this._work(box, [invent, go], t.creating, () => this._call("send_recipe", { request: t.inventWish([...picked].join(", ")) }));
        if (!made) return;
        this._load();
        this._open({ id: made.recipe_id, title: made.title }, made.warnings || []);
      } }, t.invent);
      const go = h("button", { class: "main", onclick: search }, t.findIt);
      draw();
      this._show(t.what2, chips, input, h("div", { class: "row", style: "margin-top:10px" }, go), box, results);
      const old = now && this._found?.key === JSON.stringify([...picked]) && this._found.res;
      if (old) { stock = old.stock; draw(); show(old); return; }
      if (this._features?.pantry) {
        try { stock = (await this._call("suggest_recipes", { stock_only: true })).stock; draw(); } catch { /* dann eben ohne Vorrat */ }
      }
      if (now && this._dialog.open) search();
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
      let shots = [];
      const strip = h("div", { class: "shots" });
      const show = () => {
        strip.replaceChildren(...shots.map((s, n) => h("button", { "aria-label": `${t.dropPhoto} ${n + 1}`, title: t.dropPhoto, onclick: () => { URL.revokeObjectURL(s.src); shots.splice(n, 1); show(); } }, h("img", { src: s.src, alt: "" }), h("span", {}, "✕"))));
        text.placeholder = shots.length ? t.photoWish : this._features?.ai ? t.addHint : t.addHintLink;
      };
      const camera = h("span", { class: "row", style: "display:none;margin:0" }, photoButtons(t, (files) => {
        if (shots.length + files.length > 6) say("warn", t.max6p);
        shots = [...shots, ...files.map((file) => ({ file, src: URL.createObjectURL(file) }))].slice(0, 6);
        show();
      }));
      const go = h("button", { class: "main", onclick: async () => {
        const request = text.value.trim();
        if (request.length < 3 && !shots.length) { text.focus(); return; }
        [go, mic, text, tick].forEach((e) => { e.disabled = true; });
        try {
          const photos = await Promise.all(shots.map((s) => upload(this._hass, s.file, t)));
          const job = await this._call("send_recipe", { ...(photos.length ? { photos, ...(request && { instruction: request }) } : { request }), background: true });
          shots.forEach((s) => URL.revokeObjectURL(s.src));
          shots = [];
          show();
          this._mine.set(job.job_id, tick.checked);
          text.value = "";
          tick.checked = false;
          say("", t.queued);
          this._drawJobs(true);
        } catch (err) {
          box.replaceChildren(this._error(err));
        } finally {
          [go, mic, text, tick].forEach((e) => { e.disabled = false; });
        }
      } }, t.create);
      this._finished = (res, shop) => {
        say("", h("strong", {}, `„${res.title}“ `), t.created,
          ...(res.warnings || []).map((w) => h("div", { class: "muted", style: "margin-top:6px" }, w)),
          h("div", { class: "row" }, h("button", { onclick: () => this._open({ id: res.recipe_id, title: res.title }) }, t.open),
            shop && h("button", { onclick: () => this._shop({ id: res.recipe_id, title: res.title }) }, t.toList)));
        this._load();
        // Auswahl statt alles: nicht dazwischenfunken, wenn gerade etwas offen ist
        if (shop && !this._dialog.open) this._shop({ id: res.recipe_id, title: res.title });
      };
      this._updateForm = () => {
        const f = this._features;
        label.style.display = f.shopping_list ? "" : "none";
        mic.style.display = f.speech && f.ai ? "" : "none";
        camera.style.display = f.photos ? "" : "none";
        label.hidden = mic.hidden = false;
        show();
      };
      label.style.display = mic.style.display = "none";
      return h("div", { class: "add" }, text, strip, h("div", { class: "row" }, label, camera, mic, go), box);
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

    async _open(item, notes = [], cook = false) {
      this._dialog.classList.remove("cook");
      const box = h("div", { "aria-live": "polite" });
      this._show(item.title, box);
      const full = await this._work(box, [], this._t.loading, () => this._call("get_recipe", { recipe_id: item.id, catalog: Boolean(item.catalog) }));
      if (!full) return;
      full.back = item.back;
      this._view(full, notes);
      if (cook && full.classic?.length) this._cook(full);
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
        full.back && h("button", { onclick: full.back }, t.back),
        h("button", { class: full.catalog ? "main" : "", onclick: () => this._planDay(full) }, t.plan),
        this._features?.shopping_list && h("button", { onclick: () => this._shop(full) }, t.shop),
        (full.classic?.length || (!full.not_editable && !full.private && this._features?.ai)) && h("button", { class: "main", onclick: async (e) => {
          let guide = full;
          if (!full.classic?.length) {
            guide = await this._work(box, [e.currentTarget], t.thinking, () => this._call("create_versions", { recipe_id: full.id }));
            if (!guide) return;
            this._load();
          }
          this._cook(guide);
        } }, t.cook),
        (full.clip || full.video) && h("button", { onclick: () => {
          box.replaceChildren(this._film(full) || h("div", { class: "msg" }, t.noClip),
            /^https:\/\//.test(full.video) ? h("div", { class: "row", style: "margin-top:8px" },
              h("a", { class: "button", href: full.video, target: "_blank", rel: "noopener noreferrer" }, t.original)) : "");
          box.scrollIntoView({ block: "nearest" });
        } }, t.video),
        !full.not_editable && h("button", { onclick: () => this._ai(full) }, t.ai),
        !full.not_editable && this._features?.pictures && h("button", { onclick: () => this._pictures(full) }, t.pictures),
        !full.not_editable && h("button", { onclick: () => this._edit(full, r) }, t.edit),
        full.catalog && /^https:\/\//.test(full.url || "") && h("a", { class: "button", href: full.url, target: "_blank", rel: "noopener noreferrer" }, t.website),
        !full.catalog && h("button", { onclick: () => {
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
        const list = old ? classic : r.steps.map((s, n) => ({ ...s, picture: full.pictures?.[n], appliance: full.appliances?.[n] }));
        steps.replaceChildren(...[
          classic.length > 0 && h("div", { class: "tabs", role: "group", "aria-label": t.version }, ["machine", "classic"].map((v) =>
            h("button", { "aria-pressed": String(v === version), onclick: () => draw(v) }, t[v]))),
          old && full.outdated && hint(t.outdated, create(t.versionsAgain)),
          !old && classic.length > 0 && !r.steps.some((s) => s.setting) && hint(t.noMachine, create(t.versions)),
          !classic.length && create(t.versions) && hint(t.versionsHint, create(t.versions)),
          h("ol", { class: "steps" }, list.map((s) => h("li", {}, h("strong", {}, s.title), " ",
            s.setting && h("span", { class: "badge" }, this._setting(s.setting)), s.text && s.text !== s.title && h("div", {}, s.text),
            s.uses?.length > 0 && h("div", { class: "muted" }, `${t.need}: ${s.uses.join(", ")}`),
            s.appliance && this._applianceButton(s.appliance),
            s.picture && picture(s.picture, "")))),
          !old && classic.length > 0 && r.steps.some((s) => s.setting) && create(t.rewrite)].filter(Boolean));
      };
      draw(classic.length && this._version === "classic" ? "classic" : "machine");
      this._show(full.title,
        notes.map((n) => h("div", { class: "msg" }, n)),
        full.image && picture(full.image, "pic hero"),
        h("div", { class: "muted", style: "margin-top:8px" },
          [`${r.servings} ${r.serving_unit}`, r.ready_in_min && `${r.ready_in_min} ${t.min}`, full.status === "draft" && t.draft].filter(Boolean).join(" · ")),
        actions, box,
        full.not_editable && h("div", { class: `msg ${full.catalog ? "" : "warn"}` }, full.not_editable),
        h("h3", {}, t.ingredients),
        r.groups.map((g) => [r.groups.length > 1 && h("h4", {}, g.name),
          h("ul", {}, g.ingredients.map((i) => h("li", {}, [nice(i.amount), i.unit, i.name].filter(Boolean).join(" "))))]).flat().filter(Boolean),
        h("h3", {}, t.steps), steps);
    }

    // --- Kochmodus: klassische Version Schritt für Schritt, bildschirmfüllend --
    // Stand und Timer überleben Schließen und Seitenwechsel (nur auf diesem Gerät)
    _restore() {
      try { this._guide = JSON.parse(localStorage.getItem(`${TAG}-guide`)) || null; } catch { this._guide = null; }
      if (this._guide && Date.now() - this._guide.at > 12 * 3600e3) this._guide = null;
      this._drawResume();
      this._clock();
    }

    _keep() {
      if (this._guide) this._guide.at = Date.now();
      try {
        if (this._guide) localStorage.setItem(`${TAG}-guide`, JSON.stringify(this._guide));
        else localStorage.removeItem(`${TAG}-guide`);
      } catch { /* ohne Speicher geht nur das Fortsetzen nach dem Neuladen nicht */ }
    }

    _drawResume() {
      const g = this._guide;
      this._resume.replaceChildren(...(g ? [h("div", { class: "msg row", style: "margin:0 0 16px;align-items:center" },
        h("div", { style: "flex:1 1 160px" }, h("strong", {}, g.title), h("div", { class: "muted" }, this._place(g))),
        h("button", { class: "main", onclick: () => this._showGuide() }, this._t.resume),
        h("button", { onclick: () => this._endGuide() }, this._t.finish))] : []));
    }

    _place(g) { return g.step < 0 ? this._t.ready2 : `${this._t.step} ${Math.min(g.step + 1, g.steps.length)} ${this._t.of} ${g.steps.length}`; }

    _cook(full) {
      this._guide = { id: full.id, title: full.title, image: full.image, clip: full.clip, step: -1, timers: [], have: [],
        steps: full.classic.map(({ title, text, picture, uses, appliance }) => ({ title, text, picture, uses, appliance })),
        items: full.recipe.groups.flatMap((g) => g.ingredients.map((i) => [nice(i.amount), i.unit, i.name].filter(Boolean).join(" "))) };
      this._showGuide();
    }

    _endGuide() {
      this._guide = null;
      this._beep(false);
      this._keep();
      if (this._dialog.classList.contains("cook")) this._dialog.close();
      this._drawResume();
    }

    _leave() {
      this._dialog.classList.remove("cook");
      this._lock?.release?.().catch(() => {});
      this._lock = null;
      this._drawResume?.();
    }

    async _awake() {
      try {
        if (document.visibilityState === "visible" && !this._lock) {
          this._lock = await navigator.wakeLock.request("screen");
          this._lock.addEventListener("release", () => { this._lock = null; });
        }
      } catch { /* nicht jedes Gerät kann den Bildschirm anlassen */ }
    }

    // Grad, Hitze und Zeiten aus dem Text holen
    _facts(text) {
      const heat = [];
      const times = [];
      for (const m of text.matchAll(/(\d{2,3})(?:\s*(?:-|–|bis)\s*(\d{2,3}))?\s*(?:°\s*C?|Grad)/gi)) heat.push(`${m[1]}${m[2] ? `–${m[2]}` : ""} °C`);
      for (const m of text.matchAll(/Ober-\s*(?:\/|und)\s*Unterhitze|Umluft|Heißluft|Grill(?=funktion|stufe|en\b|\b)|(?:kleine|kleiner|niedrige|niedriger|schwache|schwacher|geringe|geringer|mittlere|mittlerer|mittelhohe|mittelhoher|starke|starker|hohe|hoher|große|großer) (?:Hitze|Flamme|Stufe)/gi)) {
        heat.push(m[0].replace(/^(\p{L}+?)r? (Hitze|Flamme|Stufe)$/u, (_, a, b) => `${a[0].toUpperCase()}${a.slice(1)} ${b}`));
      }
      for (const m of text.matchAll(/(\d+(?:[.,]\d+)?)(?:\s*(?:-|–|bis)\s*(\d+(?:[.,]\d+)?))?\s*(Sekunden?|Sek\b|Minuten?|Min\b|Stunden?|Std\b)/gi)) {
        const unit = /^s(ek)/i.test(m[3]) ? 1 : /^m/i.test(m[3]) ? 60 : 3600;
        const seconds = Math.round(parseFloat(m[1].replace(",", ".")) * unit);
        const label = `${m[1]}${m[2] ? `–${m[2]}` : ""} ${unit === 1 ? this._t.sec : unit === 60 ? this._t.min : this._t.h}`;
        if (seconds && !times.some((x) => x.label === label)) times.push({ label, seconds });
      }
      return { heat: [...new Set(heat)], times };
    }

    // Erst einstellen, dann mit zweitem Tippen starten: Niemand soll aus Versehen heizen.
    // Welches Gerät mit welchen Werten passt, hat der Server schon entschieden.
    _applianceButton(f, started) {
      const t = this._t;
      const box = h("div", { class: "fry", "aria-live": "polite" });
      const values = (v) => { const x = [v.temperature && `${v.temperature} °C`, v.minutes && `${v.minutes} ${t.min}`].filter(Boolean).join(", "); return x && `: ${x}`; };
      const icon = { air_fryer: "mdi:pot-steam", kettle: "mdi:kettle-steam", oven: "mdi:stove" }[f.kind] || "mdi:power";
      const send = async (start) => {
        box.replaceChildren(h("div", { class: "msg" }, t.frying));
        try {
          const done = await this._call("set_appliance", { appliance: f.id, temperature: f.temperature, minutes: f.minutes, start });
          if (start) started?.();
          box.replaceChildren(h("div", { class: "msg" }, start ? t.fryRuns(f.name) : t.frySet(values(done)), !start && f.volume && h("div", {}, t.volume(f.volume)),
            !start && h("div", {}, f.start ? t.ready[f.kind] || t.ready.other : t.fryHand),
            !start && f.start && h("div", { class: "row", style: "margin-top:8px" }, h("button", { class: "main", onclick: () => send(true) }, t.fryStart))));
        } catch (err) { box.replaceChildren(this._error(err), first()); }
      };
      const first = () => h("button", { onclick: () => send(false) }, h("ha-icon", { icon, "aria-hidden": "true" }), " ", f.oven ? t.instead(f, values(f)) : t.fry(f, values(f)));
      box.append(first());
      return f.oven ? h("div", {}, box, h("div", { class: "muted" }, t.converted(f.oven))) : box;
    }

    _showGuide() {
      const t = this._t;
      const g = this._guide;
      const last = g.steps.length;
      const go = (step) => { g.step = Math.max(-1, Math.min(last, step)); this._showGuide(); };
      const symbol = (icon) => h("ha-icon", { icon, "aria-hidden": "true" });
      const s = g.steps[g.step];
      let page;
      if (g.step < 0) {
        page = h("div", { class: "page top" }, g.image && picture(g.image, ""),
          h("div", { class: "words" }, h("h1", {}, t.ready2),
            h("div", { class: "lay" }, g.items.map((name, n) => h("label", { class: "choice" },
              h("input", { type: "checkbox", checked: g.have.includes(n), onchange: (e) => {
                g.have = e.target.checked ? [...g.have, n] : g.have.filter((x) => x !== n);
                this._keep();
              } }), h("span", {}, name))))));
      } else if (g.step === last) {
        page = h("div", { class: "page" }, g.image && picture(g.image, ""),
          h("div", { class: "words" }, h("h1", {}, t.done), h("p", {}, t.doneHint)));
      } else {
        const facts = this._facts(`${s.title}. ${s.text}`);
        const device = s.appliance;
        // Titel weglassen, wenn er nur der Anfang des Texts ist
        const same = s.text.startsWith(s.title.length > 30 ? s.title.slice(0, 25) : s.title);
        page = h("div", { class: "page" }, s.picture && picture(s.picture, ""),
          h("div", { class: "words" }, !same && h("h1", {}, s.title), (s.text && (s.text !== s.title || same)) && h("p", { style: same ? "font-size:1.6em" : "" }, s.text),
            (facts.heat.length > 0 || facts.times.length > 0 || /geschätzt/i.test(s.text)) && h("div", { class: "facts" },
              facts.heat.map((x) => h("div", { class: "fact" }, symbol("mdi:thermometer"), x)),
              facts.times.map((x) => h("button", { class: "fact time", onclick: () => {
                this._sound();
                g.timers.push({ label: `${t.step} ${g.step + 1}`, end: Date.now() + x.seconds * 1000 });
                this._keep();
                this._clock();
              } }, symbol("mdi:timer-outline"), `${t.timer} ${x.label}`)),
              /geschätzt/i.test(s.text) && h("div", { class: "fact" }, symbol("mdi:approximately-equal"), t.guess)),
            device && this._applianceButton(device, () => {
              if (!device.minutes) return;
              this._sound();
              g.timers.push({ label: device.name, end: Date.now() + device.minutes * 60000 });
              this._keep();
              this._clock();
            }),
            s.uses?.length > 0 && h("div", { class: "need" }, h("div", { class: "muted" }, t.need), h("ul", {}, s.uses.map((x) => h("li", {}, x))))));
      }
      let from = null;
      page.addEventListener("pointerdown", (e) => { from = [e.clientX, e.clientY]; });
      page.addEventListener("pointerup", (e) => {
        if (!from) return;
        const [x, y] = [e.clientX - from[0], e.clientY - from[1]];
        from = null;
        if (!page.querySelector("video") && Math.abs(x) > 80 && Math.abs(x) > 2 * Math.abs(y)) go(g.step + (x < 0 ? 1 : -1));
      });
      page.style.touchAction = "pan-y";
      this._clocks = h("div", { class: "clocks" });
      const next = h("button", { class: "main", onclick: () => (g.step === last ? this._endGuide() : go(g.step + 1)) },
        g.step < 0 ? t.start : g.step === last ? t.finish : t.next);
      this._dialog.classList.add("cook");
      this._dialog.replaceChildren(h("div", { class: "guide", onkeydown: (e) => {
        if (e.key === "ArrowRight") go(g.step + 1);
        if (e.key === "ArrowLeft") go(g.step - 1);
      } },
      h("header", {}, g.clip && h("button", { "aria-pressed": "false", onclick: (e) => {
        // Video statt Schritt zeigen und wieder zurück
        const film = page.querySelector("video");
        if (film) { this._showGuide(); return; }
        page.replaceChildren(this._film(g));
        page.style.touchAction = "auto";
        e.currentTarget.setAttribute("aria-pressed", "true");
        e.currentTarget.textContent = `✕ ${t.video.split(" ").find((w) => /video/i.test(w))}`;
        page.querySelector("video").play().catch(() => {});
      } }, t.video), h("div", { "aria-live": "polite" }, h("strong", {}, g.title), h("div", { class: "muted" }, g.step === last ? t.finish : this._place(g))),
        h("button", { class: "icon", title: t.quit, "aria-label": t.quit, onclick: () => this._dialog.close() }, "✕")),
      h("div", { class: "bar", "aria-hidden": "true" }, g.steps.map((_, n) => h("i", { class: n <= g.step ? "on" : "" }))),
      page, this._clocks,
      h("footer", {}, h("button", { disabled: g.step < 0, onclick: () => go(g.step - 1) }, t.prev), next)));
      if (!this._dialog.open) this._dialog.showModal();
      next.focus({ preventScroll: true });
      this._keep();
      this._drawResume();
      this._clock();
      this._awake();
    }

    // Laufende Timer jede Sekunde zeichnen, abgelaufene klingeln bis zum Antippen
    _clock() {
      clearTimeout(this._tick);
      const g = this._guide;
      if (!g?.timers.length) { this._clocks?.replaceChildren(); this._beep(false); return; }
      const now = Date.now();
      const over = g.timers.some((x) => x.end <= now);
      if (over && !this._dialog.open) this._showGuide();
      if (this._dialog.classList.contains("cook")) {
        this._awake();
        const text = (x) => {
          const left = Math.max(0, Math.ceil((x.end - now) / 1000));
          const parts = [Math.floor(left / 3600), Math.floor(left / 60) % 60, left % 60];
          return (parts[0] ? parts : parts.slice(1)).map((v) => String(v).padStart(2, "0")).join(":");
        };
        this._clocks?.replaceChildren(...g.timers.map((x) => h("button", { class: x.end <= now ? "over" : "", title: x.end <= now ? this._t.stopIt : this._t.cancelTimer,
          "aria-label": `${x.label}: ${x.end <= now ? this._t.timerDone : text(x)}. ${x.end <= now ? this._t.stopIt : this._t.cancelTimer}`,
          onclick: () => { g.timers = g.timers.filter((y) => y !== x); this._keep(); this._clock(); } },
        h("span", {}, x.label), h("strong", {}, x.end <= now ? this._t.timerDone : text(x)), h("span", { "aria-hidden": "true" }, "✕"))));
      }
      this._beep(over);
      this._tick = setTimeout(() => this._clock(), 1000 - (now % 1000) + 5);
    }

    // Töne sind erst nach einem Antippen erlaubt, deshalb beim Start des Timers vorbereiten
    _sound() {
      this._audio = this._audio || new (window.AudioContext || window.webkitAudioContext)();
      this._audio.resume?.();
    }

    _beep(on) {
      if (!on || !this._audio) return;
      [0, 0.25, 0.5].forEach((delay) => {
        const tone = this._audio.createOscillator();
        const volume = this._audio.createGain();
        tone.frequency.value = 880;
        volume.gain.value = 0.25;
        tone.connect(volume).connect(this._audio.destination);
        tone.start(this._audio.currentTime + delay);
        tone.stop(this._audio.currentTime + delay + 0.15);
      });
    }

    disconnectedCallback() { cooks.delete(this); clearTimeout(this._tick); clearTimeout(this._again); clearTimeout(this._jobTimer); }
    connectedCallback() { if (!["plan", "today"].includes(this._config?.show)) { cooks.add(this); this._fromPantry(); } if (this._list) { this._clock(); if (this._hass) this._drawJobs(true); } }

    // --- Einkaufsliste: erst auswählen, dann eintragen -----------------------
    async _shop(item) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" });
      this._show(item.title, box);
      const res = await this._work(box, [], t.loading, () => this._call("add_to_shopping_list", { recipe_id: item.id, dry_run: true, catalog: Boolean(item.catalog) }));
      if (!res) return;
      const back = h("button", { onclick: () => this._open(item) }, t.back);
      const ticks = res.ingredients.map((i) => h("input", { type: "checkbox", checked: i.selected, onchange: () => count() }));
      const go = h("button", { class: "main", onclick: async () => {
        const selected = res.ingredients.filter((_, n) => ticks[n].checked).map((i) => i.index);
        const done = await this._work(box, [go, back, ...ticks], t.shopping,
          () => this._call("add_to_shopping_list", { recipe_id: item.id, selected, catalog: Boolean(item.catalog) }));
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
          h("span", {}, [nice(i.amount), i.unit, i.name].filter(Boolean).join(" "), i.on_list && h("div", { class: "muted" }, t.onList)))),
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

    _film({ clip }) {
      return /^\/api\/monsieur_cuisine\/picture\/[0-9a-f]+\.mp4$/.test(clip || "")
        && h("video", { class: "film", src: clip, controls: true, preload: "metadata", playsInline: true });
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
              } }, ["none", "cook", "scale"].map((k) => h("option", { value: k, selected: k === kind }, t[k === "cook" ? "machineStep" : k])))),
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
          field(t.prep, r, "preparation_min", { number: [0, 10000] }), field(t.total, r, "ready_in_min", { number: [0, 10000] })),
        body, box, h("div", { class: "row" }, save, h("button", { onclick: () => this._open(full) }, t.cancel)));
    }
  }

  // --- Vorrat -----------------------------------------------------------------
  const DAY = 864e5;
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const plus = (days, from) => { const d = from ? new Date(`${from}T12:00`) : new Date(); d.setDate(d.getDate() + days); return iso(d); };
  const daysTo = (due) => Math.round((new Date(`${due}T12:00`) - new Date(`${iso(new Date())}T12:00`)) / DAY);

  // Haltbarkeiten ansehen und ändern, als Karte oder im Fenster
  class ShelfEditor {
    constructor(hass, t) {
      this.hass = hass;
      this.t = t;
      this.note = h("div", { "aria-live": "polite" });
      this.body = h("div", {}, h("div", { class: "muted" }, t.loading));
      this.list = h("div");
      this.find = h("input", { type: "search", placeholder: t.shelfFind, "aria-label": t.shelfFind, oninput: () => { this.all = false; this.drawList(); } });
      this.el = h("div", {}, h("div", { class: "muted" }, t.shelfHint), this.note, this.body);
      this.call("get_shelf_life", {});
    }

    async call(service, data) {
      try {
        const res = await this.hass.callWS({ type: "call_service", domain: "monsieur_cuisine", service, service_data: data, return_response: true });
        this.data = res.response;
        this.draw();
        if (service !== "get_shelf_life") {
          this.note.replaceChildren(h("div", { class: "msg", role: "status" }, this.t.storedOk));
          clearTimeout(this.quiet);
          this.quiet = setTimeout(() => this.note.replaceChildren(), 3000);
        }
      } catch (err) {
        this.note.replaceChildren(h("div", { class: "msg error", role: "alert" }, err?.message || String(err)));
      }
    }

    row(name, days, change, small, reset) {
      const input = h("input", { type: "number", min: 0, max: 3650, step: 1, inputMode: "numeric", value: days, "aria-label": `${name}: ${this.t.daysUnit}`,
        onchange: () => { const n = Number(input.value); if (input.value === "" || !Number.isInteger(n) || n < 0 || n > 3650) { input.value = days; return; } change(n); } });
      return h("div", { class: "life" }, h("span", {}, name, small && h("small", {}, small)), input, h("span", {}, this.t.daysUnit), reset && h("button", { onclick: reset, "aria-label": `${this.t.reset}: ${name}` }, this.t.reset));
    }

    food(f) {
      const t = this.t;
      return this.row(f.name, f.days, (days) => this.call("set_shelf_life", { name: f.name, days }),
        [f.by && (f.by === "you" ? t.byYou : t.byAi), f.own && f.default !== null && t.standard(f.default), f.quick && t.quick].filter(Boolean).join(" · "),
        (f.own || f.by) && (() => this.call("set_shelf_life", { name: f.name })));
    }

    draw() {
      const t = this.t, { foods, learned, special, special_default: usual } = this.data;
      const name = h("input", { type: "text", maxLength: 80, placeholder: t.shelfNew, "aria-label": t.shelfNew, style: "flex:1 1 150px;width:auto;text-align:left" });
      const days = h("input", { type: "number", min: 0, max: 3650, inputMode: "numeric", "aria-label": t.daysUnit });
      const own = foods.filter((f) => f.own);
      this.body.replaceChildren(
        h("h3", {}, t.shelfOwn), ...own.map((f) => this.food(f)),
        h("div", { class: "life" }, name, days, h("span", {}, t.daysUnit), h("button", { class: "main", onclick: () => {
          if (!name.value.trim() || days.value === "") { (name.value.trim() ? days : name).focus(); return; }
          this.call("set_shelf_life", { name: name.value.trim(), days: Number(days.value) });
        } }, t.enter)),
        ...(learned.length ? [h("h3", {}, t.shelfLearned), ...learned.map((f) => this.food(f))] : []),
        h("h3", {}, t.shelfGeneral), ...Object.keys(t.special).map((k) => this.row(t.special[k], special[k], (n) => this.call("set_shelf_life", { special: k, days: n }),
          special[k] !== usual[k] && t.standard(usual[k]), special[k] !== usual[k] && (() => this.call("set_shelf_life", { special: k })))),
        h("h3", {}, t.shelfAll), this.find, this.list);
      this.drawList();
    }

    drawList() {
      const wanted = this.find.value.trim().toLowerCase();
      const hits = this.data.foods.filter((f) => !f.own && f.name.toLowerCase().includes(wanted));
      const some = this.all ? hits : hits.slice(0, 25);
      this.list.replaceChildren(...some.map((f) => this.food(f)), ...(some.length < hits.length ? [h("div", { class: "row" }, h("button", { onclick: () => { this.all = true; this.drawList(); } }, this.t.showAll(hits.length)))] : []),
        ...(hits.length ? [] : [h("div", { class: "muted", style: "margin-top:8px" }, "–")]));
    }
  }

  class ShelfCard extends HTMLElement {
    constructor() { super(); this.attachShadow({ mode: "open" }); }
    setConfig(config) { this._config = config || {}; }
    static getStubConfig() { return {}; }
    getCardSize() { return 8; }
    getGridOptions() { return { columns: "full", min_columns: 6 }; }
    set hass(hass) {
      const lang = (hass.locale?.language || hass.language || "en").startsWith("de") ? "de" : "en";
      if (this._editor && lang === this._lang) { this._editor.hass = hass; return; }
      this._lang = lang;
      this._editor = new ShelfEditor(hass, TEXT[lang]);
      this.shadowRoot.replaceChildren(h("style", { textContent: CSS }), h("ha-card", {}, h("div", { class: "head" }, h("h2", {}, this._config.title || TEXT[lang].shelf)), this._editor.el));
    }
  }

  class PantryCard extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
    }

    setConfig(config) {
      this._config = config || {};
      if (this._grid) { this._lang = null; if (this._hass) this.hass = this._hass; }
    }

    static getStubConfig() { return {}; }
    getCardSize() { return 4; }
    getGridOptions() { return { columns: "full", min_columns: 6 }; }

    set hass(hass) {
      this._hass = hass;
      const lang = (hass.locale?.language || hass.language || "en").startsWith("de") ? "de" : "en";
      if (lang !== this._lang && !this._dialog?.open) {
        this._lang = lang;
        this._t = TEXT[lang];
        this._build();
      }
      const id = Object.keys(hass.entities || {}).find((e) => hass.entities[e].platform === "monsieur_cuisine" && hass.entities[e].translation_key === "pantry");
      const state = id && hass.states[id];
      const day = new Date().getDate();
      if (state === this._state && day === this._day) return;
      this._state = state;
      this._day = day;
      this._draw();
    }

    _build() {
      const t = this._t;
      this._state = undefined;
      this._day = null;
      this._grid = h("div", { class: "food" });
      this._note = h("div", { "aria-live": "polite" });
      this._dialog = h("dialog", { onclose: () => { this._openAll = false; this._dialog.replaceChildren(); } });
      const small = this._config.compact;
      this.shadowRoot.replaceChildren(h("style", { textContent: CSS + (small ? "ha-card { padding: 12px 14px; } .head { margin-bottom: 8px; }" : "") }),
        h("ha-card", {},
          h("div", { class: "head" }, h("h2", { style: small ? "font-size:1rem" : "" }, this._config.title || t.pantry),
            small ? h("button", { onclick: () => this._show(t.putTitle, this._form(true)) }, `+ ${t.enter}`)
              : h("button", { class: "icon", title: t.shelf, "aria-label": t.shelf, onclick: () => this._show(t.shelf, new ShelfEditor(this._hass, t).el) }, h("ha-icon", { icon: "mdi:cog-outline", "aria-hidden": "true" }))),
          small ? "" : this._form(),
          this._note, this._grid),
        this._dialog);
    }

    _error(err) { return h("div", { class: "msg error", role: "alert" }, err?.message || String(err)); }

    _show(title, ...body) {
      this._dialog.replaceChildren(h("div", { class: "head" }, h("h2", {}, title),
        h("button", { class: "icon", title: this._t.close, "aria-label": this._t.close, onclick: () => this._dialog.close() }, "✕")), ...body);
      if (!this._dialog.open) this._dialog.showModal();
    }

    async _call(domain, service, data, response) {
      return (await this._hass.callWS({ type: "call_service", domain, service, service_data: data, ...(response ? { return_response: true } : {}) })).response;
    }

    _date(due) { return new Date(`${due}T12:00`).toLocaleDateString(this._lang, { weekday: "short", day: "numeric", month: "numeric" }); }

    // Eingabe mit Vorschlag, wie lange es hält, schon beim Tippen
    _form(inDialog) {
      const t = this._t;
      const hint = h("div", { class: "guessed", "aria-live": "polite" });
      const box = h("div", { "aria-live": "polite" });
      let timer, run = 0, own = {}, last = [];
      const shown = () => last.map((i) => (own[i.name] ? { ...i, due: own[i.name], estimated: false, known: true, long: false } : i));
      const paint = () => {
        const items = shown();
        hint.replaceChildren(...items.map((i) => h("div", {}, h("strong", {}, i.name), " ",
          i.due ? h("span", {}, `${t.left(daysTo(i.due), i.estimated)} (${t.until} ${this._date(i.due)}) `,
            ...[-1, 1].map((n) => h("button", { class: "icon", style: "min-height:44px;margin:0 2px", "aria-label": `${i.name}: ${n > 0 ? "+" : "−"}1`, onclick: () => { own[i.name] = plus(n, i.due); paint(); } }, n > 0 ? "+1" : "−1")))
            : h("small", {}, i.long ? t.keeps : i.ask ? t.askAi : t.setLater))),
          ...(items.some((i) => i.estimated) ? [h("small", { style: "flex-basis:100%" }, t.onPack)] : []));
      };
      const look = async () => {
        const text = input.value.trim(), mine = ++run;
        if (text.length < 2) { last = []; paint(); return; }
        try {
          const res = await this._call("monsieur_cuisine", "add_to_pantry", { items: text, dry_run: true }, true);
          if (mine === run) { last = res.items; paint(); }
        } catch { /* Vorschau ist nur eine Hilfe */ }
      };
      const save = async () => {
        const text = input.value.trim();
        if (text.length < 2) { input.focus(); return; }
        clearTimeout(timer);
        run++;
        go.disabled = true;
        box.replaceChildren();
        try {
          // selbst verschobene Tage als festes Datum mitgeben
          const mine = Object.keys(own).length > 0;
          const res = await this._call("monsieur_cuisine", "add_to_pantry", { items: mine ? shown().map((i) => (own[i.name] || (i.due && !i.estimated) ? `${i.name} ${i.due}` : i.name)).join("\n") : text }, true);
          if (inDialog) box.replaceChildren(h("div", { class: "msg", role: "status" }, t.added(res.items.map((i) => i.name).join(", "))));
          input.value = "";
          own = {};
          last = [];
          paint();
          input.focus();
        } catch (err) {
          box.replaceChildren(this._error(err));
        } finally {
          go.disabled = false;
        }
      };
      const input = h("input", { type: "text", placeholder: t.pantryHint, "aria-label": t.putTitle, maxLength: 500, autocomplete: "off",
        oninput: () => { own = {}; clearTimeout(timer); timer = setTimeout(look, 250); }, onkeydown: (e) => { if (e.key === "Enter") save(); } });
      const go = h("button", { class: "main", onclick: save }, t.enter);
      if (inDialog) setTimeout(() => input.focus(), 50);
      const a = this._state?.attributes || {};
      const more = h("div", { class: "row", style: `margin-top:8px;${a.photos ? "" : "display:none"}` }, photoButtons(t, (files) => this._look(files)),
        h("button", { style: a.camera ? "" : "display:none", onclick: () => this._look() }, h("ha-icon", { icon: "mdi:fridge-outline", "aria-hidden": "true" }), " ", t.fridgeLook));
      if (!inDialog) this._more = more;
      return h("div", { style: inDialog ? "" : "margin-bottom:14px" }, h("div", { class: "put" }, input, go), more, hint, box);
    }

    // Fotos oder das Bild aus dem Kühlschrank ansehen lassen, dann bestätigen
    async _look(files) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" }, h("div", { class: "msg row", style: "align-items:center;margin-top:0" }, h("span", { class: "spin" }), h("span", { style: "flex:1" }, t.seeing)));
      const again = h("div", { class: "row" }, photoButtons(t, (more) => this._look(more)));
      const mine = this._looking = {};
      this._openAll = false;
      this._show(files ? t.photos(Math.min(files.length, 6)) : t.fridgeLook, box);
      try {
        const data = files ? { photos: await Promise.all(files.slice(0, 6).map((f) => upload(this._hass, f, t))) } : {};
        const { items } = await this._call("monsieur_cuisine", "read_pantry_photo", data, true);
        if (mine !== this._looking || !this._dialog.open) return;
        if (!items.length) { box.replaceChildren(h("div", { class: "msg warn" }, t.seenNone), again); return; }
        this._confirm(items, again);
      } catch (err) {
        if (mine === this._looking) box.replaceChildren(this._error(err), again);
      }
    }

    _confirm(items, again) {
      const t = this._t;
      const box = h("div", { "aria-live": "polite" });
      const rows = items.map((i) => {
        const tick = h("input", { type: "checkbox", checked: !i.there, "aria-label": i.name, onchange: () => count() });
        const name = h("input", { type: "text", value: i.name, maxLength: 120, "aria-label": t.ingredient });
        const date = h("input", { type: "date", value: i.due || "", "aria-label": `${t.bestBefore}: ${i.name}` });
        const note = [i.there && t.alreadyThere, i.read ? `${t.printed} · ${t.left(daysTo(i.due))}` : i.due ? `${t.guessedDate} · ${t.left(daysTo(i.due), true)}` : i.long ? t.keeps : i.ask ? t.askAi : t.setLater].filter(Boolean).join(" · ");
        return { i, tick, name, date, el: h("div", { class: "found" }, tick, name, date, h("small", {}, note)) };
      });
      const chosen = () => rows.filter((r) => r.tick.checked && r.name.value.trim());
      const go = h("button", { class: "main", onclick: async () => {
        go.disabled = true;
        try {
          // geschätzte Daten nicht mitgeben, sonst gelten sie als von der Packung
          await this._call("monsieur_cuisine", "add_to_pantry", { items: chosen().map((r) => ({ name: r.name.value.trim(), ...(r.date.value && (r.i.read || r.date.value !== r.i.due) ? { due: r.date.value } : {}) })) }, true);
          this._dialog.close();
          this._tell(t.added(chosen().map((r) => r.name.value.trim()).join(", ")));
        } catch (err) {
          box.replaceChildren(this._error(err));
          go.disabled = false;
        }
      } });
      const count = () => { const n = chosen().length; go.textContent = t.enterN(n); go.disabled = !n; };
      count();
      this._show(t.seen, h("div", { class: "muted" }, t.seenHint), ...rows.map((r) => r.el), box, h("div", { class: "row" }, go), again);
    }

    _items() { return this._state?.attributes?.items || []; }

    _tile(i) {
      const t = this._t;
      const n = i.due ? daysTo(i.due) : null;
      return h("button", { class: n === null ? "none" : n < 0 ? "over" : n <= (this._state.attributes.soon_days ?? 3) ? "soon" : "", onclick: () => this._edit(i) }, h("strong", {}, i.name),
        h("small", {}, n === null ? (i.guessing ? t.guessing : i.long ? t.keeps : t.noDate) : t.left(n, i.estimated)));
    }

    _draw() {
      const t = this._t;
      const items = this._items();
      if (this._more) {
        this._more.style.display = this._state?.attributes?.photos ? "" : "none";
        this._more.lastElementChild.style.display = this._state?.attributes?.camera ? "" : "none";
      }
      const max = this._config.max || Infinity;
      const cut = items.length > max ? items.slice(0, max - 1) : items;
      if (!this._state?.attributes?.list) { this._grid.replaceChildren(h("div", { class: "muted" }, t.pantrySetup)); return; }
      this._grid.replaceChildren(...(items.length ? cut.map((i) => this._tile(i)) : [h("div", { class: "muted" }, t.pantryEmpty)]),
        ...(cut.length < items.length ? [h("button", { class: "none", onclick: () => this._all() }, t.moreItems(items.length - cut.length))] : []));
      if (this._openAll) this._all();
    }

    _all() {
      this._openAll = true;
      this._show(this._t.pantry, h("div", { class: "food" }, this._items().map((i) => this._tile(i))));
    }

    _edit(i) {
      const t = this._t;
      this._openAll = false;
      const { list, shopping_list: shop } = this._state.attributes;
      const box = h("div", { "aria-live": "polite" });
      const act = async (...calls) => {
        try {
          for (const [service, data] of calls) await this._call("todo", service, data);
          return true;
        } catch (err) { box.replaceChildren(this._error(err)); return false; }
      };
      const set = async (due) => { if (await act(["update_item", { entity_id: list, item: i.uid, due_date: due }])) this._dialog.close(); };
      const gone = async (buy) => {
        const done = [["update_item", { entity_id: list, item: i.uid, status: "completed" }]];
        if (buy) done.unshift(["add_item", { entity_id: shop, item: i.name.replace(/^\d+([.,]\d+)?\s*(x|kg|g|ml|l)?\s+/i, "") }]);
        if (!await act(...done)) return;
        this._dialog.close();
        this._tell(buy ? t.rebought(i.name) : t.usedNow(i.name), () => this._call("todo", "update_item", { entity_id: list, item: i.uid, status: "needs_action" }));
      };
      const date = h("input", { type: "date", value: i.due || "", "aria-label": t.bestBefore, onchange: (e) => { if (e.target.value) set(e.target.value); } });
      this._show(i.name,
        h("p", { style: "margin:0 0 12px" }, i.due ? `${t.left(daysTo(i.due), i.estimated)} (${t.until} ${this._date(i.due)})` : i.long ? t.keeps : t.noDate),
        i.estimated && h("div", { class: "muted" }, t.onPack),
        h("h3", {}, t.bestBefore),
        h("div", { class: "days" }, [2, 4, 7, 14].map((n) => h("button", { onclick: () => set(plus(n)) }, t.left(n))), date),
        box,
        h("div", { class: "row" }, h("button", { class: "main", onclick: () => gone(false) }, t.usedUp),
          shop && h("button", { onclick: () => gone(true) }, t.rebuy),
          (this._config.recipes_path || cooks.size > 0) && (!i.due || daysTo(i.due) >= 0) && h("button", { onclick: () => this._cook(i.name) }, t.cookWith)));
    }

    _tell(text, undo) {
      clearTimeout(this._quiet);
      this._note.replaceChildren(...(text ? [h("div", { class: "msg row", style: "margin:0 0 10px;align-items:center" }, h("span", { style: "flex:1" }, text),
        undo && h("button", { onclick: async () => { try { await undo(); this._tell(""); } catch (err) { this._note.replaceChildren(this._error(err)); } } }, this._t.undo))] : []));
      if (text) this._quiet = setTimeout(() => this._note.replaceChildren(), 9000);
    }

    _cook(name) {
      this._dialog.close();
      pending = [name];
      const card = [...cooks][0];
      if (card) card._fromPantry(); else {
        history.pushState(null, "", this._config.recipes_path);
        dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
      }
    }
  }

  customElements.define(TAG, RecipesCard);
  customElements.define("monsieur-cuisine-pantry-card", PantryCard);
  customElements.define("monsieur-cuisine-shelf-life-card", ShelfCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: TAG, name: "Monsieur Cuisine: Meine Rezepte",
    description: "Rezepte hinzufügen (Link, Text oder Sprache), ansehen, bearbeiten, per KI ändern und löschen." });
  window.customCards.push({ type: "monsieur-cuisine-shelf-life-card", name: "Monsieur Cuisine: Haltbarkeiten",
    description: "Festlegen, wie lange Lebensmittel halten." });
  window.customCards.push({ type: "monsieur-cuisine-pantry-card", name: "Monsieur Cuisine: Vorrat",
    description: "Lebensmittel mit Ablaufdatum. Wie lange etwas hält, wird vorgeschlagen." });
})();
