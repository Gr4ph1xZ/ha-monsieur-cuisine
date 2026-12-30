# Changelog

All notable changes to this integration. Format based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Unofficial – not
affiliated with Lidl, SilverCrest or Tecpal.

## [0.24.0] – 2026-12-30
### Added
- Photos in the pantry card: take a picture of your shopping, a package or the open fridge. The AI lists the food it sees and reads printed best-before dates; you confirm before anything is added.
- Recipes from photos: photograph a page of a book, a magazine or a handwritten note (up to six photos), with an optional wish such as “without peppers”. A picture of the dish on the page becomes the recipe picture.
- Shelf lives can be changed: card `monsieur-cuisine-shelf-life-card`, or the cog in the pantry card. Your own values, general values (frozen, opened, cooked, how many days ahead to warn) and what was learned are in one place. Items with an estimated date are updated at once.
- Option “Fridge camera”: any camera or image entity that looks into the fridge can be evaluated the same way.
- Actions `read_pantry_photo`, `get_shelf_life`, `set_shelf_life`; `send_recipe` takes `photos`.
### Changed
- If the AI did not answer, missing dates are asked for again the next day.

Photos are scaled down on your device, lose location and camera data, go only to the AI chosen in the options and are deleted after reading (after seven days at the latest if a recipe failed).

## [0.23.1] – 2026-12-30
### Changed
- A machine that has switched itself off is shown as off (mode “ausgeschaltet”, cooking state `off`, speed and remaining time 0) instead of everything being unavailable. “Unavailable” now means a real connection problem.
### Fixed
- When the machine is switched on, the integration reconnects at once if its plug or power meter is chosen in the options. Before, this could take up to 15 minutes.
- Old live values no longer stay visible after the machine has gone quiet.

## [0.23.0] – 2026-12-30
### Added
- Pantry card (`monsieur-cuisine-pantry-card`): add food and see at once how long it usually keeps, adjust it with +1/−1, mark it as used up (optionally straight onto the shopping list) or look for recipes with it. `compact: true` and `max: 8` for a small overview.
- Everything on the pantry list without a date gets an estimated one, no matter where it was added (voice, phone, card). A date in the text counts: “Milch bis 5.1.”. About 400 foods are built in and need no internet; the configured AI is asked once for anything else.
- The estimate learns from dates you change by hand. Mince, fish and poultry never get longer that way.
- Action `add_to_pantry` and the sensor “Use soon”.
### Fixed
- Two wrong labels in the recipe editor (total time and the machine step).

## [0.22.2] – 2026-12-30
### Fixed
- Cookidoo recipes get their weighing steps and amounts again. This works without an AI and was skipped together with it in 0.22.0.

## [0.22.1] – 2026-12-30
### Fixed
- Recipes that already contain machine settings, such as those from Cookidoo, read cleanly now: ingredients the steps abbreviate (“Weizen” for “Weizenkörner”, “Öl” for “Olivenöl”) get their own weighing step in the right place, and what was just weighed in is no longer to be added again in the next step.
- The symbol for the dough setting is understood, so kneading steps get their time and speed.
- Steps are named after what the machine does (“Weizen mahlen”), not after pushing things down with the spatula.
- No air fryer button for steps in which the oven is only preheated while dough rests.
- Fractions such as ½ and ¼ are recognised on pages that write them as HTML codes.

## [0.22.0] – 2026-12-30
### Added
- **Recipes in progress**: the card shows live what is waiting, being read, changed or saved. You can add the next recipe right away; two are processed at the same time. Finished recipes leave the list, failed ones stay with the reason and can be retried or removed. Running ones can be cancelled. The list survives a restart of Home Assistant.
- Sensor “Recipes in progress”, actions `retry_job` and `remove_job`, field `background` of `send_recipe`, event `monsieur_cuisine_recipe_failed`.
### Fixed
- Cookidoo links entered in the combined field (`request`) could be sent to the chosen AI for the second version. They are never sent to an AI now, no matter how they are entered.

## [0.21.0] – 2026-12-30
### Added
- **Wishes next to a link**: write what you want changed right behind a recipe or video link, for example “without peppers” or “tofu instead of minced meat”. The recipe is changed before it is saved, in both versions. Excluded ingredients are checked afterwards; if one is still there, the recipe says so. Needs the AI chosen in the settings. Not possible for Cookidoo links, because those pages are never sent to an AI.
- `send_recipe` has the new field `instruction` for the same purpose in automations.

## [0.20.0] – 2026-12-30
### Added
- **What can I cook?** Pick ingredients and get matching recipes: your own and those from the Monsieur Cuisine catalog that fit your machine, with what they use up and what is still missing. Catalog recipes can be planned (they then show up on the machine) and put on the shopping list. Action: `suggest_recipes`.
- **Stock**: choose a to-do list with due dates in the settings. What expires within three days is shown in the card and preselected. Expired food is never suggested by itself.
- Search your recipes by ingredient, with the most common ingredients as buttons.
- **Oven to air fryer**: if you have an air fryer but no oven set up, oven steps get a button with converted values (20 °C less, 20 % shorter; 10 °C less for fan ovens), marked as an estimate.
- Kettles with their own boil mode: choose the select entity, then boiling and heating to a temperature are kept apart.
### Fixed
- Recipes from the catalog in the weekly planner can be opened in the card.

## [0.19.2] – 2026-12-30
### Fixed
- Plugs that report their power only every few minutes no longer keep the machine "disconnected" after it woke up: a newer message of the machine counts more than an older power reading.

## [0.19.1] – 2026-12-30
### Fixed
- The connection sensor and "Wake the machine" use the power meter: below 1 W the machine is off, even while the cloud still reports it as connected.
- The recipe card switches completely to the language of Home Assistant if it is loaded late.
- Planner events of own recipes no longer contain a broken link.

## [0.19.0] – 2026-12-30
### Added
- **Meal plan**: plan a recipe for a day with two taps. It goes into the weekly planner of your account, so the machine shows it too. The card shows what is planned today and in the next days. Meals without a recipe go into a calendar of your choice. Actions: `get_meal_plan`, `plan_meal`, `unplan_meal`.
- The weekly planner calendar can be edited in Home Assistant: an event with the name of one of your recipes plans that recipe.
- **Kitchen appliances**: add air fryer, kettle, oven or any other appliance to the integration by choosing the entities that control it. A matching recipe step then gets a button to set it, and a second one to start it. The kettle recognises boiling, hot and lukewarm water.
- **Restart by plug**: if an appliance cannot be reached, its plug is switched off and on again before it is set. Power is never cut while the power meter shows that it is working. "Wake the machine" does the same for the Monsieur Cuisine, which turns itself off after a few minutes. Action: `wake_machine`.
- The connection sensor follows the live channel and no longer lags up to 15 minutes behind.
- Card option `show`: `today` or `plan` for a small card with only the meal plan.
### Changed
- The action `set_air_fryer` is now `set_appliance`. The air fryer from 0.18 is moved automatically.
- Requires Home Assistant 2025.3 or newer.

