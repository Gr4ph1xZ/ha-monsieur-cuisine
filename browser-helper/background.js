// Monsieur Cuisine – HA Login-Helfer
//
// Fängt nach dem Lidl-Login die Weiterleitung auf die App-Adresse ab
// ("lidl-com.monsieur-cuisine.Companion://login/prod?code=…") und übergibt den
// Anmelde-Code an die Empfangs-Adresse von Home Assistant (steckt im "state").
//
// Zuverlässiger Weg: Wir lesen den `Location`-Header der 302-Antwort von
// accounts.lidl.com (onHeadersReceived). Das feuert immer – auch wenn der
// Browser die App-Adresse danach nicht öffnen kann. onBeforeRedirect bleibt
// als zusätzliche Absicherung.
//
// Nur Weiterleitungen von accounts.lidl.com werden gelesen. Keine Zugangsdaten.

const SCHEME_PREFIX = "lidl-com.monsieur-cuisine.Companion://login/prod";

function b64urlDecode(s) {
  s = s.replace(/-/g, "+").replace(/_/g, "/");
  while (s.length % 4) s += "=";
  return atob(s);
}

function deliver(schemeUrl, tabId, via) {
  const qi = schemeUrl.indexOf("?");
  if (qi < 0) return false;
  const p = new URLSearchParams(schemeUrl.slice(qi + 1));
  const code = p.get("code");
  const state = p.get("state");
  if (!code || !state) {
    console.log("[MC] Weiterleitung ohne code/state:", schemeUrl.slice(0, 60));
    return false;
  }
  let cb;
  try {
    cb = JSON.parse(b64urlDecode(state)).cb;
  } catch (e) {
    console.log("[MC] state nicht lesbar:", e);
    return false;
  }
  if (!cb || !/^https?:\/\//i.test(cb)) {
    console.log("[MC] keine gültige HA-Adresse im state:", cb);
    return false;
  }
  const target =
    cb + (cb.includes("?") ? "&" : "?") +
    "code=" + encodeURIComponent(code) +
    "&state=" + encodeURIComponent(state);
  console.log("[MC] Code abgefangen (" + via + ") → sende an HA:", cb, "Tab", tabId);
  if (typeof tabId === "number" && tabId >= 0) {
    chrome.tabs.update(tabId, { url: target });
  } else {
    chrome.tabs.create({ url: target });
  }
  return true;
}

// Zuverlässig: Location-Header der 302-Antwort lesen.
chrome.webRequest.onHeadersReceived.addListener(
  (d) => {
    const loc = (d.responseHeaders || []).find(
      (h) => h.name.toLowerCase() === "location"
    );
    if (loc && loc.value && loc.value.indexOf(SCHEME_PREFIX) === 0) {
      deliver(loc.value, d.tabId, "headers");
    }
  },
  { urls: ["https://accounts.lidl.com/*"] },
  ["responseHeaders"]
);

// Absicherung: falls Chrome die Weiterleitung doch als Redirect meldet.
chrome.webRequest.onBeforeRedirect.addListener(
  (d) => {
    if (d.redirectUrl && d.redirectUrl.indexOf(SCHEME_PREFIX) === 0) {
      deliver(d.redirectUrl, d.tabId, "redirect");
    }
  },
  { urls: ["https://accounts.lidl.com/*"] }
);

// --- Cookidoo: Sitzungs-Cookie automatisch an Home Assistant übermitteln ---
//
// Cookidoo hat keinen einfachen Passwort-Login wie Lidl (siehe oben), sondern
// einen vollen OAuth2/OIDC-Flow über einen externen Anbieter – eine
// vollautomatische Anmeldung ohne Browser ist damit nicht realistisch
// nachzubauen. Stattdessen liest dieses Add-on nach jedem Seitenaufruf auf
// cookidoo.de die Sitzungs-Cookies direkt über die Erweiterungs-API aus
// (das kann – anders als normales Seiten-JavaScript – auch httpOnly-Cookies
// lesen) und schickt sie an die in den Optionen hinterlegte HA-Adresse.
//
// Läuft die Sitzung im Hintergrund still weiter (typisch bei diesem
// Login-Typ, solange ein Cookidoo-Tab offen ist), erkennt
// chrome.cookies.onChanged das von allein – ohne dass du neu anmelden musst.

const COOKIDOO_COOKIE_DOMAIN = "cookidoo";
let lastSentCookidooCookieKey = null;

function cookieChangeKey(cookies) {
  // Billiger Änderungs-Erkenner: Länge + Anfang reicht, um unnötige
  // Übermittlungen bei jedem Seitenaufruf zu vermeiden.
  const joined = cookies.map((c) => `${c.name}=${c.value}`).join("; ");
  return joined.length + ":" + joined.slice(0, 64);
}

async function sendCookidooCookies() {
  const { cookidooWebhookUrl } = await chrome.storage.local.get(["cookidooWebhookUrl"]);
  if (!cookidooWebhookUrl) return; // noch nicht eingerichtet (siehe options.html)

  const cookies = await chrome.cookies.getAll({ domain: "cookidoo.de" });
  if (!cookies.length) return;

  const key = cookieChangeKey(cookies);
  if (key === lastSentCookidooCookieKey) return;

  const cookieHeader = cookies.map((c) => `${c.name}=${c.value}`).join("; ");
  try {
    const resp = await fetch(cookidooWebhookUrl, {
      method: "POST",
      mode: "no-cors", // Ziel ist die eigene HA-Instanz des Nutzers, nicht CORS-fähig
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ cookie: cookieHeader, ts: Date.now() }),
    });
    // Mit mode:"no-cors" ist resp.status immer 0/opaque – wir können den
    // Erfolg nicht direkt prüfen, aber einen Netzwerkfehler würde fetch()
    // werfen (siehe catch).
    lastSentCookidooCookieKey = key;
    console.log("[Cookidoo] Sitzungs-Cookie an Home Assistant übermittelt");
  } catch (e) {
    console.log("[Cookidoo] Übermittlung an Home Assistant fehlgeschlagen:", e);
  }
}

// Nach jedem vollständig geladenen Seitenaufruf auf cookidoo.de prüfen.
chrome.webNavigation.onCompleted.addListener(
  (details) => {
    if (details.frameId === 0) sendCookidooCookies();
  },
  { url: [{ hostContains: COOKIDOO_COOKIE_DOMAIN }] }
);

// Zusätzlich: ändert sich ein Cookidoo-Cookie im Hintergrund (z. B. stiller
// Sitzungs-Refresh, ohne dass eine neue Seite geladen wird), sofort erneut
// übermitteln – dafür muss kein Tab aktiv im Vordergrund sein.
chrome.cookies.onChanged.addListener((info) => {
  if (!info.removed && (info.cookie.domain || "").includes(COOKIDOO_COOKIE_DOMAIN)) {
    sendCookidooCookies();
  }
});

console.log("[MC] Login-Helfer bereit (v0.3.0, inkl. Cookidoo)");
