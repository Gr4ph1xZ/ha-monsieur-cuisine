# Monsieur Cuisine for Home Assistant (unofficial)

<p align="center">
  <img src="custom_components/monsieur_cuisine/brand/icon.png" width="116" alt="Monsieur Cuisine (unofficial)">
</p>

<p align="center">
  <a href="https://github.com/Gr4ph1xZ/ha-monsieur-cuisine/actions/workflows/tests.yml"><img src="https://github.com/Gr4ph1xZ/ha-monsieur-cuisine/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://github.com/Gr4ph1xZ/ha-monsieur-cuisine/actions/workflows/hassfest.yml"><img src="https://github.com/Gr4ph1xZ/ha-monsieur-cuisine/actions/workflows/hassfest.yml/badge.svg" alt="hassfest"></a>
  <img src="https://img.shields.io/badge/HACS-custom-41BDF5.svg" alt="HACS custom">
  <img src="https://img.shields.io/github/v/release/Gr4ph1xZ/ha-monsieur-cuisine?sort=semver&display_name=tag" alt="Release">
  <img src="https://img.shields.io/github/license/Gr4ph1xZ/ha-monsieur-cuisine" alt="License">
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=Gr4ph1xZ&repository=ha-monsieur-cuisine&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open in HACS"></a>
</p>

> ⚠️ **Unofficial.** Not affiliated with Lidl, SilverCrest or Tecpal. Uses the undocumented
> cloud interface of the Monsieur Cuisine app. May break at any time if the vendor changes things.
> For your own account only, gentle polling (max. 1 request/second, every 15 minutes).

**Status: Alpha** – tested with the *Monsieur Cuisine Smart* (MC3.0).

👉 **Setup guide:** [`docs/SETUP.md`](docs/SETUP.md) · **How it works:** [`docs/HOW-IT-WORKS.md`](docs/HOW-IT-WORKS.md) · Deutsch: [Einrichtung](docs/EINRICHTUNG.md) · [Funktionsweise](docs/FUNKTIONSWEISE.md)

## Screenshots

> _Alpha: an example Home Assistant dashboard. To be replaced with shots from a guided recipe (recipe name, “Step N of M”, rising temperature)._

<p align="center">
  <img src="docs/images/dashboard-overview.png" width="760" alt="Dashboard: live cooking status and weekly planner">
</p>
<p align="center">
  <img src="docs/images/dashboard-shopping.png" width="760" alt="Dashboard: recipe, system and shopping list">
</p>

## What it does

| Feature | State |
|---|---|
| **Send recipe** (`monsieur_cuisine.send_recipe`): a recipe page (schema.org/Recipe, e.g. Chefkoch, Mealie) or JSON → your own recipe with **machine steps** | ✅ format verified |
| Recipes from **magazine articles** without recipe data (German headings) | ✅ |
| **Cookidoo** recipes, with your own account and the browser helper | ✅ unofficial, may break |
| **AI fallback** for unclear pages – any `ai_task` entity, chosen in the integration settings, off by default | ✅ optional |
| **Manage your recipes**: dashboard card to view, edit, delete, or change them with AI (“for 2 people”) – you confirm every change | ✅ AI optional |
| **Step translator**: “30 sec/speed 5”, “10 min/100 °C/reverse/speed 1”, “weigh 250 g” → device values | ✅ |
| Sensor *Own recipes* | ✅ |
| Diagnostic *Cloud connection* (device currently connected to the cloud) | ✅ |
| Sign-in (Lidl login directly in Home Assistant) | ✅ setup dialog |
| **Live cooking status** (cooking state, mode, target temperature, speed, remaining time, recipe & step, preheating, scale) | ✅ via the cloud (gRPC push), decoded – for the MC Smart |
| **Shopping list** as a to-do list, **weekly planner** as a calendar | ✅ planner can be edited, shopping list read-only |
| Save recipe as “private” (shows up on the device), including the picture | ✅ stays a draft if the page has no picture |

## Entities

Set up on the device *Monsieur Cuisine*:

- **Sensors** (live while cooking): cooking state, mode, target temperature, speed, remaining time, recipe, step. Live values are available on the MC Smart; while the device is off, mode and cooking state say so, and *unavailable* means a real connection problem. With its plug or power meter chosen in the options, the integration notices at once when the machine is switched on.
- **Binary sensors**: preheating, scale active, cloud connection (diagnostic).
- **Sensor** *Own recipes*: number of your own recipes.
- **To-do list** *Shopping list* and **calendar** *Weekly planner* from your account (the calendar can be edited).

> The MC Smart sends a **command echo** over the cloud (setpoints, not measurements), so there is **no actual temperature, lid or error-code** value — confirmed by live testing. Those are only available locally at the device.