## [0.18.1] – 2026-12-30
### Fixed
- Estimated salt and pepper are limited by the size of the dish.
- Changing an amount that the classic version does not mention keeps that version and its pictures.

## [0.18.0] – 2026-12-30
### Added
- **Air fryer from the recipe**: choose temperature, time and start of your air fryer in the options, then a recipe step sets it with one tap. Starting needs a second tap. Also as action `set_air_fryer`. Works with any air fryer Home Assistant can control.
- Weighing steps with an estimated amount start with "Richtwert (geschätzt)", so it is the first thing you read on the machine. The cooking guide shows a badge.
### Changed
- The machine version uses the scale and the motor wherever it makes sense.

## [0.17.3] – 2026-12-30
### Fixed
- The machine version only uses accessories the machine has (no grating disc).
- More careful estimates for baking times, for example raw potatoes in a gratin.

## [0.17.2] – 2026-12-30
### Fixed
- Only amounts and times that really are estimates are marked, including baking times in the machine version. Ingredients with their own weighing step are not listed a second time.
- Slow AI models get up to 15 minutes per answer.

## [0.17.1] – 2026-12-30
### Changed
- Machine version reads like a proper recipe: sensible order, fewer steps, less washing up in between, and amounts only where an ingredient goes in.
- When amounts are estimated, salt, pepper, oil or water are added if the dish needs them and the source forgot them (marked "geschätzt").
### Fixed
- Steaming always has water in the bowl first, and cooked potatoes are no longer mashed at high speed.

## [0.17.0] – 2026-12-30
### Added
- **New recipes are completed automatically.** Every missing amount, cooking time and oven temperature is estimated and marked "geschätzt" – not only when most of them are missing.
- Both versions are checked for gaps (unused ingredients, cooking steps without a time). The AI has to correct them once; what is still open is listed as a note.
### Fixed
- The total time includes estimated times and the machine's own cooking times.

## [0.16.1] – 2026-12-30
### Added
- Recipes with estimated amounts also get estimated times and temperatures where the source names none, marked "geschätzt".
### Fixed
- An ingredient listed twice (dough and topping) is shown at the step where each part is used.

## [0.16.0] – 2026-12-30
### Added
- **Missing amounts are estimated**, for example when a video names none. Estimates are always marked "geschätzt" – in the ingredient list, in the cooking guide, on the shopping list and in the weighing steps on the machine. Existing recipes: "Create second version" or "Rewrite machine version".
### Fixed
- Amounts such as "0,5 TL" were listed twice in a step.

## [0.15.2] – 2026-12-30
### Changed
- Every step names its ingredients **with amounts**, on the machine and in the cooking guide; "weigh everything" shows the full list.
- Step pictures are checked a second time against their step. Pictures that do not clearly fit are left out, and short videos are sampled more finely.

## [0.15.1] – 2026-12-30
### Fixed
- Machine version: hot contents are never mixed at high speed, except for puréeing.
- Pictures from videos: the best crop is chosen in a second look, so the dish is no longer cut off or hidden by captions.
- Cooking guide: steps such as "mix everything" list all remaining ingredients.

## [0.15.0] – 2026-12-30
### Added
- **Cooking guide** for the classic version: full screen, one step at a time, made for a tablet or fridge display. Large text, step picture, temperature and heat highlighted, timers with one tap, and the ingredients needed for each step. Swipe or tap to move on; the screen stays on, and you can continue after closing.
- **Videos are kept** with their recipe, so you can watch them again in the recipe and in the cooking guide. For existing recipes, use "Pictures from video". Can be turned off in the options.

## [0.14.0] – 2026-12-30
### Added
- **Two versions of every new recipe**: one for the machine that really uses the scale, times and speeds, and a classic one by hand. Switch between them in the card. Existing recipes get their second version with one tap (action `create_versions`); the previous text is kept as the classic version. The option can be turned off.
- Every ingredient in grams gets its own weighing step – even without an AI, and for oven and air fryer recipes.
- **Shopping list: choose first.** Tick what you need; oil, salt, spices and spoonfuls are not preselected, and things you leave out twice in a row are not suggested again. `add_to_shopping_list`: `selected` and `dry_run`.
- **Pictures from the video**: an AI with image recognition picks the best photo of the finished dish and matching pictures for the steps. Also for existing recipes ("Pictures from video", action `refresh_pictures`).
### Changed
- Portrait pictures are cropped to landscape around the dish.
- Without a selection, staples are no longer put on the shopping list.
- The option "Add missing machine settings" is replaced by "Save recipes in two versions" (on by default).
### Fixed
- Titles and long steps are no longer cut off with "…"; long texts continue in the next step.

## [0.13.2] – 2026-12-30
### Fixed
- Ingredients are no longer dropped because of singular/plural or missing umlauts in the source, and each is listed once.
- A note appears when a source gives no amounts at all.

## [0.13.1] – 2026-12-29
### Fixed
- Video add-on: starts at once and loads its parts in the background, most important first. Slow connections no longer lose the download; until it is ready, the card says so.

## [0.13.0] – 2026-12-29
### Added
- Card: **add recipes** from one field – a link, a copied recipe or just a wish. The AI writes a recipe for the machine and says so.
- Card: **voice input** using your speech-to-text entity; you check the text before anything is created.
- **Shopping list** of your choice (any to-do list): tick a box while adding, or tap the button in a recipe. Existing items are extended, nothing is added twice. Action `add_to_shopping_list`.
- Videos that show the recipe only **on screen** – with or without sound – are read from still frames by an AI that understands images.
- Recipes linked in a video description are used directly.
- Recipes in **other languages** are translated to German; every amount is checked against the original.
- `send_recipe`: `request` and `add_to_shopping_list`.
### Changed
- The video add-on no longer needs operating system packages; if the build has no network, it fetches its parts on first start.

## [0.12.0] – 2026-12-29
### Added
- The video helper is now a Home Assistant **add-on** in this repository; paste a video link and you are done.
- Spoken recipes are transcribed with a speech-to-text entity of your choice, no extra key needed.
- Videos that only list ingredients: the AI writes the preparation and says so clearly.
- Articles with several recipes are read as one main recipe (needs an AI task); missing times are estimated from the steps.
- WebP pictures are converted; pages that refuse access say so.
- `send_recipe`: `return_errors` returns the reason instead of failing.

