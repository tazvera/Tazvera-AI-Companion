from fastapi.testclient import TestClient

from config import Settings
from main import create_app


def client() -> TestClient:
    return TestClient(create_app(Settings()))


def test_the_page_is_served_as_html():
    response = client().get("/ui")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_the_page_talks_to_the_chat_endpoint():
    body = client().get("/ui").text

    assert 'fetch("/chat"' in body
    assert "Tazvera AI Companion" in body


def test_the_page_offers_all_three_languages():
    body = client().get("/ui").text

    for value in ('value="auto"', 'value="mr"', 'value="hi"', 'value="en"'):
        assert value in body


def test_the_page_loads_nothing_from_the_internet():
    body = client().get("/ui").text

    assert "http://" not in body
    assert "https://" not in body
    assert "<script src" not in body
    assert "<link" not in body


def test_the_page_shows_a_failed_request_instead_of_failing_silently():
    body = client().get("/ui").text

    assert "did not answer" in body
    assert "err.textContent" in body


def test_the_page_does_not_need_the_client_key():
    page = TestClient(create_app(Settings(client_api_key="s3cret")))

    assert page.get("/ui").status_code == 200
    assert page.post("/chat", json={"message": "hello"}).status_code == 401


def test_the_root_endpoint_still_returns_json():
    body = client().get("/").json()

    assert body["project"] == "Tazvera AI Companion"


# --- memories panel --------------------------------------------------------


def test_the_page_has_a_memory_panel():
    body = client().get("/ui").text

    assert 'id="memPanel"' in body
    assert "Memories on this machine" in body


def test_the_panel_reads_and_deletes_through_the_api():
    body = client().get("/ui").text

    assert 'fetch("/memory", { headers: apiHeaders() })' in body
    assert 'method: "DELETE"' in body


def test_the_panel_explains_when_memory_is_unavailable():
    body = client().get("/ui").text

    assert "Memory is not available." in body
    assert "Nothing stored yet." in body


def test_the_panel_only_loads_when_opened():
    body = client().get("/ui").text

    assert 'memPanel.addEventListener("toggle"' in body


# --- approvals panel -------------------------------------------------------


def test_the_page_has_an_approval_panel():
    body = client().get("/ui").text

    assert 'id="actPanel"' in body
    assert "आपकी मंज़ूरी के इंतज़ार में" in body


def test_the_panel_reads_pending_actions_and_can_resolve_them():
    body = client().get("/ui").text

    assert 'fetch("/actions/pending", { headers: apiHeaders() })' in body
    # the URL is assembled from the id and the verb, so check both parts
    assert '"/actions/" + encodeURIComponent(id) + "/" + verb' in body
    assert 'act(item.action_id, "approve")' in body
    assert 'act(item.action_id, "reject")' in body


def test_the_panel_says_when_nothing_is_waiting():
    assert "Nothing is waiting." in client().get("/ui").text


# --- persona selector ------------------------------------------------------


def test_the_page_offers_every_persona():
    body = client().get("/ui").text

    for key in ("alpha", "beta", "gamma", "delta"):
        assert f'value="{key}"' in body


def test_the_page_sends_the_chosen_persona():
    body = client().get("/ui").text

    assert "persona: persona.value" in body
    assert "body.persona" in body


# --- model status line -----------------------------------------------------


def test_the_page_shows_which_model_is_wired_up():
    body = client().get("/ui").text

    assert 'id="brain"' in body
    assert 'fetch("/brain/status", { headers: apiHeaders() })' in body
    assert "No model wired up" in body


def test_the_status_line_is_honest_when_the_check_fails():
    body = client().get("/ui").text

    assert "Model: could not be checked." in body


# --- capability line -------------------------------------------------------


def test_the_page_reports_what_is_on():
    body = client().get("/ui").text

    assert 'id="caps"' in body
    assert 'fetch("/capabilities", { headers: apiHeaders() })' in body
    assert "(no TTS)" in body
    assert "(no OpenCV)" in body