## Supported models

Only two Monsieur Cuisine models expose a live status over the cloud and are covered here:

| Model | Name | Live status |
|---|---|---|
| **MC3.0** | MC Smart | ✅ tested |
| **MC0.5** | MC Compact | ✅ format decoded, untested |
| MC2.0 | MC Connect | – not networked |
| MC1.1 | MC Plus | – not networked |

This integration **only reads** status and account data and creates, changes or deletes recipes in your own account when you ask it to. It never sends control commands to the device.

## Example

```yaml
action: monsieur_cuisine.send_recipe
data:
  url: https://example.org/recipe/tomato-soup
  dry_run: true   # preview first
```

Response (shortened):

```yaml
title: Tomato soup
steps:
  - title: Chop
    setting: 5 sec / speed 5
  - title: Cook
    setting: 20 min / 100 °C / speed 1 / reverse
  - title: Stir in cream
    setting: null
warnings: []
```

Without `dry_run` the recipe is created in your account – “private” with a picture, otherwise as a **draft** (`recipe_id` in the response).
With `recipe_id` an existing recipe of yours is overwritten.

## Recipe card

The integration ships a dashboard card. Add it as a manual card (reload the browser once after installing):

```yaml
type: custom:monsieur-cuisine-recipes-card
title: My recipes   # optional
add: true           # optional, false hides the field for adding recipes
```

**Recipes in progress** are listed below the input field with their current step. Failed ones can be retried or removed.

**Add recipes** at the top of the card: paste a link or a recipe, or describe what you would like to cook. With a speech-to-text entity chosen in the settings you can also speak (needs https or the companion app). Behind a link you can add what to change, such as “without peppers” or “tofu instead of minced meat” (not for Cookidoo links). A wish without a link is turned into a recipe by the AI; it has not been cooked by anyone, so check it first. Tick the box to put the ingredients on the shopping list chosen in the settings.

It lists your recipes, shows ingredients and steps, and lets you edit or delete them. “Change with AI” uses the AI task from the integration settings: it shows what would change, and nothing is saved until you press *Apply*. The recipe text is sent to that AI, so pick a local model if it should stay at home, and one without tools or device control.

**Recipes without machine settings** (most websites) only show text on the device. “Add machine settings” lets the AI estimate speeds, times, temperatures and weighing steps; you can also switch this on for every recipe you send in the integration settings. These are estimates – stay with the machine the first time.

The same functions are available as actions: `list_recipes`, `get_recipe`, `update_recipe`, `suggest_recipe_change`, `delete_recipe`, `add_to_shopping_list`, `create_versions`, `refresh_pictures`. Recipes with automatic programs, several serving sizes or videos can be viewed and deleted, but not edited.

### Missing amounts

If the source leaves out amounts, cooking times or oven temperatures, the AI fills them in, even if only a single one is missing. Every version it writes is checked: each ingredient must be used in a step and each cooking step needs a time. If something is missing, the AI has to correct it once. Estimates are marked "geschätzt" everywhere, so you can tell them from amounts in the source.

### What can I cook?
Tap *What can I cook?* in the recipe card and pick up to six ingredients. You get your own recipes and recipes from the Monsieur Cuisine catalog that fit your machine, with what they use up and what is still missing. Plan one, and it shows up in the weekly planner of the machine. If you choose a to-do list as *stock list* in the settings, the card knows what you have at home: the due date is the expiry date, and what expires within three days is preselected. With an AI configured, it can also invent a new recipe from the ingredients. Without an oven set up, oven steps are converted for your air fryer (an estimate, 20 °C less and 20 % shorter).


### Pantry with expiry dates

```yaml
type: custom:monsieur-cuisine-pantry-card
compact: true            # small overview, e.g. for a start page
max: 8
recipes_path: /my-dashboard/kitchen   # page with the recipe card
```

Type “3 tomatoes” and the card suggests how long they keep; everything added to the stock list elsewhere gets a date, too. These are cautious guide values from the day you add something, so a date on the package always wins: “milk until 5.1.”. Change a date and the next suggestion follows (not for mince, fish and poultry). The to-do list must support due dates, such as Home Assistant's own local lists.

With an AI that understands images, the card also takes **photos**: your shopping, a single package with its best-before date, or the open fridge. Check the list, then add it. If you have a camera in the fridge, choose it in the options. Recipes can be photographed, too, in the recipe card.

Change the **shelf lives** with the cog in the card, or put `type: custom:monsieur-cuisine-shelf-life-card` on a settings page.

### Meal plan