## [0.11.0] – 2026-12-29
### Added
- `send_recipe` accepts free `text`, e.g. a copied Instagram caption (needs an AI task).
- Optional self-hosted **video helper** (`video-helper/`) for Instagram, TikTok and YouTube links: caption first, spoken text only if needed.
- Recipes without a picture get a neutral placeholder, so they show up on the device.

## [0.10.1] – 2026-12-29
### Fixed
- Card: *Edit* did not open.
- Weighing steps now name the target weight in title and text, because the device does not show it.

## [0.10.0] – 2026-12-29
### Added
- **Add machine settings with AI**: for recipes that name no speeds and times, as a button on the card (with preview) and, if switched on in the settings, automatically when sending. Ingredients and amounts are never changed.
- Reverse is limited to speed 3, as stated in the manual.

## [0.9.0] – 2026-12-29
### Added
- **Recipe card** `custom:monsieur-cuisine-recipes-card`: view, edit and delete your recipes, or change them with AI after a preview.
- Actions `list_recipes`, `get_recipe`, `update_recipe`, `suggest_recipe_change`, `delete_recipe`.
### Fixed
- Recipes with a picture but without times were rejected.
- Overwriting a recipe without a new picture sent the old picture in the wrong format.
- *Own recipes* no longer counts deleted recipes.

## [0.8.0] – 2026-12-29
### Added
- **Settings dialog** (gear icon): choose which AI tasks read unclear recipe pages. Off by default.
### Changed
- Links, issue tracker and setup guide point to this fork. Requires Home Assistant 2025.1 or newer.
### Docs
- Browser helper: state clearly that the optional Cookidoo import reads and transfers session cookies.

## [0.7.0] – 2026-12-29
### Added
- `send_recipe` can fall back to an `ai_task` entity; the answer is checked against the page.
### Fixed
- New recipes with a picture are now really set to "private" and show up on the device.

## [0.6.0] – 2026-12-29
### Added
- Recipes from articles without recipe data and from recipes linked in Chefkoch magazine posts.
### Fixed
- Amounts such as "1 1/2", "ca." and heaped spoons.

## [0.5.0] – 2026-12-29
### Added
- Cookidoo recipes via a session cookie passed on by the browser helper; recipe pictures.

## [0.4.13] – 2026-10-14
### Added
- **Debug dump of the raw live frame.** With debug logging enabled, every live
  message is logged once as `MC-Live Rohframe: model=… extraInfo=… hexCommand=…`,
  **before** the model gate. This lets testers with other models
  (MC Compact/Connect/Plus) capture their raw data for decoding without owning a
  packet sniffer. Debug-level only; may contain device ID / recipe data, so
  anonymize before sharing.

## [0.4.12] – 2026-10-14
### Changed
- **Notification blueprint now alerts only on device-initiated events** – a step
  that ran out on its own, the whole process finishing, or the target temperature
  being reached. Step changes/cancels *you* trigger no longer notify (you're
  standing at the device anyway); detected via the previous state
  (`from_state == 'running'`). Adds a "target temperature reached" message and
  fixes a stray "None" when a step has no text. Verified against the real device.
  (Built by Code, integrated here.)

### Docs
- **Repo moved to English** for its public face: README wording, issue templates
  and the Changelog headings. The integration's in-app texts are now **English by
  default** (`strings.json`); **German ships as a translation** (`translations/de.json`).
- No core functionality change; 172 tests green.

## [0.4.11] – 2026-10-14
### Presentation
- **Eigenes Icon** (`custom_components/monsieur_cuisine/brand/icon.png` +
  `icon@2x.png`, eigenes Design, kein Hersteller-Logo) – erscheint in HACS und
  deckt zugleich den HACS-brands-Rückfallpfad ab.
- **README** mit Logo, Badges (Tests, hassfest, HACS, Release, Lizenz) und
  **„In HACS öffnen"-Button** (My-Home-Assistant, 1-Klick-Repo).
- **Issue-Vorlagen** (Fehler/Wunsch) mit Hinweis „keine Zugangsdaten/Tokens/
  Geräte-IDs posten".
- **Workflows aufgeteilt** in `tests`, `hassfest`, `hacs` – damit jeder Check
  ein eigenes (grünes) Badge hat.
- Keine Funktionsänderung; 172 Tests grün.

## [0.4.10] – 2026-10-14
### Fixed – getting CI/validation green
- **hassfest:** Übersetzungstexte dürfen **keine URLs** enthalten. Der
  Browser-Helfer-Link im Schritt `user` steht jetzt als Platzhalter
  `{helper_link}` in `strings.json`/`translations` und wird im Config-Flow über
  `description_placeholders` gefüllt (Link bleibt klickbar).
- **hassfest-Warnung** behoben: `CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)`
  in `__init__.py` (Integration hat keine YAML-Konfiguration).
- **Test-Workflow:** installiert jetzt `aiohttp` (für den Koordinator-Test
  nötig; vorher nur `pytest`).

### Note
- **HACS-Validierung** bleibt rot, bis die GitHub-**Topics** gesetzt sind und ein
  **brands**-Icon vorliegt (`brand/icon.png` oder PR an `home-assistant/brands`).
  Vermerkt in `hacs-default-checkliste.md`. Keine Funktionsänderung; **172 Tests** grün.

## [0.4.9] – 2026-10-14
### Added
- **Schritt-Text und Gesamtzahl.** Der Schritt-Sensor zeigt weiterhin die
  Nummer als Zustand, bekommt aber Attribute dazu: `text`, `schritte_gesamt`,
  `titel` und `schritt_modus`. Damit lässt sich „Schritt 8 von 8: Dampfgaren"
  anzeigen, ohne am Gerät zu stehen.
- `McClient.get_recipe(id)` holt das Rezept über **`api/v2/recipes/{id}`**.
  Der v1-Pfad liefert `servingSizes` nur mit `amount` und `id`, also ohne
  Schritte – im APK ist `UrlConstant.Recipe.RECIPES_ID` zwar auf v1 deklariert,
  wird dort aber nirgends benutzt (toter Code, der in die Irre führt).
- Der Live-Coordinator lädt das Rezept **einmal bei Rezeptwechsel** nachträglich
  und hält es im Speicher – nicht pro Frame, der Strom pusht im Sekundentakt.
  Scheitert der Abruf, bleibt es bei der blanken Schrittnummer.
- Neu: `mcbridge/steps.py` mit der reinen Auswahllogik (kein Netz, kein HA).

