"""Einrichtung über die Oberfläche – Lidl-Login direkt in Home Assistant.

Ein Weg, und zwar der **Browser-Helfer**: Die kleine Erweiterung fängt nach dem
Lidl-Login die Weiterleitung auf die App-Adresse ab und ruft damit die
Empfangs-Adresse von HA auf. Der Einrichtungsdialog läuft von allein durch –
ohne Klick, ohne Kopieren.

Warum nur dieser Weg? Lidl übergibt den Einmal-Code ausschließlich an eine fest
in der Hersteller-App einkompilierte Adresse (``lidl-com…://login/prod``), und
die kann ein Browser nicht an Home Assistant weitergeben: In Chrome wird die
Navigation auf dieses Schema **stillschweigend verworfen** – die Adresse
erscheint nirgends, auch nicht in der Adressleiste. Abfangen kann sie daher nur
etwas, das neben der Seite mitlesen darf. Frühere Versuche über ein Lesezeichen
(``response_mode=form_post``) und über manuelles Einfügen waren in Chrome nicht
zuverlässig und sind wieder entfallen.

Ablauf: ein kurzer Hinweis-Schritt („läuft der Helfer?"), danach der External
Step mit der Lidl-Anmeldung, zuletzt ``finish`` für den Eintrag.

Technisch: Authorization Code mit PKCE. Der ``state`` trägt die Flow-ID, die
HA-Empfangsadresse und ein kurzlebiges Token, damit die Erweiterung weiß, wohin
sie den Code schicken soll, und damit HA ihn dem richtigen Dialog zuordnet.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import secrets
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, ConfigSubentryFlow, OptionsFlow, SubentryFlowResult
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.network import NoURLAvailableError, get_url

from .const import (
    CALLBACK_PATH,
    CONF_KEEP_VIDEO,
    CONF_TWO_VERSIONS,
    CONF_AI_TASK,
    APPLIANCE_NAMES,
    CONF_KIND,
    CONF_MACHINE_METER,
    CONF_MACHINE_PLUG,
    CONF_MEALS,
    CONF_METER,
    CONF_MODE,
    CONF_FRIDGE_CAMERA,
    CONF_PANTRY,
    CONF_NAME,
    CONF_PLUG,
    CONF_START,
    CONF_TEMPERATURE,
    CONF_TIME,
    CONF_WORDS,
    SUBENTRY_APPLIANCE,
    CONF_SHOPPING,
    CONF_STT,
    CONF_VISION,
    CONF_VIDEO_HELPER,
    DATA_FLOW_FINISHING,
    CONF_COMPANION_APP_ID,
    CONF_JWT,
    CONF_LIDL_REFRESH_TOKEN,
    CONF_USER_ID,
    DATA_FLOW_TOKENS,
    DOMAIN,
)
from .http import ensure_views
from .mcbridge.auth import (
    McAuthError,
    PkcePair,
    authorize_url,
    login_with_code,
    new_pkce,
)

_LOGGER = logging.getLogger(__name__)

# Link zum Browser-Helfer – als Platzhalter in die Texte gereicht. hassfest
# verbietet URLs direkt in den Übersetzungen (strings.json/translations), darum
# steht der Link hier im Code und nicht im Text.
HELPER_LINK = "https://github.com/Gr4ph1xZ/ha-monsieur-cuisine/tree/main/browser-helper"


def _b64url(obj: dict) -> str:
    raw = json.dumps(obj, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


class McConfigFlow(ConfigFlow, domain=DOMAIN):
    # Muss mit migration.CURRENT_VERSION übereinstimmen. Regel: nie anheben,
    # ohne in migration.migrate_data einen Umzug (und einen Test) zu ergänzen –
    # sonst erzwingt ein Update eine neue Anmeldung.
    VERSION = 2

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return McOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(cls, config_entry: ConfigEntry) -> dict[str, type[ConfigSubentryFlow]]:
        return {SUBENTRY_APPLIANCE: ApplianceFlow}

    def __init__(self) -> None:
        self._pkce: PkcePair | None = None
        self._code: str | None = None
        # Ergebnis der Code-Einlösung; der Task sorgt dafür, dass sie genau
        # einmal läuft, auch wenn der Schritt mehrfach aufgerufen wird.
        self._login_task: asyncio.Task | None = None
        self._login: dict[str, Any] | None = None
        self._login_error: str | None = None
        # Gesetzt, wenn gerade eine **erneute** Anmeldung läuft (Reauth): dann
        # wird am Ende dieser Eintrag aufgefrischt statt ein neuer angelegt.
        self._reauth_entry: ConfigEntry | None = None

    # --- Hinweis vor dem Login ------------------------------------------------
    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Kurzer Hinweis, bevor sich die Lidl-Anmeldung öffnet.

        Ohne diesen Schritt sprang HA beim Hinzufügen sofort in den External
        Step und öffnete die Lidl-Seite, bevor der Nutzer überhaupt lesen
        konnte, dass dafür der Browser-Helfer laufen muss. Der Schritt hat kein
        Eingabefeld – nur den Hinweis und „Absenden".
        """
        # Empfangs-Adresse schon jetzt registrieren – beim allerersten
        # Hinzufügen gibt es noch keinen Config-Entry, also läuft async_setup
        # noch nicht, und der Callback liefe auf 404.
        ensure_views(self.hass)

        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=vol.Schema({}),
                description_placeholders={"helper_link": HELPER_LINK},
            )

        return await self.async_step_login()

    # --- Erneute Anmeldung (Reauth) ------------------------------------------
    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """Startet, wenn die gespeicherte Sitzung nicht mehr gilt.

        HA ruft das auf, sobald beim Abruf ``ConfigEntryAuthFailed`` fällt (der
        Koordinator wirft es bei ``McAuthError``) – etwa wenn Lidl/Tecpal den
        Refresh-Token zurückgezogen hat. Wir merken uns den betroffenen Eintrag
        und zeigen einen kurzen Hinweis; danach läuft dieselbe Anmeldung wie bei
        der Ersteinrichtung, nur wird am Ende der **bestehende** Eintrag
        aufgefrischt (siehe ``_complete``).
        """
        self._reauth_entry = self.hass.config_entries.async_get_entry(
            self.context["entry_id"]
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Hinweis vor der erneuten Anmeldung – wie der Schritt ``user``.

        Auch hier muss die Empfangs-Adresse schon registriert sein, bevor sich
        die Lidl-Seite öffnet.
        """
        ensure_views(self.hass)
        if user_input is None:
            return self.async_show_form(
                step_id="reauth_confirm", data_schema=vol.Schema({})
            )
        return await self.async_step_login()

    # --- Anmeldung über den Browser-Helfer (external step) --------------------
    async def async_step_login(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Lidl-Login im Browser.

        Wird zweimal durchlaufen: nach dem Hinweis baut er den External Step
        auf, und später ruft die Empfangs-Adresse ihn mit dem ``code`` wieder
        auf – HA leitet den Aufruf anhand der ``step_id`` hierher.
        """
        if self._pkce is None:
            self._pkce = new_pkce()

        # Rückmeldung vom Helfer (über die Empfangs-Adresse) → Code gesetzt
        if user_input is not None and user_input.get("code"):
            # Hier – nicht in "finish" – wird eingelöst: diesen Zweig ruft nur
            # die Empfangs-Adresse auf, und zwar genau einmal pro Anmeldung.
            self._code = user_input["code"]
            await self._redeem_once(self._code)
            return self.async_external_step_done(next_step_id="finish")

        state = self._new_state()
        if state is None:
            return self.async_abort(reason="no_url")
        return self.async_external_step(
            step_id="login", url=authorize_url(self._pkce, state=state)
        )

    # --- state mit Flow-ID, HA-Empfangsadresse und Token ---------------------
    def _new_state(self) -> str | None:
        """Erzeugt den ``state``; None, wenn HA seine eigene Adresse nicht kennt."""
        token = secrets.token_urlsafe(8)
        self.hass.data.setdefault(DOMAIN, {}).setdefault(DATA_FLOW_TOKENS, {})[
            self.flow_id
        ] = token
        try:
            base = get_url(self.hass, allow_external=True, allow_internal=True)
        except NoURLAvailableError:
            return None
        return _b64url({"fid": self.flow_id, "cb": base + CALLBACK_PATH, "s": token})

    # --- Code-Einlösung: genau EINMAL pro Vorgang ----------------------------
    async def _redeem_once(self, code: str) -> None:
        """Den Einmal-Code einlösen – und zwar garantiert nur ein einziges Mal.

        Lidl gibt den Code nur einmal her; ein zweiter Tausch endet zwangsläufig
        mit ``invalid_grant``. Genau das ist passiert, weil den Abschluss-Schritt
        **zwei** Treiber aufrufen können: der noch offene Einrichtungsdialog
        (den HA über ``EVENT_DATA_ENTRY_FLOW_PROGRESSED`` weckt) und die
        Empfangs-Adresse. Deshalb hängt die Einlösung an einem gemeinsamen Task:
        wer auch immer zweiter ist, wartet auf dasselbe Ergebnis statt den Code
        erneut zu verbrennen.
        """
        if self._login_task is None:
            session = async_get_clientsession(self.hass)
            self._login_task = self.hass.async_create_task(
                login_with_code(session, code, self._pkce.verifier)
            )
        try:
            self._login = await self._login_task
        except McAuthError as err:
            self._login_error = "invalid_auth"
            _LOGGER.warning("MC-Einloesung: fehlgeschlagen (McAuthError): %s", err)
        except Exception as err:  # noqa: BLE001
            self._login_error = "cannot_connect"
            _LOGGER.warning("MC-Einloesung: Verbindung fehlgeschlagen: %s", err)
        else:
            _LOGGER.debug("MC-Einloesung: erfolgreich")

    # --- Abschluss ------------------------------------------------------------
    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Nur noch den Eintrag anlegen – ohne Netzverkehr.

        Die Einlösung ist absichtlich schon im External Step passiert (siehe
        ``_redeem_once``). Dieser Schritt hier kann von zwei Seiten aufgerufen
        werden; er muss deshalb billig und wiederholbar sein.
        """
        # Diesen Schritt beanspruchen – **synchron**, vor dem ersten await.
        # Daran erkennt die Empfangs-Adresse, dass der Dialog den Abschluss
        # schon übernommen hat, und hält sich heraus. Ohne diese Markierung
        # sahen beide Treiber den Flow noch als "offen" (HA entfernt ihn erst,
        # nachdem der Eintrag angelegt UND eingerichtet ist) und liefen
        # gleichzeitig los – Ergebnis: ein Eintrag plus ein
        # already_configured-Dialog.
        self.hass.data.setdefault(DOMAIN, {}).setdefault(
            DATA_FLOW_FINISHING, set()
        ).add(self.flow_id)

        self.hass.data.get(DOMAIN, {}).get(DATA_FLOW_TOKENS, {}).pop(self.flow_id, None)
        if self._login_error is not None:
            return self.async_abort(reason=self._login_error)
        if self._login is None:
            _LOGGER.warning("MC-Finish: kein Anmeldeergebnis vorhanden")
            return self.async_abort(reason="invalid_auth")
        return await self._complete(self._login)

    # --- Eintrag anlegen oder (bei Reauth) auffrischen -----------------------
    async def _complete(self, result: dict[str, Any]) -> ConfigFlowResult:
        user = result.get("user", {})
        uid = str(user.get("id"))
        data = {
            CONF_JWT: result["jwt"],
            CONF_USER_ID: user.get("id"),
            CONF_COMPANION_APP_ID: result["companion_app_id"],
            CONF_LIDL_REFRESH_TOKEN: result.get("lidl_refresh_token"),
        }

        # Erneute Anmeldung: den bestehenden Eintrag auffrischen statt einen
        # zweiten anzulegen. Meldet sich jemand mit einem **anderen** Konto an,
        # brechen wir ab – sonst würden fremde Tokens in den Eintrag geschrieben.
        if self._reauth_entry is not None:
            if self._reauth_entry.unique_id not in (None, uid):
                return self.async_abort(reason="reauth_account_mismatch")
            self.hass.config_entries.async_update_entry(
                self._reauth_entry, data={**self._reauth_entry.data, **data}
            )
            await self.hass.config_entries.async_reload(self._reauth_entry.entry_id)
            return self.async_abort(reason="reauth_successful")

        await self.async_set_unique_id(uid)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=user.get("displayName") or "Monsieur Cuisine",
            data=data,
        )

    # --- Aufräumen -----------------------------------------------------------
    def async_remove(self) -> None:
        """Spuren des Vorgangs entfernen, wenn HA den Flow verwirft.

        Greift auch, wenn der Nutzer den Dialog abbricht – sonst blieben Token
        und Beanspruchung in ``hass.data`` liegen.
        """
        daten = self.hass.data.get(DOMAIN, {})
        daten.get(DATA_FLOW_TOKENS, {}).pop(self.flow_id, None)
        daten.get(DATA_FLOW_FINISHING, set()).discard(self.flow_id)


class McOptionsFlow(OptionsFlow):
    """Einstellungen eines bestehenden Eintrags (Zahnrad in der Übersicht)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        options = self.config_entry.options
        if user_input is not None:
            # In den Optionen liegt auch der Cookidoo-Cookie. Deshalb nur das
            # eigene Feld ändern; ein leeres Feld schickt HA gar nicht mit.
            return self.async_create_entry(
                data={**options, CONF_AI_TASK: user_input.get(CONF_AI_TASK, []),
                      CONF_TWO_VERSIONS: user_input.get(CONF_TWO_VERSIONS, False),
                      CONF_KEEP_VIDEO: user_input.get(CONF_KEEP_VIDEO, False),
                      CONF_VIDEO_HELPER: (user_input.get(CONF_VIDEO_HELPER) or "").strip(),
                      CONF_STT: user_input.get(CONF_STT) or "",
                      CONF_VISION: user_input.get(CONF_VISION) or "",
                      CONF_SHOPPING: user_input.get(CONF_SHOPPING) or "",
                      CONF_MEALS: user_input.get(CONF_MEALS) or "",
                      CONF_PANTRY: user_input.get(CONF_PANTRY) or "",
                      CONF_FRIDGE_CAMERA: user_input.get(CONF_FRIDGE_CAMERA) or "",
                      CONF_MACHINE_PLUG: user_input.get(CONF_MACHINE_PLUG) or "",
                      CONF_MACHINE_METER: user_input.get(CONF_MACHINE_METER) or ""}
            )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Optional(
                    CONF_AI_TASK,
                    description={"suggested_value": options.get(CONF_AI_TASK, [])},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="ai_task", multiple=True)
                ),
                vol.Optional(
                    CONF_TWO_VERSIONS,
                    description={"suggested_value": options.get(CONF_TWO_VERSIONS, True)},
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_VIDEO_HELPER,
                    description={"suggested_value": options.get(CONF_VIDEO_HELPER, "")},
                ): selector.TextSelector(),
                vol.Optional(
                    CONF_KEEP_VIDEO,
                    description={"suggested_value": options.get(CONF_KEEP_VIDEO, True)},
                ): selector.BooleanSelector(),
                vol.Optional(
                    CONF_STT,
                    description={"suggested_value": options.get(CONF_STT) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="stt")),
                vol.Optional(
                    CONF_VISION,
                    description={"suggested_value": options.get(CONF_VISION) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="ai_task")),
                vol.Optional(
                    CONF_SHOPPING,
                    description={"suggested_value": options.get(CONF_SHOPPING) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="todo")),
                vol.Optional(
                    CONF_MEALS,
                    description={"suggested_value": options.get(CONF_MEALS) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="calendar")),
                vol.Optional(
                    CONF_PANTRY,
                    description={"suggested_value": options.get(CONF_PANTRY) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="todo")),
                vol.Optional(
                    CONF_FRIDGE_CAMERA,
                    description={"suggested_value": options.get(CONF_FRIDGE_CAMERA) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain=["camera", "image"])),
                vol.Optional(
                    CONF_MACHINE_PLUG,
                    description={"suggested_value": options.get(CONF_MACHINE_PLUG) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="switch")),
                vol.Optional(
                    CONF_MACHINE_METER,
                    description={"suggested_value": options.get(CONF_MACHINE_METER) or None},
                ): selector.EntitySelector(selector.EntitySelectorConfig(domain="sensor", device_class="power")),
            }),
        )


