# Monsieur Cuisine – HA Login-Helfer (Browser-Add-on)

Winziges Browser-Add-on, das den Lidl-Login für die Home-Assistant-Integration
**automatisch** abschließt: Nach deiner Anmeldung fängt es den Anmelde-Code ab
und schickt ihn an dein Home Assistant. Du musst nichts kopieren.

## Was es tut (und was nicht)
- Reagiert beim Anmelden nur auf Weiterleitungen von `accounts.lidl.com`.
- Liest daraus nur den kurzlebigen **Einmal-Code** und leitet den Browser-Tab an
  die Empfangs-Adresse deines Home Assistant weiter (die im Login-Link steckt).
- **Keine** Passwörter werden gelesen oder gespeichert.
- **Cookidoo (nur wenn du es einrichtest):** liest die Sitzungs-Cookies von
  `cookidoo.de` und schickt sie an die Adresse, die du in den Optionen
  einträgst – sonst nirgendwohin. Ohne eingetragene Adresse passiert nichts.
- Für die Lidl-Anmeldung sind keine Einstellungen nötig.

Berechtigungen laut Chrome: Daten auf `accounts.lidl.com` und `cookidoo.de` lesen.

> ⚠️ Der Cookidoo-Cookie ist wie ein Anmeldeschlüssel für dein Cookidoo-Konto.
> Er liegt danach in deinem Home Assistant (auch in dessen Backups). Gib die
> Adresse aus der Benachrichtigung und deine Backups nicht weiter.

## Installieren (Chrome / Edge / Brave)
1. Diesen Ordner `browser-helper/` auf den Rechner laden (z. B. das Repo als ZIP
   herunterladen und entpacken).
2. `chrome://extensions` öffnen (bei Edge: `edge://extensions`).
3. Oben rechts **Entwicklermodus** einschalten.
4. **Entpackte Erweiterung laden** → den Ordner `browser-helper/` auswählen.
5. Fertig. Das Add-on läuft unsichtbar im Hintergrund.

## Benutzen
1. In Home Assistant: **Einstellungen → Geräte & Dienste → Integration
   hinzufügen → „Monsieur Cuisine"**.
2. **Website öffnen** klicken, bei Lidl anmelden (E-Mail, Passwort, Captcha).
3. Der Rest passiert von allein – der HA-Dialog meldet sich fertig.

## Cookidoo einrichten (optional)

Cookidoo (Thermomix-Rezeptportal) hat keinen einfachen Passwort-Login,
sondern eine Anmeldung über einen externen Anbieter – eine vollautomatische
Anmeldung ohne Browser ist deshalb nicht möglich. Stattdessen liest dieses
Add-on nach deiner Anmeldung den Sitzungs-Cookie direkt aus dem Browser
(etwas, das normales Seiten-JavaScript nicht darf) und schickt ihn an deine
Home-Assistant-Instanz. Danach funktioniert der Cookidoo-Import, solange die
Sitzung gültig bleibt – typischerweise mehrere Wochen –, und erneuert sich
sogar automatisch mit, solange irgendwann mal wieder ein Cookidoo-Tab offen
ist.

1. In Home Assistant erscheint nach dem Einrichten der Integration einmalig
   eine Benachrichtigung „Cookidoo einrichten" mit einer Adresse.
2. Diese Adresse im Add-on eintragen: Rechtsklick aufs Add-on-Symbol (oder
   `chrome://extensions` → Add-on → **Details** → **Erweiterungsoptionen**)
   → Adresse einfügen → Speichern.
3. Einmal ganz normal auf cookidoo.de einloggen. Das war's – kein Kopieren
   von Cookies nötig.

Läuft die Sitzung doch mal ab (z. B. nach sehr langer Pause), einfach erneut
bei Cookidoo einloggen – der neue Cookie wird automatisch übermittelt.

## Firefox
Firefox braucht eine kleine Anpassung (Manifest/Hintergrundskript) – kommt
später. Zunächst für Chromium-Browser (Chrome, Edge, Brave, Vivaldi).

## Datenschutz / inoffiziell
Keine Verbindung zu Lidl, SilverCrest oder Tecpal. Nutzung nur mit deinem
eigenen Konto. Anmelde-Code und Cookidoo-Cookie werden ausschließlich an deine
eigene Home-Assistant-Adresse geschickt.