### Wichtig dabei – drei Stolperfallen, am echten Rezept geprüft
- **Die Gesamtzahl hängt an der Portionsgröße.** Bei „Kartoffeln kochen"
  (ID 57325) hat die 6-Portionen-Größe **7** Schritte, die anderen **8**. Blind
  `servingSizes[0]` zu nehmen zeigt irgendwann „Schritt 7 von 8". Gewählt wird
  daher nach `currentServingSizeId` aus dem Strom, sonst
  `defaultServingSizeId`, sonst die erste.
- `currentServingSizeId` passt auf `servingSizes[].id` (kleine Ordnungszahlen
  1, 2, 3) – **nicht** auf `amount` (4, 2, 6).
- `description` kann **leer** sein; dann trägt `name` den Text (Schritt
  „Dampfgaren"). Die Anzeige fällt entsprechend zurück.
- `stepIndex` aus dem Strom ist **1-basiert** und bildet direkt auf `step` ab
  (am Gerät geprüft: Dampfgar-Schritt meldete 8, `step` war 8). Rückfälle über
  `order` und die Listenposition sind eingebaut.

### Nicht übernommen
- `deviceSetting` aus dem Rezept wird **nicht** als Zustand ausgegeben, nur
  `mode` als Attribut. Es ist kein verlässliches Abbild: Beim Dampfgar-Schritt
  steht dort `temperature: 0` und `speed: null`, während das Gerät 120 °C und
  Stufe 1 fuhr. Nur `time: 900` stimmte. Ist-Werte kommen weiter aus dem Strom.

### Tests
- Neu: `tests/test_steps.py` mit 26 Fällen – Portionsgrößen-Auswahl samt
  Rückfällen, unterschiedliche Schrittzahlen je Größe, leeres `description`,
  1-basierte Zuordnung und die Attribute für den Sensor. Der Prüfstand bildet
  die Eigenheiten des echten Rezepts nach; die Logik wurde zusätzlich gegen die
  echte API-Antwort gegengeprüft. Gesamt **172 Tests**.

## [0.4.8] – 2026-10-13
### Fixed
- **„verstrichen"-Attribut der Restzeit.** Beim Countdown zeigte es die Restzeit
  statt der verstrichenen Zeit. Jetzt wird es aus **Gesamt − Rest** abgeleitet,
  wenn der Dienst keine verstrichene Zeit mitschickt (MC3.0 und MC0.5).

### Changed
- **Diagnose-Logzeilen (`MC-…`) auf `debug` gesenkt**, soweit sie Routine sind
  (Callback-Ablauf, „Einloesung erfolgreich"). Echte Fehler bleiben `warning`.
  Das Log ist im Normalbetrieb damit ruhig.

### HACS preparation
- **`hacs.json`** im Repo-Root (Anzeigename, README-Anzeige).
- **GitHub-Workflows** `.github/workflows/`: HACS-Action + hassfest (Validierung)
  und eine Test-CI (pytest).

### Added
- **Blueprint** `blueprints/automation/monsieur_cuisine/koch_benachrichtigung.yaml`:
  Push-Mitteilung bei fertigem Schritt (`step_done`) und/oder fertigem Rezept/
  Vorgang (`done`/`recipe_done`), Ziel-Dienst und Umfang wählbar.

### Tests
- `tests/test_status_frame.py` + `tests/test_live_status.py`: „verstrichen"-
  Ableitung für TLV und MC3.0. Gesamt **146 Tests**.

## [0.4.7] – 2026-10-13
### Docs
- **README und `FUNKTIONSWEISE.md` an die v0.4.6-Entitäten angepasst.** Die
  Beschreibungen nannten noch die entfernten Entitäten (Ist-Temperatur, Deckel,
  Fehlercode) und keine der neuen.
  - README: Status v0.4.7; „Live cooking status" und die Entitätenliste neu
    (Kochzustand, Betriebsart, Ziel-Temperatur, Stufe, Restzeit, Rezept, Schritt;
    Binärsensoren Vorheizen/Waage/Cloud-Verbindung). Hinweis ergänzt, dass der
    MC3.0 ein Befehls-Echo schickt – keine Messwerte (Ist-Temp/Deckel/Fehlercode).
  - `FUNKTIONSWEISE.md`: `hexCommand` beim MC3.0 als Befehls-Echo beschrieben;
    Modellunterschiede und Grenzen auf „Messwerte über die Cloud nicht verfügbar"
    aktualisiert; neue Entitätenliste und der `DONE`/`RECIPE_DONE`-Hinweis für
    Benachrichtigungen; Schritttext/Gesamtzahl als offener Punkt.
- Keine Code-Änderung; **145 Tests** unverändert grün.

## [0.4.6] – 2026-10-13
### Removed – values the cloud doesn't expose
Am Testabend mit dem echten Gerät gemessen (vier Mitschnitte, 150 Frames):
- **Ist-Temperatur**: 2 Minuten Heizen von kalt auf 100 °C – kein Byte wandert
  mit, kein Feld in `extraInfo`. Auch der Griff „Ziel 130 → 65 °C bei kochendem
  Topf" (Heizung zwangsweise aus) änderte nichts.
- **Deckel**: nicht übertragen. Selbst PAUSE und STOP stehen nicht im Rahmen.
- **Fehlercode**: „Topf zu heiß" stand auf dem Display, das Gerät kochte weiter,
  `commandType` blieb `RUNNING` – kein Feld, kein Byte.

Die drei Entitäten standen dauerhaft auf „unbekannt" und sind raus.

### Added
- **Betriebsart** (`sensor`): aus **Byte 19** des Rahmens, das der
  Geräte-Nummerierung folgt (`DeviceConstants.CookModeConstants`). Live belegt:
  1 manuell, 3 dämpfen, 5 kneten. Hier ist der Rahmen die **bessere** Quelle –
  beim Kneten schickte der Dienst `extraInfo.cookMode = 124`, einen Wert ohne
  Tabelle, während Byte 19 klar „kneten" sagte. Bei Rezepten wechselt die
  Betriebsart pro Schritt.
- **Rezept** (`sensor`): Name des laufenden Rezepts, mit Rezept-ID, Bild-URL und
  Portionsgröße als Attribute. Diese Felder schickt der Dienst nur im
  Rezeptbetrieb (`type == 1`).
- **Schritt** (`sensor`): Nummer des laufenden Rezeptschritts.
- **Vorheizen** (`binary_sensor`): aus `isPreHeat`. Der Wechsel von an auf aus
  **ist** das Signal „Zieltemperatur erreicht" – erst danach läuft der
  Schritt-Timer. Es gibt nur im Rezeptbetrieb eine Vorheizphase.
- **Waage** (`binary_sensor`): `cookMode == 17`. Das Gewicht überträgt der
  Dienst nicht, nur die Tatsache, dass gewogen wird.
- **Drehrichtung** als Attribut der Betriebsart, aus Byte 17 (im Knetprogramm
  wechselt es – Deutung als Linkslauf noch zu bestätigen).

### Notee für Automatisierungen
- Fertig-Meldung: auf `done` oder `recipe_done` hören, **nicht** auf
  `step_done` – sonst meldet es jeden Zwischenschritt. Beobachtet wurden
  `PREPARE`, `START`, `RUNNING`, `PAUSE`, `RESUME`, `STOP`, `DONE`,
  `STEP_DONE`, `STEP_STOP`, `RECIPE_DONE`.
- Zustandswechsel kommen in 1–2 s als Ereignis, dazwischen alle 10 s ein
  Herzschlag. Nach `DONE` endet der Strom.
- „Vorheizen" bleibt bei Zielen über dem Siedepunkt dauerhaft an (Dampfgaren
  mit 120 °C: der Fühler sieht nie mehr als 100 °C). Das ist korrekt.
- Im Knetprogramm schwankt die Stufe im Intervall zwischen 0 und 4.

### Tests
- 19 neue Fälle: Betriebsart aus Byte 19 (inkl. unbekannter Wert), Drehrichtung,
  der gemessene Knetschritt, Rezeptfelder, manueller Betrieb ohne Rezeptfelder,
  alle beobachteten Zustände, und dass Byte 19 den unbrauchbaren
  `cookMode = 124` schlägt. Gesamt **145 Tests**.

## [0.4.5] – 2026-10-13
### Fixed
- **Live-Status erholt sich nach langer Geräte-Pause von allein.** Beim
  Live-Test am 13.10. standen die Sensoren still: Werte eingefroren seit Stunden,
  Cloud-Verbindung „off", und erst ein Neuladen der Integration brachte sie
  zurück. Ursache war **nicht** das Gerät (es war tagelang aus und wurde erst zum
  Test eingeschaltet), sondern der Live-Strom:
  * **Kein Keepalive am gRPC-Kanal.** Liegt der Strom lange still (Gerät aus),
    kann die TCP-Verbindung unbemerkt sterben (NAT-/Idle-Timeout). Der Client
    merkte das nie – `async for` hing für immer, der Reconnect lief nie wieder an.
    Jetzt sendet der Kanal Keepalive-Pings; eine tote Verbindung fällt als Fehler
    auf und wird neu aufgebaut.
  * **Reconnect holte keinen frischen JWT.** `token()` erneuerte nur, wenn der
    Token fehlt, nicht wenn er abgelaufen ist – ein Neuaufbau wäre mit totem
    Token ins Leere gelaufen. Vor jedem Neuaufbau wird jetzt ein frischer Token
    erzwungen (der allererste Verbindungsaufbau nutzt den gespeicherten weiter).
  * **Watchdog.** Kommt über `LIVE_WATCHDOG` (15 min) keine Meldung, wird der
    Strom mit frischem Token neu aufgebaut – Sicherheitsnetz zusätzlich zum
    Keepalive. Ein sauberes Strom-Ende zieht die Wartezeit nicht hoch; nur echte
    Fehler laufen in die wachsende Backoff-Zeit.

### Tests
- Neu: `tests/test_live_reconnect.py` – Keepalive-Optionen am Kanal, Watchdog
  baut neu auf und erzwingt dabei einen frischen Token, normale Meldung wird
  verarbeitet. Gesamt **126 Tests**.

## [0.4.4] – 2026-10-13
### Added
- **Erneute Anmeldung (Reauth) ohne Löschen.** Wird die gespeicherte Sitzung
  ungültig (z. B. Passwortwechsel bei Lidl oder längere Pause), wirft der Abruf
  `ConfigEntryAuthFailed` – HA bietet jetzt einen **„Erneut anmelden"**-Knopf.
  Der Flow (`async_step_reauth` → `reauth_confirm` → Browser-Helfer-Login)
  **frischt den bestehenden Eintrag auf** statt einen zweiten anzulegen; Gerät
  und Einstellungen bleiben. Meldet sich ein **anderes** Konto an, bricht er mit
  `reauth_account_mismatch` ab. Neue Texte in `strings.json` + de/en.
- **Config-Entry-Migration (`async_migrate_entry`).** Hebt einen Eintrag beim
  Versionssprung aufs aktuelle Format, **ohne neue Anmeldung** – die Tokens
  bleiben erhalten, nur Felder ziehen um. Erster Schritt v1 → v2: `refresh_token`
  → `lidl_refresh_token`. Die reine Umzugslogik steht HA-frei in `migration.py`
  (`migrate_data`); ein Downgrade (Eintrag neuer als der Code) wird abgelehnt.

### Background
- Damit ist beantwortet, was bis dahin ungetestet war: **Ein Update der
  Integration erzwingt keine neue Anmeldung.** Die Anmeldung liegt im
  Config-Eintrag (`.storage`), den ein HACS-Update nicht anfasst; der JWT wird
  ohnehin automatisch erneuert. Die beiden neuen Bausteine sichern die zwei
  Restfälle ab: Format-Änderung (Migration) und serverseitig entzogene Sitzung
  (Reauth).

### Rule
- `McConfigFlow.VERSION` nie anheben, ohne in `migration.migrate_data` einen
  Umzug **und** einen Test zu ergänzen. Ein Test wacht darüber, dass
  `VERSION == migration.CURRENT_VERSION`.

### Tests
- Neu: `tests/test_migration.py` (v1→v2-Umzug, keine Seiteneffekte, Versions-
  Gleichheit) und `tests/test_reauth.py` (Hinweis zuerst, External Step,
  Eintrag-Auffrischung + reload, Konto-Mismatch). Gesamt **123 Tests**.

## [0.4.3] – 2026-10-13
### Docs
- **Nutzer-Doku von erledigten Entwicklungsthemen bereinigt.** In `README.md`,
  `docs/EINRICHTUNG.md` und `docs/FUNKTIONSWEISE.md` standen noch Hinweise auf
  inzwischen gelöste Probleme und entfernte Anmeldewege. Wer über HACS neu
  installiert, bekommt immer die aktuelle Version; solche Versions-Notizen
  gehören in diesen Änderungsverlauf, nicht in die Anleitung.
  - `EINRICHTUNG.md`: die beiden historischen Login-Fehler (Dialog-Hänger bis
    v0.3.2/0.3.3, Doppel-Einlösung `invalid_grant` v0.3.3) aus „Problemlösung"
    entfernt – die vier aktuellen Symptom-Punkte bleiben. „In Arbeit: Live-Status"
    entfernt (ist deployt). „Was du bekommst" um **Live-Status** (Kochzustand,
    Temperaturen, Stufe, Restzeit, Fehlercode, Deckel), **Einkaufsliste** (To-do)
    und **Wochenplaner** (Kalender) ergänzt. Verweis auf die bis 0.3.9 entfernten
    Anmeldewege gestrichen.
  - `README.md`: Status auf v0.4.3; Satz über die in 0.4.0 entfernten Wege
    (Lesezeichen/manuell) gestrichen – die Begründung für den einen Weg bleibt.
  - `FUNKTIONSWEISE.md`: „Drei Anmeldewege" → der eine Weg über den Browser-Helfer.