“Plan” in a recipe puts it on a day. Recipes go into the weekly planner of your Monsieur Cuisine account, so they also show up on the machine. For meals without a recipe, choose a calendar in the integration options. The card shows what is planned today, with a button to start cooking. `show: today` or `show: plan` in the card configuration shows only the plan, for example on a start page.

### Kitchen appliances

*Settings → Devices & services → Monsieur Cuisine → Add kitchen appliance.* Choose the kind (air fryer, kettle, oven or other) and the entities for temperature, time and start. Steps that use the appliance then get a button that sets it. It only starts after a second tap. “Other” recognises steps by words you enter, so future appliances work without an update. If an appliance hangs on a switchable plug, choose it as well: when the appliance cannot be reached, power is cut for ten seconds and the values are set once it is back. With a power meter, power is never cut while it is working.

The Monsieur Cuisine itself cannot start cooking remotely. It can be woken, though: choose its plug in the integration options and the card shows “Wake the machine” while it is asleep.

### Cooking guide

"Start cooking guide" shows the classic version full screen, one step at a time: picture, temperature, timers and the ingredients for that step. Swipe or tap to move on. Your position and running timers are kept on the device. The alarm sounds only while the dashboard is open.

### Two versions

Every new recipe is saved for the machine – with weighing steps, times and speeds – and as a classic version by hand; switch between them in the card. The machine version is stored in your Monsieur Cuisine account, the classic version and the step pictures only in Home Assistant (`/config/monsieur_cuisine/pictures`). The missing version is written by the AI you chose in the options; without an AI only the weighing steps are added. Recipes from Cookidoo are never sent to an AI and have one version. For older recipes, open them in the card and tap "Create second version".

## Recipes from short videos

Two ways, both need an AI task chosen in the integration settings:

- **Copy the caption** and send it as `text`. No access to the platform needed, and often enough.
- **Send the link** with the optional [video helper](video-helper/README.md) – an add-on in this repository. It reads the caption and, if that contains no recipe, follows a linked recipe page, then hands the sound to the speech-to-text service you chose. If that is not enough, an AI with image recognition reads what is shown on screen.

## Translator limitations

- Turbo is not applied yet (kept as text, with a warning).
- “Varoma” is applied as 120 °C – for steaming, pick the “Steam” program instead.
- Half speeds (e.g. 4.5) are rounded up.
- Units the Monsieur Cuisine editor doesn’t know (ml, packet, can …) are appended in brackets to the ingredient name.
- Everything detected is a **suggestion** – check it in the recipe before cooking.

## Installation (HACS, custom repository)

1. HACS → top right ⋮ → **Custom repositories** → this repo, category *Integration*.
2. Install “Monsieur Cuisine (unofficial)”, restart Home Assistant.
3. Settings → Devices & Services → Add integration → *Monsieur Cuisine*.

Lidl only ever hands the one-time code to an address compiled into the vendor
app (`lidl-com…://login/prod`), and a browser cannot pass that on to Home
Assistant – measured in Chrome, the redirect is **discarded silently** and the
address appears nowhere, not even in the address bar. Only something that may
read alongside the page can catch it, so there is **one** sign-in path:

- **The browser helper:** a tiny add-on from
  [`browser-helper/`](browser-helper/) catches the redirect and hands the code to
  Home Assistant. The setup dialog then finishes on its own – not even a click.
  For the sign-in it only reads redirects from `accounts.lidl.com`; it reads
  `cookidoo.de` cookies only if you set up the optional Cookidoo import.

Your e-mail, password and the captcha always stay between you and Lidl; the
captcha is never bypassed.

Step-by-step: [`docs/SETUP.md`](docs/SETUP.md) (Deutsch: [`docs/EINRICHTUNG.md`](docs/EINRICHTUNG.md)).

## Testing & other models

Want to help? Bug reports and wishes go to the
[issues](https://github.com/Gr4ph1xZ/ha-monsieur-cuisine/issues). Owners of other
models (MC Compact / Connect / Plus) can help add support by capturing a short
debug log – see [`docs/TESTING.md`](docs/TESTING.md) (Deutsch:
[`docs/TESTEN.md`](docs/TESTEN.md)).

## Development

```bash
python3 -m pytest tests            # translator and payload
python3 tools/mc_cli.py parse "10 min/100 °C/speed 1"
python3 tools/mc_cli.py preview --schema recipe.json
```

The `mcbridge` library has no dependency on Home Assistant.

## Author

Originally built by **MrVain74** ([original repository](https://github.com/MrVain74/ha-monsieur-cuisine)). This fork is maintained by [@Gr4ph1xZ](https://github.com/Gr4ph1xZ). Unofficial, not affiliated with Lidl, SilverCrest or Tecpal. Thanks to everyone helping to test.

License: MIT
