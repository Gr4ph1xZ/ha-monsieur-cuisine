# Video-Dienst (optional)

Liest aus einem Link zu Instagram, TikTok oder YouTube den Text mit dem Rezept: zuerst die Bildunterschrift, sonst den gesprochenen Ton, sonst Einzelbilder für eine KI mit Bilderkennung. Läuft bei dir, speichert nichts dauerhaft und steuert Home Assistant nicht.

## Als Add-on in Home Assistant (empfohlen)

1. Einstellungen → Add-ons → Add-on-Store → ⋮ → Repositories: `https://github.com/Gr4ph1xZ/ha-monsieur-cuisine` hinzufügen.
2. „Rezepte aus Videos (Monsieur Cuisine)“ installieren und starten.
3. Bei der Integration (Zahnrad) als Adresse `http://<Hostname des Add-ons>:8787` eintragen. Der Hostname steht auf der Info-Seite des Add-ons. Dort auch eine Spracherkennung wählen, dann werden gesprochene Rezepte mitgelesen.

Danach reicht der Link im Dashboard. Beim ersten Start kann das Add-on ein bis zwei Minuten brauchen, bis es antwortet.

## Mit Docker

Nur ohne Add-on-Store nötig:

```bash
cd video-helper
cp .env.example .env      # Adresse und Schlüssel der Spracherkennung eintragen, oder leer lassen
docker compose up -d --build
```

Test ohne Home Assistant:

```bash
docker compose exec video-helper python /app/helper.py "https://www.instagram.com/reel/…"
```

Danach bei der Integration `http://<Server>:8787` als Adresse eintragen.

## „Die Plattform verlangt eine Anmeldung“

Instagram gibt viele Videos nur angemeldet heraus. Im Add-on dann den Wert des Cookies `sessionid` eintragen (Browser: Entwicklertools → Anwendung → Cookies). Mit Docker eine `cookies.txt` (Netscape-Format, aus dem Browser exportiert) nach `video-helper/data/` legen und für andere Benutzer im Container lesbar machen.

- Die Datei ist so viel wert wie dein Passwort: nicht weitergeben, nicht einchecken.
- Nimm ein Zweitkonto. Automatische Abrufe können gegen die Regeln der Plattform verstoßen und zur Sperrung führen.
- Nur für eigene Zwecke benutzen und nur für Videos, die du auch so ansehen darfst.

## Hinweise

- Nur im Heimnetz betreiben: Der Dienst hat keine Anmeldung.
- Plattformen ändern sich oft. Das Add-on holt bei jedem Start die neueste Fassung von yt-dlp: Wenn ein Link plötzlich nicht mehr geht, das Add-on neu starten. Mit Docker: `docker compose build --pull --no-cache && docker compose up -d`.