- Keine Code-Änderung; **114 Tests** unverändert grün.

## [0.4.2] – 2026-10-13
### Fixed
- **Die Lidl-Anmeldung öffnete sich beim Hinzufügen sofort**, ohne Vorab-Hinweis
  (Folge des Umbaus in 0.4.0: `async_step_user` gab direkt den External Step
  zurück). Wer nicht wusste, dass dafür der Browser-Helfer laufen muss, stand
  vor einer Lidl-Seite, die nichts zurückmeldet.

  Jetzt kommt zuerst ein **einzelner Hinweis-Schritt** ohne Eingabefeld:
  „Browser-Helfer bereit?" samt Installationslink. Erst nach **Absenden** folgt
  der External Step mit der Lidl-Anmeldung. Kein Menü – nur dieser eine Hinweis.

### Changed
- Der External Step heißt jetzt `login` (`async_step_login`), der Hinweis bleibt
  `user`. Die Empfangs-Adresse findet den Schritt über die `step_id`, also ohne
  Änderung am Callback.
- Texte für beide Schritte in `strings.json` und den Übersetzungen (de + en);
  der Installationslink des Helfers sitzt jetzt im Hinweis-Schritt, wo er vor
  der Anmeldung gelesen wird.

### Unchanged
- Die Doppel-Treiber-Logik aus 0.4.1 (`DATA_FLOW_FINISHING`, `_redeem_once`,
  Vortritt für den Dialog, `already_configured` als Erfolg) und die
  Empfangs-Adresse selbst: nicht angetastet.