def test_the_page_says_when_the_answer_came_in_another_language():
    body = client().get("/ui").text

    assert "body.language_mismatch" in body
    assert "answer came in another language" in body


def test_the_page_links_to_the_one_face():
    body = client().get("/ui").text

    assert 'href="/face"' in body
    assert 'href="/avatar"' not in body
    assert 'href="/avatar3d"' not in body


def test_the_page_keeps_the_conversation_across_a_refresh():
    body = client().get("/ui").text

    assert "tazvera.chat.v1" in body
    assert "localStorage.setItem" in body
    assert "savedTurns().forEach" in body


def test_both_sides_are_saved():
    body = client().get("/ui").text

    assert 'rememberTurn("me", text, "")' in body
    assert 'rememberTurn(cls, body.reply' in body, "the reply is saved with its own class"


def test_the_user_can_clear_it():
    body = client().get("/ui").text

    assert 'id="clear-chat"' in body
    assert "clearSaved()" in body


def test_a_blocked_store_does_not_break_the_chat():
    body = client().get("/ui").text

    assert "a full or blocked store must not break the chat" in body


def test_the_page_sends_a_session_id_so_follow_ups_work():
    body = client().get("/ui").text

    assert "tazvera.session.v1" in body
    assert "session_id: sessionId" in body


def test_a_placeholder_reply_is_marked_as_one():
    body = client().get("/ui").text

    assert "no model connected — this is a placeholder, not an answer" in body
    assert 'var cls = body.status === "ok" ? "bot" : "bot warn";' in body
    assert ".msg.warn" in body


def test_a_refusal_shows_its_reason_not_the_status_code():
    body = client().get("/ui").text

    assert 'detail && typeof detail.message === "string"' in body
    assert "showing \"HTTP 403\" would hide it" in body


def test_the_page_can_send_the_optional_client_key():
    body = client().get("/ui").text

    assert 'id="key"' in body
    assert 'headers["X-Tazvera-Key"] = key' in body
    assert "never in storage" in body


def test_the_page_can_store_and_list_facts():
    body = client().get("/ui").text

    assert 'id="knowPanel"' in body
    assert 'fetch("/knowledge", { headers: apiHeaders() })' in body
    assert "source: " in body
    assert "no source" in body


def test_the_page_can_record_an_event():
    body = client().get("/ui").text

    assert 'id="evtPanel"' in body
    assert 'fetch("/events", { headers: apiHeaders() })' in body
    assert "user_consent: true" in body
    assert "Memory is off, so no events are kept." in body


def test_the_page_shows_what_the_check_found():
    body = client().get("/ui").text

    assert "body.self_check_issues" in body
    assert 'meta.push("check: "' in body


def test_the_page_can_export_the_users_data():
    body = client().get("/ui").text

    assert 'id="exportBtn"' in body
    assert 'fetch("/export", { headers: apiHeaders() })' in body
    assert "tazvera-export.json" in body


def test_the_page_can_look_through_the_camera():
    body = client().get("/ui").text

    assert 'id="eyePanel"' in body
    assert 'fetch("/vision/describe"' in body
    assert "Tick Allow the camera first." in body
    assert "camera_consent: true" in body
    assert "getTracks().forEach" in body, "the camera must be releasable"


def test_what_the_eyes_saw_can_be_put_in_the_message_box():
    body = client().get("/ui").text

    assert 'id="eyeUse"' in body
    assert "Look first, then use what I saw." in body
    assert 'box.value = box.value ? box.value + "\\n" + lastScene : lastScene;' in body


def test_the_page_can_ask_about_what_it_sees():
    body = client().get("/ui").text

    assert 'id="eyeAsk"' in body
    assert 'fetch("/vision/ask"' in body
    assert "Press Look once so the camera is on, then ask." in body
    assert "question: question" in body


