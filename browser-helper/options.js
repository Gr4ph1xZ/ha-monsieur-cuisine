// Einstellungen für den Cookidoo-Teil des Helfers: nur die Ziel-Adresse in
// Home Assistant, sonst nichts zu konfigurieren.

const input = document.getElementById("webhook");
const status = document.getElementById("status");

chrome.storage.local.get(["cookidooWebhookUrl"], (data) => {
  if (data.cookidooWebhookUrl) input.value = data.cookidooWebhookUrl;
});

document.getElementById("save").addEventListener("click", () => {
  const value = input.value.trim();
  if (value && !/^https?:\/\//i.test(value)) {
    status.textContent = "Bitte eine vollständige Adresse (mit https://) eintragen.";
    status.style.color = "#c62828";
    return;
  }
  chrome.storage.local.set({ cookidooWebhookUrl: value }, () => {
    status.style.color = "#2e7d32";
    status.textContent = "Gespeichert.";
    setTimeout(() => { status.textContent = ""; }, 2500);
  });
});
