from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo
import base64
from pathlib import Path

import streamlit as st
from streamlit_autorefresh import st_autorefresh

TZ = ZoneInfo("Europe/Amsterdam")
st.set_page_config(
    page_title="Kerst Control Room",
    page_icon="🎄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PHASE_NAMES = {
    "setup": "Systeemconfiguratie",
    "offline": "Systeem offline",
    "power": "Stroom herstellen",
    "reboot_wait": "Systeem reboot",
    "music": "Muziekpuzzel",
    "communication": "Communicatie met de hoofdelf",
    "location": "Locatie Kerstman",
    "verification": "Tweestapsverificatie",
    "saved": "Kerst gered!",
}

DEFAULTS = {
    "game_started": False,
    "phase": "setup",
    "started_at": None,
    "deadline_at": None,
    "reboot_end_at": None,
    "duration_minutes": 60,
    "power_code": "379",
    "music_code": "kampvuur",
    "gift_answer": "cadeau",
    "santa_country": "Zuid-Afrika",
    "backgrounds": {},
    "message": (
        "WAARSCHUWING: verbinding met de Noordpool verbroken. "
        "Herstel de stroom om het systeem te activeren."
    ),
    "music_unlocked": False,
    "location_confirmed": False,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

def now_local():
    return datetime.now(TZ)
    
def image_to_data_uri(uploaded_file):
    if uploaded_file is None:
        return None
    suffix = Path(uploaded_file.name).suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
    }.get(suffix, "image/jpeg")
    encoded = base64.b64encode(uploaded_file.getvalue()).decode("ascii")
    return f"data:{mime};base64,{encoded}"

def set_phase(phase):
    st.session_state.phase = phase

def remaining_seconds():
    if not st.session_state.game_started:
        return int(st.session_state.duration_minutes * 60)
    return max(0, int((st.session_state.deadline_at - now_local()).total_seconds()))

def clock_text(seconds):
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    return f"{minutes:02d}:{seconds:02d}"