def test_the_page_can_forget_what_it_saw():
    body = client().get("/ui").text

    assert 'id="eyeForget"' in body
    assert 'fetch("/vision/forget", { method: "POST", headers: apiHeaders() })' in body
    assert "Forgotten. Nothing about that frame was kept." in body
    assert 'fetch("/vision/status", { headers: apiHeaders() })' in body


def test_the_status_line_separates_ears_mouth_and_eyes():
    body = client().get("/ui").text

    assert "(no STT)" in body
    assert "(no TTS)" in body
    assert "(can describe)" in body
    assert "(no vision model)" in body


def test_the_page_shows_one_next_step():
    body = client().get("/ui").text

    assert 'id="nextStep"' in body
    assert 'fetch("/selfcheck", { headers: apiHeaders() })' in body
    assert '"Next: " + (check.next_steps[0] || "")' in body
    assert "Everything this machine can do is on." in body


def test_the_page_shows_a_setting_that_does_not_fit():
    body = client().get("/ui").text

    assert 'id="machineWarn"' in body
    assert 'fetch("/machine", { headers: apiHeaders() })' in body
    assert "(machine.warnings && machine.warnings[0])" in body


def test_the_page_can_run_an_approved_command():
    body = client().get("/ui").text

    assert "/execute" in body
    assert 'title.textContent = "Approved: " + command.name;' in body
    assert "waiting to run" in body
    assert 'run.textContent = "Run";' in body


def test_the_page_can_add_chain_facts():
    body = client().get("/ui").text

    assert 'id="ecoPanel"' in body
    assert 'fetch("/ecosystem/facts"' in body
    assert 'fetch("/ecosystem/coverage", { headers: apiHeaders() })' in body
    assert "A fact needs a title, a body and a source." in body


def test_the_page_can_import_a_batch():
    body = client().get("/ui").text

    assert 'id="ecoImport"' in body
    assert 'fetch("/ecosystem/import"' in body
    assert "That is not valid JSON." in body
    assert "Fix the refused titles and send them again." in body


def test_the_form_cannot_navigate_away_and_lose_the_message():
    body = client().get("/ui").text

    assert '<form id="f" onsubmit="return false">' in body
    assert 'var key = (keyBox && keyBox.value ? keyBox.value : "").trim();' in body


def test_the_first_screen_is_face_and_message_box_only():
    """One screen: the face on top, typing at the bottom, everything else behind a menu."""
    body = client().get("/ui").text

    assert '<iframe id="faceFrame" src="/face?embed=1"' in body
    assert '<div id="drawer" hidden>' in body
    assert 'id="menuBtn"' in body
    assert "height: 100dvh; overflow: hidden" in body


def test_the_face_is_off_until_the_eye_button_asks_for_it():
    body = client().get("/ui").text

    assert 'id="faceBtn"' in body
    assert 'aria-pressed="false"' in body
    assert "body.face-mode #faceWrap { display: flex; }" in body
    assert 'localStorage.setItem(FACE_KEY' in body


def test_the_shell_uses_the_dark_palette():
    body = client().get("/ui").text

    # The ground was lightened on request: same family, calmer.
    assert "--bg: #07130F;" in body
    assert "--accent: #65E6A0;" in body


def test_a_link_can_open_face_mode():
    body = client().get("/ui").text

    assert 'get("face") === "1"' in body
    assert 'src="/face?embed=1"' in body
    assert "card__label" not in body


def test_every_answer_can_be_heard_liked_and_copied():
    body = client().get("/ui").text

    assert 'fetch("/voice/speak"' in body
    assert 'title = "Good answer"' in body
    assert 'title = "Bad answer"' in body
    assert 'title = "Copy"' in body
    assert 'localStorage.setItem("tazvera_vote:' in body


