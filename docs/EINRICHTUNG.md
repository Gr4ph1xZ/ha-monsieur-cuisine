# Einrichtung – Monsieur Cuisine für Home Assistant (Alpha)

🌐 [English](SETUP.md) · **Deutsch**

> **Inoffiziell.** Keine Verbindung zu Lidl, SilverCrest oder Tecpal. Nutzt die nicht
> dokumentierte Cloud-Schnittstelle der Monsieur-Cuisine-App – nur für dein **eigenes Konto**.
> Kann durch Änderungen des Herstellers jederzeit brechen. Alpha-Test – Rückmeldungen willkommen.

## Was du brauchst
- Home Assistant (aktuell), mit [HACS](https://hacs.xyz).
- Ein **Monsieur-Cuisine-Konto** und einen gekoppelten **Monsieur Cuisine Smart**.
- Einen **Browser am Computer** für die einmalige Anmeldung.
- Den kleinen **Browser-Helfer** aus `browser-helper/`. Er ist für die einmalige
  Anmeldung **nötig** – ohne ihn kommt der Anmelde-Code nicht bei Home Assistant
  an (Begründung unten).

## 1. Installation über HACS (benutzerdefiniertes Repository)
1. HACS → oben rechts **⋮** → **Benutzerdefinierte Repositorys**.
2. Repository: `https://github.com/Gr4ph1xZ/ha-monsieur-cuisine`, Kategorie **Integration**, hinzufügen.
3. In HACS **„Monsieur Cuisine (inoffiziell)"** suchen und **herunterladen**.
4. **Home Assistant neu starten**.

## 2. Integration hinzufügen
1. Einstellungen → **Geräte & Dienste** → **Integration hinzufügen**.
2. Nach **„Monsieur Cuisine"** suchen und auswählen.

## 3. Bei Lidl anmelden
Es gibt genau **einen** Weg, und er läuft nach der einmaligen Installation des
Helfers ohne Klick durch.

> **Warum ein Zusatzprogramm nötig ist:** Lidl schickt den Anmelde-Code nur an
> eine fest in der Hersteller-App einkompilierte Adresse
> (`lidl-com…://login/prod`). Diese Adresse kann ein Browser nicht an Home
> Assistant weiterreichen – in Chrome nachgemessen: die Weiterleitung wird
> **stillschweigend verworfen**, die Adresse erscheint nirgends, auch nicht in
> der Adressleiste. Abfangen kann sie daher nur etwas, das *neben* der Seite
> mitlesen darf – deshalb der kleine Browser-Helfer.

1. Einmalig den **Browser-Helfer** installieren – Anleitung in
   [`../browser-helper/README.md`](../browser-helper/README.md), etwa eine Minute.
2. In Home Assistant **Integration hinzufügen → Monsieur Cuisine**. Es kommt
   zuerst ein kurzer Hinweis („Browser-Helfer bereit?") – wenn der Helfer läuft,
   auf **Absenden**.
3. Jetzt unten auf **Website öffnen** und bei Lidl anmelden: **E-Mail, Passwort
   und Captcha** gibst du selbst ein.
4. Der Helfer übergibt den Anmelde-Code automatisch an Home Assistant. Der
   Dialog **schließt sich von allein**, das Gerät ist eingerichtet.

Für die Anmeldung liest der Helfer nur Weiterleitungen von `accounts.lidl.com` mit.
Cookidoo-Cookies überträgt er nur, wenn du das selbst einrichtest (siehe Abschnitt 5). Passwort und Captcha bleiben vollständig bei dir und bei Lidl.

## 4. Was du bekommst
- **Gerät „Monsieur Cuisine Smart"** mit:
  - **Live-Status beim Kochen** (MC Smart): Kochzustand, Betriebsart,
    Ziel-Temperatur, Stufe, Restzeit, Rezept (Name/Bild/ID) und Schritt-Nummer,
    dazu die Binärsensoren **Vorheizen** und **Waage aktiv**. Während das Gerät aus
    ist, stehen die Live-Sensoren auf „nicht verfügbar".
    *(Ist-Temperatur, Deckel und Fehlercode sind beim MC3.0 **nicht** über die
    Cloud verfügbar – siehe [Funktionsweise](FUNKTIONSWEISE.md).)*
  - Diagnose **Cloud-Verbindung** (verbunden/getrennt).
  - Sensor **Eigene Rezepte** (Anzahl).
- **Einkaufsliste** als To-do-Liste und **Wochenplaner** als Kalender aus deinem
  Konto (vorerst nur lesend).
- **Aktion „Rezept an Monsieur Cuisine senden"** (`monsieur_cuisine.send_recipe`):
  wandelt eine Rezept-Webseite (schema.org, z. B. Chefkoch/Mealie) in ein Gerät-Rezept
  mit Maschinenschritten um.

## 5. Rezepte importieren
Aktion `monsieur_cuisine.send_recipe` mit dem Link als `url` aufrufen; mit
`dry_run: true` siehst du vorher nur die Vorschau.

| Quelle | Voraussetzung |
|---|---|
| Chefkoch und andere Seiten mit schema.org-Rezept | keine |
| Artikel mit „Zutaten" und „Zubereitung", z. B. Chefkoch-Magazin | keine |
| Cookidoo (`cookidoo.de`) | eigenes Cookidoo-Konto und Browser-Helfer, siehe [Anleitung](../browser-helper/README.md) |
| Seiten ohne lesbares Rezept | eine KI-Aufgabe in Home Assistant (optional) |

**KI auswählen:** Einstellungen → Geräte & Dienste → Monsieur Cuisine →
Zahnrad. Zur Wahl stehen alle KI-Aufgaben (`ai_task`), die andere Integrationen
in deinem Home Assistant bereitstellen, z. B. OpenAI, Google Gemini oder Ollama.
Mehrere werden der Reihe nach gefragt. Ohne Auswahl wird keine KI benutzt.
Zutaten und Zahlen, die nicht auf der Seite stehen, werden verworfen.

> ⚠️ Nimm eine KI-Aufgabe **ohne Werkzeuge** („Tool Providers" bzw. „Home Assistant
> steuern" leer). Sie liest fremden Webseitentext; mit Werkzeugen könnte eine
> präparierte Seite dein Zuhause steuern. Meldet das Protokoll „Unauthorized",
> hat die gewählte Aufgabe Admin-Werkzeuge.

Nur mit Bild wird ein Rezept auf „Privat" gestellt und am Gerät angezeigt. Ohne
Bild bleibt es ein Entwurf auf monsieur-cuisine.com.

## Problemlösung
- **Cookidoo: kein Rezept gefunden:** Die Anmeldung ist abgelaufen – im Browser
  mit dem Helfer einmal bei cookidoo.de anmelden.
- **„Anmeldung fehlgeschlagen":** Der `code` gilt nur kurz. Den Dialog abbrechen
  und die Anmeldung neu starten.
- **Dialog bleibt bei „Website öffnen" stehen:** Der Browser-Helfer ist nicht
  installiert oder nicht aktiv – ohne ihn kommt der Code nicht an.
- **„Verbindung fehlgeschlagen":** Netz/Cloud gerade nicht erreichbar – später erneut.
- **Gerät zeigt „getrennt":** Der Monsieur meldet sich nach kurzer Zeit selbst von der Cloud ab
  (Stromsparen). Beim Kochen ist er verbunden.

## Datenschutz
- Es werden **keine Passwörter** gespeichert – nur die Sitzungs-Tokens der Cloud und, falls eingerichtet,
  der Cookidoo-Cookie (im HA-Eintrag). KI-Dienste erhalten nur den Text unklarer Rezeptseiten.
  Jeder Nutzer verwendet sein **eigenes Konto**. Das Captcha wird nie umgangen.