def inject_styles():
    bg = st.session_state.backgrounds.get(st.session_state.phase)
    if bg:
        background = (
            f'background-image: linear-gradient(rgba(0,0,0,.62), '
            f'rgba(0,0,0,.74)), url("{bg}");'
            "background-size: cover; background-position: center; "
            "background-attachment: fixed;"
        )
    else:
        background = (
            "background: radial-gradient(ellipse at top, #18302d 0%, "
            "#091311 55%, #030706 100%);"
        )

    st.markdown(
        f"""
        <style>
        [data-testid="stAppViewContainer"] {{ {background} }}
        [data-testid="stHeader"] {{ background: transparent; }}
        [data-testid="stSidebar"] {{ display: none; }}
        .block-container {{ max-width: 1120px; padding-top: 2rem; }}
        .screen-panel {{
            background: rgba(3, 12, 10, .82);
            border: 1px solid rgba(198, 220, 199, .25);
            border-radius: 20px;
            padding: clamp(1.2rem, 3vw, 2.2rem);
            box-shadow: 0 12px 45px rgba(0,0,0,.30);
        }}
        .eyebrow {{
            letter-spacing: .22em; text-transform: uppercase;
            color: #b7c8b9; font-size: .75rem;
        }}
        .big-clock {{
            font-size: clamp(3rem, 9vw, 6rem); line-height: 1;
            font-weight: 850; letter-spacing: .04em;
        }}
        .phase-title {{ font-size: clamp(1.8rem, 4vw, 3.2rem); font-weight: 800; }}
        .muted {{ color: #c3d0c5; }}
        div.stButton > button, div.stFormSubmitButton > button {{
            min-height: 3rem; border-radius: 11px; font-weight: 700;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

def start_game(reboot_end_time, duration, power_code, music_code, gift_answer, country):
    now = now_local()
    target = datetime.combine(now.date(), reboot_end_time).replace(tzinfo=TZ)

    # The selected reboot time must be later than the actual start moment.
    if target <= now:
        return False, (
            "Het ingestelde einde van de reboot ligt niet in de toekomst. "
            "Kies een later tijdstip of start de escaperoom eerder."
        )

    st.session_state.game_started = True
    st.session_state.phase = "offline"
    st.session_state.started_at = now
    st.session_state.reboot_end_at = target
    st.session_state.deadline_at = now + timedelta(minutes=int(duration))
    st.session_state.duration_minutes = int(duration)
    st.session_state.power_code = power_code.strip()
    st.session_state.music_code = music_code.strip()
    st.session_state.gift_answer = gift_answer.strip()
    st.session_state.santa_country = country.strip()
    return True, ""

# Refresh once per second so the countdown and fixed reboot time stay live.
st_autorefresh(interval=1000, key="refresh_clock")

# Background style depends on the active phase.
inject_styles()

# -------------------- INITIAL CONFIGURATION --------------------
if not st.session_state.game_started:
    st.markdown('<div class="screen-panel">', unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">Noordpool • Centrale besturing</div>', unsafe_allow_html=True)
    st.title("🎄 Kerst Control Room")
    st.markdown(
        "Configureer het systeem vóór de spelers beginnen. "
        "Na het starten verdwijnt dit instellingenmenu en verloopt het spel zelfstandig."
    )

    with st.form("initial_setup"):
        st.subheader("⏰ Tijdinstellingen")
        c1, c2 = st.columns(2)
        with c1:
            duration = st.number_input(
                "Speelduur in minuten",
                min_value=1, max_value=180, value=60, step=1,
            )
        with c2:
            reboot_end_time = st.time_input(
                "Vast tijdstip waarop de reboot eindigt",
                value=time(20, 17),
                help=(
                    "Op dit kloktijdstip verschijnt automatisch het muziekantwoordveld. "
                    "Laat de externe wekker op exact hetzelfde tijdstip starten."
                ),
            )

        st.info(
            "Voorbeeld: start om 20:00 en stel het einde van de reboot in op 20:17. "
            "De stroompuzzel moet vóór 20:17 zijn opgelost. De countdown loopt ondertussen door."
        )

        st.divider()
        st.subheader("🔐 Antwoorden")
        c1, c2 = st.columns(2)
        with c1:
            power_code = st.text_input("Code stroomherstel", value="379")
            music_code = st.text_input("Codewoord muziekpuzzel", value="kampvuur")
        with c2:
            gift_answer = st.text_input("Antwoord cadeaupuzzel", value="cadeau")
            country = st.text_input("Land van de Kerstman", value="Zuid-Afrika")

        st.divider()
        st.subheader("🖼️ Achtergronden")
        st.caption("Upload optioneel een achtergrond per fase. Afbeeldingen worden schermvullend getoond.")
        background_uploads = {}
        background_phases = [
            ("offline", "Systeem offline"),
            ("power", "Stroom herstellen"),
            ("reboot_wait", "Reboot"),
            ("music", "Muziekpuzzel"),
            ("communication", "Communicatie hoofdelf"),
            ("location", "Locatie Kerstman"),
            ("verification", "Tweestapsverificatie"),
            ("saved", "Kerst gered"),
        ]
        for phase_key, phase_label in background_phases:
            uploaded = st.file_uploader(
                phase_label,
                type=["jpg", "jpeg", "png", "webp"],
                key=f"upload_{phase_key}",
            )
            if uploaded is not None:
                background_uploads[phase_key] = image_to_data_uri(uploaded)

        st.divider()
        submitted = st.form_submit_button(
            "▶ START KERSTESCAPEROOM",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        ok, error = start_game(
            reboot_end_time, duration, power_code, music_code, gift_answer, country
        )
        if ok:
            st.session_state.backgrounds = background_uploads
            st.rerun()
        else:
            st.error(error)

    st.markdown("</div>", unsafe_allow_html=True)
    st.caption("Tijdzone: Europe/Amsterdam. Controleer vóór de start of de klok van het apparaat goed staat.")

# -------------------- LIVE PLAYER SCREEN --------------------
else:
    now = now_local()
    phase = st.session_state.phase
    seconds_left = remaining_seconds()

    # Fixed-time transition: reboot ends at the configured clock time.
    if phase == "reboot_wait" and now >= st.session_state.reboot_end_at:
        st.session_state.phase = "music"
        phase = "music"

    # If the power puzzle is solved after the fixed reboot end time,
    # do not silently start the music puzzle out of sync.
    st.markdown('<div class="screen-panel">', unsafe_allow_html=True)

    header_left, header_right = st.columns([2.2, 1])
    with header_left:
        st.markdown('<div class="eyebrow">Noordpool • Centrale besturing</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="phase-title">{PHASE_NAMES[phase]}</div>', unsafe_allow_html=True)
        st.markdown('<p class="muted">KERSTDORP SECURITY &amp; COMMUNICATION SYSTEM</p>', unsafe_allow_html=True)
    with header_right:
        st.markdown('<div class="eyebrow">Resterende speeltijd</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="big-clock">{clock_text(seconds_left)}</div>', unsafe_allow_html=True)
        st.caption(f"Lokale systeemtijd: {now.strftime('%H:%M:%S')}")

    st.divider()

    if seconds_left == 0 and phase != "saved":
        st.error("⏰ DE SPEELTIJD IS VERSTREKEN")
        st.write("Het systeem heeft de deadline bereikt.")

    if phase == "offline":
        st.markdown("### ⚠️ NOODMELDING")
        st.error(
            "Verbinding met de Noordpool verbroken. De elektriciteit in het Kerstdorp "
            "is uitgevallen. Herstel de stroom om het systeem te activeren."
        )
        st.write(st.session_state.get("message", ""))
        st.markdown("#### Voer de stroomcode in")
        with st.form("power_form"):
            answer = st.text_input("Meterkastcode", label_visibility="collapsed")
            submitted = st.form_submit_button("HERSTEL STROOM", use_container_width=True)
        if submitted:
            if answer.strip().casefold() == st.session_state.power_code.casefold():
                if now_local() >= st.session_state.reboot_end_at:
                    st.error(
                        "SYNCHRONISATIEFOUT: het geplande einde van de reboot is al voorbij. "
                        "De externe muziekstart kan niet meer gelijklopen."
                    )
                else:
                    st.session_state.phase = "reboot_wait"
                    st.success("Stroomtoevoer hersteld. Systeemreboot gestart.")
                    st.rerun()
            else:
                st.error("Code onjuist. Controleer de meterkastpuzzel en probeer opnieuw.")

    elif phase == "reboot_wait":
        target = st.session_state.reboot_end_at
        seconds_to_reboot_end = max(0, int((target - now_local()).total_seconds()))
        st.markdown("### ⚡ STROOM HERSTELD")
        st.success("De hoofdcomputer ontvangt weer stroom.")
        st.markdown("### Systeem wordt opnieuw opgestart…")
        st.markdown(
            f'<div class="eyebrow">Muziekmodule wordt vrijgegeven om</div>'
            f'<div class="big-clock">{target.strftime("%H:%M:%S")}</div>',
            unsafe_allow_html=True,
        )
        st.progress(
            min(1.0, max(0.0, 1 - seconds_to_reboot_end / max(
                1, (target - st.session_state.started_at).total_seconds()
            ))),
            text=f"Reboot voltooid over {clock_text(seconds_to_reboot_end)}",
        )
        st.info(
            "Wacht op de synchronisatie. Op het ingestelde tijdstip start de externe "
            "muziekwekker en verschijnt automatisch het invoerveld."
        )

    elif phase == "music":
        st.markdown("### 🎵 AUDIO-IDENTIFICATIE")
        st.success("Reboot voltooid. Muziekmodule online.")
        st.write("Luister naar de muziek en voer het gevonden codewoord in.")
        with st.form("music_form"):
            answer = st.text_input("Codewoord")
            submitted = st.form_submit_button("VERSTUUR CODEWOORD", use_container_width=True)
        if submitted:
            if answer.strip().casefold() == st.session_state.music_code.casefold():
                st.session_state.phase = "communication"
                st.success("Codewoord geaccepteerd. Communicatiemodule vrijgegeven.")
                st.rerun()
            else:
                st.error("Codewoord niet herkend. Probeer het opnieuw.")

    elif phase == "communication":
        st.markdown("### 📡 COMMUNICATIE MET DE HOOFDELF")
        st.success("De muziekmodule is ontgrendeld.")
        st.write(
            "Gebruik de morsecode, landcodes, wereldkaart en voicemail om de hoofdelf "
            "te vinden. Zodra jullie de voicemail hebben afgeluisterd, kunnen jullie verder."
        )
        if st.button("📞 VOICEMAIL AFGELUISTERD – VERDER", use_container_width=True):
            st.session_state.phase = "location"
            st.rerun()

    elif phase == "location":
        st.markdown("### 🌍 LOCATIEVERIFICATIE KERSTMAN")
        st.write("Gebruik de routepuzzel en de lichtschaduwpuzzel om de laatste locatie te bepalen.")
        with st.form("location_form"):
            answer = st.text_input("In welk land bevindt de Kerstman zich?")
            submitted = st.form_submit_button("CONTROLEER LOCATIE", use_container_width=True)
        if submitted:
            if answer.strip().casefold() == st.session_state.santa_country.casefold():
                st.session_state.location_confirmed = True
                st.session_state.phase = "verification"
                st.success("Locatie bevestigd.")
                st.rerun()
            else:
                st.error("Locatie niet herkend. Controleer de routepuzzel opnieuw.")

    elif phase == "verification":
        st.markdown("### 🔐 TWEE STAPPEN VERIFICATIE")
        st.success("De locatie van de Kerstman is bevestigd.")
        st.write("Los de cadeaupuzzel op en voer het antwoord in om de verbinding definitief te herstellen.")
        with st.form("verification_form"):
            answer = st.text_input("Antwoord op de cryptische cadeauomschrijving")
            submitted = st.form_submit_button("HERSTEL VERBINDING", use_container_width=True)
        if submitted:
            if answer.strip().casefold() == st.session_state.gift_answer.casefold():
                st.session_state.phase = "saved"
                st.rerun()
            else:
                st.error("Verificatie mislukt. Het antwoord is niet juist.")

    elif phase == "saved":
        st.markdown(
            """
            <div style="text-align:center; padding: 2.5rem 0 3rem 0;">
                <div style="font-size:5rem;">🎄✨🎅</div>
                <div style="font-size:clamp(2.4rem,7vw,5rem);font-weight:900;color:#d9f5d7;">
                    KERST IS GERED!
                </div>
                <div style="font-size:1.4rem;color:#f6e8bd;margin-top:1rem;">
                    De verbinding met de Kerstman is hersteld.
                </div>
                <p style="color:#d6e5d7;">
                    Het licht is terug in het Kerstdorp. Maar belangrijker:
                    de kerstgedachte leeft weer!
                </p>
                <div style="font-size:2.8rem;margin-top:1.5rem;">❄️ ⭐ ❄️</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.balloons()

    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown(
        f"<p style='text-align:center;color:#b5c5b8;font-size:.78rem;margin-top:1rem;'>"
        f"KERSTDORP CONTROL • {PHASE_NAMES[st.session_state.phase].upper()} • "
        f"{now_local().strftime('%H:%M:%S')} • EUROPE/AMSTERDAM</p>",
        unsafe_allow_html=True,
    )
