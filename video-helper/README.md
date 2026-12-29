# Video-Dienst (optional)

Liest aus einem Link zu Instagram, TikTok oder YouTube den Text mit dem Rezept: zuerst die Bildunterschrift, sonst den gesprochenen Ton. Läuft auf deinem eigenen Server, speichert nichts dauerhaft und steuert Home Assistant nicht.

## Start

```bash
cd video-helper
cp .env.example .env      # Adresse und Schlüssel der Spracherkennung eintragen, oder leer lassen
docker compose up -d --build
```

Test ohne Home Assistant:

```bash
docker compose exec video-helper python /app/helper.py "https://www.instagram.com/reel/…"
```

Danach in Home Assistant bei der Integration (Zahnrad) `http://<Server>:8787` als Adresse des Video-Dienstes eintragen.

## „Die Plattform verlangt eine Anmeldung“

Instagram gibt viele Videos nur angemeldet heraus. Dann eine `cookies.txt` (Netscape-Format, aus dem Browser exportiert) nach `video-helper/data/` legen und für andere Benutzer im Container lesbar machen.

- Die Datei ist so viel wert wie dein Passwort: nicht weitergeben, nicht einchecken.
- Nimm ein Zweitkonto. Automatische Abrufe können gegen die Regeln der Plattform verstoßen und zur Sperrung führen.
- Nur für eigene Zwecke benutzen und nur für Videos, die du auch so ansehen darfst.

## Hinweise

- Nur im Heimnetz betreiben: Der Dienst hat keine Anmeldung.
- Plattformen ändern sich oft. Hilft meist: `docker compose build --pull --no-cache && docker compose up -d`.