def test_the_drawer_has_named_sections_and_fills_on_open():
    body = client().get("/ui").text

    assert '<h2 class="drawer__title">हालत</h2>' in body
    assert '<h2 class="drawer__title">बातचीत</h2>' in body
    for loader in ("loadActions()", "loadCoverage()", "loadEvents()", "loadKnowledge()", "loadMemories()"):
        assert loader in body, loader


def test_the_drawer_shows_a_read_only_wallet_balance():
    body = client().get("/ui").text

    assert '<h2 class="drawer__title">वॉलेट</h2>' in body
    assert 'fetch("/wallet/balance"' in body
    assert "read-only" in body


def test_the_wallet_line_says_when_it_was_read():
    body = client().get("/ui").text

    assert "read \" + result.body.fetched_at.slice(11, 19)" in body


def test_the_page_streams_and_still_has_a_fallback():
    body = client().get("/ui").text

    assert 'fetch("/chat/stream"' in body
    assert "function askTheOldWay(text)" in body
    assert "streamFailed" in body


def test_the_page_shows_a_language_notice_when_there_is_one():
    body = client().get("/ui").text

    assert "if (body.notice) meta.push(body.notice);" in body


def test_auto_says_which_language_it_chose():
    body = client().get("/ui").text

    assert 'var languageNames = { mr: "मराठी", hi: "हिंदी", en: "English" };' in body
    assert '"Auto → " + seen' in body


def test_speak_drives_face_with_audio_clock_visemes():
    """Lip sync is audio-clock-locked: server visemes + postMessage to the face iframe."""
    body = client().get("/ui").text
    assert "with_visemes: true" in body
    assert "tazvera-visemes" in body
    assert "tazvera-audio-clock" in body
    assert "driveFaceVisemes" in body
    assert "stopFaceSync" in body


def test_face_presence_thinking_and_auto_speak():
    """Waiting shows a thinking cue; real answers can auto-speak when face is on."""
    body = client().get("/ui").text
    assert "function startThinkingCue" in body
    assert "function stopThinkingCue" in body
    assert "function maybeAutoSpeak" in body
    assert "function bindSpeakButton" in body
    assert "faceListeningCue();" in body
    assert "startThinkingCue();" in body
    assert "bindSpeakButton(streamBubble" in body
    assert "maybeAutoSpeak(said" in body
    assert "maybeAutoSpeak(body.reply" in body
    assert "if (!faceIsOn()) return;" in body
    assert "if (options.placeholder) return;" in body


def test_streaming_partial_sentence_tts_and_mouth_cue():
    """Chunks move the mouth; completed sentences queue TTS; full reply is not double-spoken."""
    body = client().get("/ui").text
    assert "function onStreamChunk" in body
    assert "function flushStreamSentences" in body
    assert "function faceStreamTalkCue" in body
    assert "function enqueueSpeak" in body
    assert "resetStreamSpeak" in body
    assert "onStreamChunk(event.chunk)" in body
    assert "flushStreamSentences(true)" in body
    assert "_streamSpokeAny" in body


def test_chat_ui_uses_tazvera_emerald_and_warm_cta_tokens():
    body = client().get("/ui").text
    assert "--bg: #07130F" in body
    assert "--accent: #65E6A0" in body
    assert "--label: #F09A52" in body
    assert "id=\"tazvera-design-overrides\"" in body


def test_chat_ui_has_accessible_focus_and_reduced_motion_rules():
    body = client().get("/ui").text
    assert ":focus-visible" in body
    assert "prefers-reduced-motion:reduce" in body
    assert "env(safe-area-inset-bottom)" in body


def test_chat_ui_shows_knowledge_grounding_badges():
    """SOURCE / UNSOURCED / GUESS must be visible on answers that carry grounding."""
    body = client().get("/ui").text
    assert "function groundingBadge" in body
    assert "function groundingLabel" in body
    assert "groundingBadge(body.grounding)" in body or "body.grounding" in body
    assert ".ground.source" in body
    assert "SOURCE" in body
    assert "UNSOURCED" in body
    assert "GUESS" in body