### Tests
- Neu in `tests/test_redeem_once.py`: der erste Aufruf muss ein **Formular**
  liefern und dabei weder einen `state` anlegen noch eine Adresse öffnen; nach
  dem Absenden kommt der External Step mit `step_id="login"`; der Code läuft
  über `async_step_login` herein. Gegen 0.4.1 scheitern sie mit
  `assert 'external' == 'form'`. Gesamt **114 Tests**.

## [0.4.1] – 2026-10-13
### Fixed
- **Ersteinrichtung zeigte zwei Fehlerdialoge, obwohl sie klappte.** Der Eintrag
  wurde angelegt, danach erschienen „Invalid flow specified" auf der
  Integrationsseite und „Anmeldung nicht abgeschlossen (already_configured)" auf
  der Callback-Seite.

  Ursache war **nicht**, dass die „ein Treiber"-Logik gefehlt hätte – sie war da,
  aber ihr Signal war unzuverlässig. Die Empfangs-Adresse fragte „steht der Flow
  noch in HAs `async_progress`?". HA entfernt ihn dort aber erst, **nachdem** der
  Eintrag angelegt **und eingerichtet** ist (erster Coordinator-Abruf übers Netz
  inklusive). Das dauert länger als die zwei Sekunden Vortritt – die
  Empfangs-Adresse hielt den Dialog für untätig und lief ein zweites Mal los.
  Der zweite Durchlauf brach mit `already_configured` ab (Fehlerseite) und
  entfernte dabei den Flow, worauf der noch laufende Aufruf der Oberfläche in
  `UnknownFlow` lief („Invalid flow specified").

  Zwei Änderungen:
  * `async_step_finish` **beansprucht** den Abschluss jetzt synchron beim
    Betreten (`DATA_FLOW_FINISHING` in `hass.data`). Die Empfangs-Adresse wartet
    auf diese Markierung statt auf `async_progress` und hält sich heraus, sobald
    der Dialog angetreten ist – im Normalfall nach Millisekunden.
  * `already_configured` gilt auf der Callback-Seite als **Erfolg**, nicht als
    Fehler. Es bedeutet genau das: jemand anderes war schneller. Echte Abbrüche
    (`invalid_auth`, `cannot_connect`) bleiben Fehler.
- `McConfigFlow.async_remove()` räumt Token und Beanspruchung auf, wenn HA den
  Flow verwirft – etwa wenn der Nutzer den Dialog abbricht.

### Tests
- `tests/test_callback_flow.py`: vier neue Fälle, darunter die Reproduktion
  (Dialog hat beansprucht, Flow steht aber noch in `async_progress` → kein
  zweiter Aufruf, keine Fehlerseite) und die Beanspruchung mitten in der
  Vortrittszeit. Gegen v0.4.0 scheitern sie mit `assert 400 == 200`.
- `tests/test_redeem_once.py`: Doppel-Aufruf von `finish` ergibt **genau einen**
  Eintrag (Unique-ID-Schutz von HA im Testdoppel nachgebildet), die
  Beanspruchung wird gesetzt, `async_remove` räumt auf. Gesamt **111 Tests**.

### Known limitation
- Träte die Oberfläche erst **nach** Ablauf der Vortrittszeit an (also später als
  zwei Sekunden), könnte sie weiterhin als Zweite in den Abschluss laufen und
  einen Hinweis zeigen. Im Normalfall meldet sie sich nach Millisekunden; diese
  Lücke lässt sich ohne Eingriff in HAs Flow-Verwaltung nicht ganz schließen.

## [0.4.0] – 2026-10-13
### Changed – user-facing
- **Nur noch ein Anmeldeweg: der Browser-Helfer.** Das Auswahlmenü beim
  Hinzufügen ist weg; die Einrichtung geht direkt in den Login. Die Wege
  „Ohne Zusatzprogramm (Lesezeichen)" und „Manuell (Quelltext einfügen)" sind
  **vollständig entfernt** – sie waren in Chrome nicht zuverlässig: die
  Weiterleitung auf die App-Adresse wird dort stillschweigend verworfen, und die
  `form_post`-Seite mit dem Code ist flüchtig (Chrome unterbricht sie mit der
  „nicht sicher"-Warnung).
- `async_step_user` ist jetzt der Login-Schritt selbst (vorher `async_step_auto`
  hinter einem Menü). Wer die Integration erneut hinzufügt, landet sofort im
  gewohnten „Website öffnen".

### Removed
- Flow-Schritte `async_step_bookmark` und `async_step_manual`.
- `McLoginView` samt Lesezeichen-Hilfsseite, `LOGIN_PATH`, Eingabefeld
  `redirect_url`.
- In `mcbridge/auth.py`: der Parameter `response_mode` von `authorize_url`
  (Weg A braucht den Query-Modus, und der ist die Vorgabe) sowie `extract_code`
  und `code_from_redirect` – beide gab es nur für die entfernten Wege.
- Alle zugehörigen Texte in `strings.json` und den Übersetzungen (de + en),
  einschließlich des nun gegenstandslosen `error`-Blocks.

### Unchanged
- `McCallbackView` und `ensure_views` bleiben – Weg A braucht die
  Empfangs-Adresse, und sie muss schon während des Dialogs registriert sein.
- Einmal-Einlösung (`_redeem_once`), Vortritt für den offenen Dialog,
  Live-Status, Einkaufsliste und Wochenplaner: nicht angetastet.

### Tests
- `tests/test_auth_code.py` → `tests/test_authorize_url.py`, neu geschrieben für
  den einen Weg (Rückleit-Adresse, state, PKCE, Pflichtparameter, kein
  `response_mode`). `tests/test_redeem_once.py` prüft jetzt `async_step_user`.
  Gesamt **105 Tests**.

### Doku
- README und `docs/EINRICHTUNG.md` beschreiben nur noch den Helfer-Weg, mit der
  Begründung, warum ein Zusatzprogramm nötig ist.

## [0.3.9] – 2026-10-13
### Docs
- README aktualisiert: Live-Status-Sensoren sowie Einkaufsliste/Wochenplaner
  sind **erledigt** (vorher „geplant"); Entitätenliste und Tabelle der
  unterstützten Modelle ergänzt; Hinweis, dass die Integration nur liest und
  keine Steuerbefehle sendet.
- Neu: `docs/FUNKTIONSWEISE.md` – wie die Integration arbeitet (Modell-Abdeckung,
  Live-Status über gRPC, Einkaufsliste/Kalender, Anmeldung, Rezepte, Grenzen),
  ohne interne Details des dekompilierten App-Codes.

## [0.3.8] – 2026-10-13
### Fixed
- **`extraInfo` wurde beim MC3.0 nicht ausgewertet.** Seit 0.3.5 las
  `decode_extra_info` die Feldnamen des **MC0.5** (`temperatureValue`,
  `speedLevel`). Der MC3.0 benutzt laut App-Quellcode aber `ExtraInfoEntity`
  mit `temperature` und `speed` – beide Werte blieben deshalb leer. Jetzt
  greifen **beide** Namenssätze; `-1` gilt als „nicht vorhanden".
- **Stufe aus `extraInfo` wird nicht mehr halbiert.** Die App gibt sie
  unverändert an die Anzeige weiter (`fe/b.java`, `fe/c.java`); nur der Rohwert
  aus dem Hex-Rahmen ist ein Doppelwert. Die Halbierung bleibt dort.
- `extraInfo` mit `command != 1` wird vermerkt (die App wertet nur `1` aus),
  aber nicht verworfen.

### Docs
- Modell-Abdeckung aus dem APK geklärt: **MC3.0** (Smart) und **MC0.5**
  (Compact) sind IoT-/live-fähig, **MC2.0** und **MC1.1** nicht. Die App
  klassifiziert über die **Geräte-ID** (`MC30` ist die Vorgabe). Ein Parser mit
  zwei Zweigen deckt beide Formate ab – genau so ist `status.py` gebaut.
- Negativbefund: die App enthält **keinen** Bild-Upload und **kein** Anlegen
  von Rezepten – dieser Weg liegt in der Website-API, nicht im APK.
- Der Steuerbefehl-Katalog (`iot/v1/sendCommand`) ist als reine Referenz
  festgehalten; diese Integration sendet nichts davon.
- Die ausführlichen Befunde liegen in den (privaten) Projektunterlagen; eine
  bereinigte öffentliche Fassung folgt erst nach Freigabe.

### Security
- Georgs echte `user_id` durch einen Dummy ersetzt (`tools/grpc_status.py`
  sowie `tests/test_live_status.py`). **Hinweis:** in der bereits
  veröffentlichten Historie (Commit `31c1f1f`) steht sie noch.

### Tests
- `tests/test_live_status.py` um die MC3.0-Feldnamen erweitert (eigener
  Namenssatz, `-1` als „fehlt", fehlende Ist-Temperatur und Fehlercode,
  `command`-Vermerk). Gesamt **114 Tests**.

## [0.3.7] – 2026-10-13
### Changed
- Einkaufsliste und Wochenplaner hängen jetzt am Monsieur-Cuisine-Gerät statt
  frei zu stehen. Dadurch heißen sie eindeutig „Monsieur Cuisine Einkaufsliste"
  bzw. „… Wochenplaner" (vorher bloß „Einkaufsliste"/„Wochenplaner", was mit
  anderen Listen kollidierte) und erscheinen auf der Gerätekarte.

## [0.3.6] – 2026-10-13
### Added
- **Einkaufsliste als Aufgabenliste (`todo`).** Zeigt die Konto-Einkaufsliste in
  Home Assistant – Rezept-Zutaten und freie Einträge in einer Liste, mit Menge
  und Einheit als Text (Unicode-Brüche ½/¼ bleiben erhalten), inklusive
  abgehakt/offen. Vorerst **nur lesend**; das Abhaken im HA folgt, sobald der
  Schreib-Endpunkt am echten Konto bestätigt ist.
- **Wochenplaner als Kalender (`calendar`).** Geplante Rezepte erscheinen als
  **Ganztagstermine** (der Planer kennt nur Tagesfächer; `date` statt `datetime`,
  sonst verschiebt die Zeitzone den Eintrag auf den Vortag). Rezeptname als Titel,
  URL und Dauer in der Beschreibung. Beliebige Zeiträume werden in
  ≤1-Monats-Scheiben geholt (API-Grenze).
- `McAccountCoordinator`: ruhiger Abruf (30 min) von Einkaufsliste und
  Planer-Vorschaufenster; ein Planer-Fehler reißt die Einkaufsliste nicht mit.

## [0.3.5] – 2026-10-13
### Added
- **Live-Status beim Kochen (Push über gRPC).** `McLiveCoordinator` abonniert
  `loginDeviceStatus` auf `mc-grpc.tecpal.com`, hält den Strom offen, verbindet
  mit wachsender Wartezeit neu (5 s → 5 min) und holt den JWT vor jedem Versuch
  frisch. Kein Abrufintervall – jede Meldung wird durchgeschoben. Nur Geräte des
  Modells **MC3.0** werden gedeutet; andere Modelle werden einmal gemeldet und
  übersprungen.
- **Neue Entitäten** am bekannten Gerät: Kochzustand, Ist-Temperatur,
  Ziel-Temperatur, Stufe, Restzeit (mit `zeitmodus` countdown/stoppuhr sowie
  Gesamt- und verstrichener Zeit als Attribute), Fehlercode (Diagnose) und
  Deckel (Binärsensor).
- `mcbridge/status.proto` liegt jetzt in der Integration; `grpcio` ist als
  Anforderung im Manifest eingetragen.

### Changed
- `mcbridge/status.py` versteht jetzt **beide** Statusformen: den TLV-Rahmen der
  MC05-Kette (unverändert) **und** den festen MC3.0-Rahmen aus dem Live-Strom,
  dazu `extraInfo` als strukturierte und bevorzugte Quelle. `decode_status`
  entscheidet anhand des Inhalts, verschmilzt beide Quellen und **wirft nie** –
  was schieflief, steht in `problems`, woher ein Wert kommt, in `sources`.
- Erkenntnis aus dem APK: Die Ziel-Temperatur des MC3.0 ist ein **Index**
  (0 = aus, 1 = 37 °C, ab 2 in Fünferschritten von 40 °C) – damit erklärt sich
  der Sonderfall 37 °C. Zeiten stehen in `extraInfo` in **Millisekunden**, im
  TLV-Rahmen in Sekunden.

### Open (to confirm with a live capture)
- Startkennung des MC3.0-Rahmens (`AA 00 …` statt `5A A5`) und ob die Stufe
  wirklich halbiert werden muss – der Rohwert steht als Attribut `rohwert` am
  Stufen-Sensor.
- Der Deckel kommt bisher nur aus dem TLV-Rahmen (Tag 0x0209); in `extraInfo`
  fehlt er, der Offset im MC3.0-Rahmen ist noch unbekannt. Bis dahin bleibt der
  Binärsensor unbestimmt.

### Tests
- Neu: `tests/test_live_status.py` – protobuf-Codec (gegen die offizielle
  Serialisierung geprüft: byte-identisch), MC3.0-Rahmen, Temperatur-Index,
  `extraInfo`, die Weiche und die Gesamtkette vom Draht bis zum Status.
  Gesamt **91 Tests**.

## [0.3.4] – 2026-10-13
### Fixed
- **Login schließt jetzt zuverlässig ab (kein `invalid_grant` mehr).** Nach dem
  Fix in 0.3.3 trieben zwei Stellen den Abschluss (der offene Einrichtungsdialog
  **und** die Empfangs-Adresse), wodurch der Einmal-Code **zweimal** eingelöst
  wurde – der zweite Tausch scheiterte mit `invalid_grant`, es entstand kein
  Gerät. Die Einlösung passiert jetzt über `_redeem_once` an einem gemeinsamen
  `asyncio.Task` – garantiert **genau einmal**, auch bei parallelen Aufrufen.
  `async_step_finish` legt nur noch den Eintrag an (kein Netzverkehr); die
  Empfangs-Adresse lässt dem Dialog Vortritt.
### Tests
- Neu: `tests/test_redeem_once.py` (Einmal-Einlösung bei zwei/parallelen
  Treibern). Gesamt 45 Tests.

## [0.3.3] – 2026-10-12
### Fixed
- **Dialog-Hänger nach dem Login behoben.** Home Assistant setzt einen
  Config-Flow nach einem External Step nicht von allein fort (die Schleife in
  `async_configure` läuft nur bei `SHOW_PROGRESS_DONE` weiter, nicht bei
  `EXTERNAL_STEP_DONE`). War der Einrichtungsdialog zu, wurde der Code zwar
  angenommen, aber kein Gerät angelegt. Die Empfangs-Adresse treibt den Flow
  jetzt selbst weiter und fängt `UnknownFlow` ab.
- Callback-Seite meldet das Ergebnis ehrlich (bei Abbruch nicht mehr
  „Angemeldet").
### Changed
- Menü/Doku nach Messlage: **Browser-Helfer = empfohlen** (in Chrome der einzig
  verlässliche Weg), Lesezeichen als fehleranfällig gekennzeichnet, Manuell als
  browserunabhängige Rückfallebene (zusätzlich DevTools-Netzwerkweg).

## [0.3.2] – 2026-10-12
### Changed
- Weg **Manuell** nutzt `response_mode=form_post`: Der Code steht danach im
  Seitenquelltext und ist in Chrome zuverlässig kopierbar (die `lidl-com…`-
  Adresse zeigt Chrome nicht in der Adressleiste).

## [0.3.1] – 2026-10-12
### Added
- Diagnose-Logging (`MC-`-Zeilen) für den Anmelde-Callback.

## [0.3.0] – 2026-10-12
### Added
- Dritter Login-Weg **„Ohne Zusatzprogramm"**: Home Assistant liefert eine
  Hilfsseite mit Lesezeichen aus; dank `form_post` steht der Code auf einer
  normalen Seite. `extract_code()` erkennt Weiterleitungs-Adresse,
  Seitenquelltext oder nackten Code.

## [0.2.1] – 2026-10-12
### Fixed
- 404 am Anmelde-Callback: Empfangs-Adresse (HTTP-View) wird schon im
  Config-Flow registriert, nicht erst in `async_setup`.

## [0.2.0] – 2026-10-12
### Added
- Automatischer Login über den **Browser-Helfer** (`browser-helper/`, MV3) +
  HA-Empfangsadresse (HAs `async_external_step`). Das Add-on fängt die
  Weiterleitung über `onHeadersReceived` (Location-Header) ab.

## [0.1.0] – 2026-10-11
### Added
- Erste Fassung: Aktion `send_recipe` (schema.org/JSON → Gerät-Rezept mit
  Maschinenschritten), Schritt-Übersetzer, Sensor „Eigene Rezepte",
  Diagnose „Cloud-Verbindung", Anmelde-Dialog. Installation über HACS.

[0.3.4]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.3.3]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.3.2]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.3.1]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.3.0]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.2.1]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.2.0]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
[0.1.0]: https://github.com/MrVain74/ha-monsieur-cuisine/commits/main