class ApplianceFlow(ConfigSubentryFlow):
    """Küchengerät hinzufügen oder ändern."""

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return self._form("user", user_input, {})

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> SubentryFlowResult:
        return self._form("reconfigure", user_input, dict(self._get_reconfigure_subentry().data))

    def _form(self, step: str, user_input: dict[str, Any] | None, current: dict[str, Any]) -> SubentryFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {CONF_KIND: user_input[CONF_KIND], **{k: (user_input.get(k) or "").strip() for k in (CONF_NAME, CONF_TEMPERATURE, CONF_TIME, CONF_MODE, CONF_START, CONF_WORDS, CONF_PLUG, CONF_METER)}}
            if not (data[CONF_TEMPERATURE] or data[CONF_START]):
                errors["base"] = "nothing_to_control"
            elif data[CONF_KIND] == "other" and not data[CONF_WORDS]:
                errors[CONF_WORDS] = "words_needed"
            else:
                german = self.hass.config.language.startswith("de")
                title = data[CONF_NAME] = data[CONF_NAME] or APPLIANCE_NAMES[data[CONF_KIND]][0 if german else 1]
                if step == "user":
                    return self.async_create_entry(title=title, data=data)
                return self.async_update_and_abort(self._get_entry(), self._get_reconfigure_subentry(), title=title, data=data)
            current = data

        def optional(key: str, domains: list[str], **more: str) -> dict:
            return {vol.Optional(key, description={"suggested_value": current.get(key) or None}):
                    selector.EntitySelector(selector.EntitySelectorConfig(domain=domains, **more))}

        return self.async_show_form(step_id=step, errors=errors, data_schema=vol.Schema({
            vol.Required(CONF_KIND, default=current.get(CONF_KIND, "air_fryer")): selector.SelectSelector(
                selector.SelectSelectorConfig(options=list(APPLIANCE_NAMES), translation_key="appliance_kind")),
            vol.Optional(CONF_NAME, description={"suggested_value": current.get(CONF_NAME, "")}): selector.TextSelector(),
            **optional(CONF_TEMPERATURE, ["number", "input_number", "water_heater", "climate"]),
            **optional(CONF_TIME, ["number", "input_number"]),
            **optional(CONF_MODE, ["select", "input_select"]),
            **optional(CONF_START, ["button", "input_button", "script", "switch", "input_boolean", "water_heater", "climate"]),
            vol.Optional(CONF_WORDS, description={"suggested_value": current.get(CONF_WORDS, "")}): selector.TextSelector(),
            **optional(CONF_PLUG, ["switch"]),
            **optional(CONF_METER, ["sensor"], device_class="power"),
        }))
