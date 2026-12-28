from __future__ import annotations

import base64
import tempfile
from pathlib import Path

from nicegui import events, run, ui

from agents.attackdetect import AttackDetectionAgent
from agents.mitigation import MitigationAgent
from agents.qrextract import QRExtractionAgent
from agents.threatassessment import ThreatAssessmentAgent
from agents.urlvalid import URLValidationAgent
from agents.webretrieve import WebpageRetrievalAgent


MAX_UPLOAD_BYTES = 8 * 1024 * 1024
SUPPORTED_IMAGE_TYPES = {"image/png", "image/jpeg"}


def decode_qr(image_bytes: bytes) -> str | None:
    """Decode an uploaded image through the existing QR extraction agent."""
    with tempfile.TemporaryDirectory() as temp_dir:
        image_path = Path(temp_dir) / "uploaded_qr"
        image_path.write_bytes(image_bytes)
        try:
            return QRExtractionAgent.extract(str(image_path))
        except Exception:
            return None


def upload_problem(image_bytes: bytes, image_type: str | None) -> str | None:
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        return "This image is larger than the 8 MB upload limit. Choose a smaller PNG or JPEG."
    if image_type not in SUPPORTED_IMAGE_TYPES:
        return "Choose a PNG or JPEG image to continue."
    return None


def image_data_uri(image_bytes: bytes, image_type: str) -> str:
    return f"data:{image_type};base64," + base64.b64encode(image_bytes).decode("ascii")


def risk_display(risk: str, content_available: bool) -> tuple[str, str, str, str]:
    if not content_available:
        return (
            "PARTIAL REVIEW", "warning",
            "Page text was unavailable, so content indicators could not be checked.",
            "Retry later or verify the destination independently before opening it.",
        )
    if risk == "HIGH":
        return (
            "HIGH RISK INDICATORS", "negative", "Avoid opening this destination.",
            "Reach the organization through its official app or website instead.",
        )
    if risk == "MEDIUM":
        return (
            "REVIEW RECOMMENDED", "warning", "Pause and verify the destination through an official channel.",
            "Check the domain with the organization that shared the QR code.",
        )
    return (
        "NO CONFIGURED INDICATORS FOUND", "info", "This is not proof that the destination is safe.",
        "Review the destination yourself before opening it.",
    )


@ui.page("/")
def main_page() -> None:
    dark = ui.dark_mode(False)
    ui.add_head_html("""
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600&display=swap');
      :root { --aq-ink:#1b2833; --aq-muted:#687783; --aq-line:rgba(44,66,84,.12); --aq-surface:rgba(255,255,255,.86); --aq-soft:rgba(247,250,251,.84); --aq-accent:#55758b; --aq-accent-soft:#eaf0f3; }
      body { background:radial-gradient(ellipse at 10% 0%,rgba(211,226,234,.48),transparent 40%),linear-gradient(180deg,#f8f9fa,#f2f5f6); color:var(--aq-ink); font-family:Futura,"Century Gothic","Avenir Next","Trebuchet MS",sans-serif; }
      .aq-title { font-family:"Playfair Display","Palatino Linotype",Georgia,serif; letter-spacing:-.035em; color:var(--aq-ink); }
      .aq-card { background:var(--aq-surface); border:1px solid var(--aq-line); border-radius:20px; box-shadow:0 8px 26px rgba(32,48,64,.04); backdrop-filter:blur(12px); }
      .aq-soft { background:var(--aq-soft); border:1px solid var(--aq-line); border-radius:15px; }
      .aq-muted { color:var(--aq-muted); }
      .aq-code { overflow-wrap:anywhere; word-break:break-word; background:var(--aq-soft); border:1px solid var(--aq-line); border-radius:13px; padding:12px 14px; line-height:1.5; }
      .aq-upload { border:1px dashed var(--aq-line); border-radius:16px; background:var(--aq-soft); }
      .aq-score { min-width:155px; }
      .q-page { min-height:100vh; }
      body.body--dark { background:radial-gradient(ellipse at 10% 0%,rgba(55,85,106,.23),transparent 40%),linear-gradient(180deg,#0D1117,#10161e); color:#e6edf3; }
      body.body--dark .aq-title { color:#e6edf3; }
      body.body--dark .aq-card { background:rgba(22,27,34,.92); border-color:rgba(240,246,252,.11); box-shadow:0 8px 26px rgba(0,0,0,.18); }
      body.body--dark .aq-soft, body.body--dark .aq-code, body.body--dark .aq-upload { background:rgba(28,35,43,.88); border-color:rgba(240,246,252,.12); }
      body.body--dark .aq-muted { color:#aab5bd; }
      body.body--dark .text-dark { color:#e6edf3 !important; }
      .q-uploader { border-radius:16px; }
      .q-btn { border-radius:999px; }
      .q-focus-helper { border-radius:inherit; }
      @media (max-width:600px) {
        .aq-card { border-radius:17px; }
        .aq-score { min-width:0; width:100%; }
      }
      @media (prefers-reduced-motion: reduce) { *, *::before, *::after { scroll-behavior:auto !important; transition:none !important; animation:none !important; } }
    </style>
    """)

    with ui.column().classes("q-page w-full max-w-3xl mx-auto px-5 py-7 gap-5"):
        with ui.row().classes("w-full items-center justify-between gap-4"):
            ui.label("AnchorQR AI").classes("aq-title text-4xl font-semibold")
            ui.switch("Dark theme").props('aria-label="Toggle dark theme"').bind_value(dark)

        with ui.column().classes("gap-1"):
            ui.label("Check a QR destination before you open it.").classes("text-lg font-medium")
            ui.label("This prototype reviews local URL clues and page text for configured prompt-injection and tool-use patterns.").classes("aq-muted")

        with ui.card().classes("aq-card w-full p-5 sm:p-6 gap-3"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("qr_code_2").classes("text-xl text-blue-grey")
                ui.label("Start with a QR image").classes("text-xl font-semibold")
            ui.label("Choose a PNG or JPEG. We’ll show the decoded destination before reviewing its page.").classes("aq-muted")
            uploader = ui.upload(
                auto_upload=True,
                max_file_size=MAX_UPLOAD_BYTES,
                label="Choose QR image",
            )
            uploader.props('accept="image/png,image/jpeg"').classes("aq-upload w-full")
            upload_status = ui.label("PNG or JPEG · up to 8 MB · the QR image is decoded by this app.").classes("aq-muted text-sm")
            review_progress = ui.linear_progress(value=0, show_value=False).classes("w-full").props("color=blue-grey")
            review_progress.set_visibility(False)

        decoded_area = ui.column().classes("w-full gap-3")
        review_controls = ui.row().classes("w-full items-center justify-end")
        with review_controls:
            refresh_button = ui.button("Refresh page review", icon="refresh").props("outline color=blue-grey")
            refresh_button.set_visibility(False)
        results_area = ui.column().classes("w-full gap-4")
        state: dict[str, object] = {"url": None, "image_data": None, "image_type": "image/png"}

        def set_status(message: str, error: bool = False) -> None:
            upload_status.set_text(message)
            upload_status.classes("text-negative" if error else "aq-muted", remove="aq-muted text-negative")

        def show_decoded(url: str, image_data: bytes, image_type: str) -> None:
            decoded_area.clear()
            with decoded_area:
                with ui.card().classes("aq-card w-full p-4 sm:p-5 gap-3"):
                    with ui.row().classes("w-full items-center justify-between gap-3"):
                        ui.label("Decoded destination").classes("text-lg font-semibold")
                        ui.badge("Reviewing", color="blue-grey")
                    ui.label(url).classes("aq-code w-full")
                    ui.label("Check the address carefully. A QR code can lead to a page that looks familiar but uses a different domain.").classes("aq-muted text-sm")
                    ui.image(image_data_uri(image_data, image_type)).props("fit=contain alt='Uploaded QR code'").classes("w-40 max-w-full rounded-xl")

        def render_review(url: str, assessment: dict, content: str) -> None:
            results_area.clear()
            content_available = not content.startswith("ERROR:")
            if content_available:
                results = AttackDetectionAgent.analyze(content)
                score = ThreatAssessmentAgent.calculate_score(results, assessment)
                risk = ThreatAssessmentAgent.classify(score)
                prompt_hits = results["prompt_injection"]
                tool_hits = results["tool_hijacking"]
                prompt_status = MitigationAgent.prompt_firewall(prompt_hits)
                tool_status = MitigationAgent.permission_control(tool_hits)
            else:
                results = {"prompt_injection": [], "tool_hijacking": []}
                score = ThreatAssessmentAgent.calculate_score(results, assessment)
                risk = ThreatAssessmentAgent.classify(score)
                prompt_hits, tool_hits = [], []
                prompt_status = tool_status = "NOT RUN"

            label, color, explanation, next_step = risk_display(risk, content_available)
            with results_area:
                with ui.card().classes("aq-card w-full p-5 sm:p-6 gap-4"):
                    with ui.row().classes("w-full items-start justify-between gap-4 flex-wrap"):
                        with ui.column().classes("gap-1 flex-grow"):
                            ui.label("Review summary").classes("text-xl font-semibold")
                            ui.badge(label, color=color).classes("self-start")
                            ui.label(explanation).classes("text-base")
                        with ui.card().classes("aq-soft aq-score p-4 gap-1"):
                            ui.label("Prototype score").classes("aq-muted text-sm")
                            ui.label(f"{score}/100").classes("text-3xl font-semibold")
                            ui.label("Heuristic, not validated").classes("aq-muted text-xs")
                    ui.label(f"Next step: {next_step}").classes("aq-soft w-full p-3")
                    ui.label(f"Destination host: {URLValidationAgent.validate(url)['domain']}").classes("aq-muted text-sm")

                with ui.card().classes("aq-card w-full p-5 sm:p-6 gap-3"):
                    ui.label("What we checked").classes("text-xl font-semibold")
                    stages = [
                        ("1", "QR image", "Complete", "Decoded a destination from the uploaded image."),
                        ("2", "Destination", "Complete", "Checked URL format and local URL clues."),
                        ("3", "Page text", "Complete" if content_available else "Needs review", "Retrieved page text." if content_available else "Page text could not be retrieved."),
                        ("4", "Configured patterns", "Complete" if content_available else "Skipped", "Checked current keyword patterns." if content_available else "Content checks could not run without page text."),
                    ]
                    for number, title, status, detail in stages:
                        with ui.row().classes("w-full items-start gap-3"):
                            icon = "check_circle" if status == "Complete" else ("error_outline" if status == "Needs review" else "remove_circle_outline")
                            ui.icon(icon).classes("text-base text-blue-grey mt-1")
                            with ui.column().classes("gap-0 flex-grow"):
                                ui.label(f"{number}. {title}").classes("font-semibold")
                                ui.label(detail).classes("aq-muted text-sm")
                            ui.label(status).classes("aq-muted text-sm")

                with ui.expansion("Review details", icon="fact_check").classes("aq-card w-full"):
                    with ui.column().classes("w-full p-2 gap-2"):
                        ui.label("URL indicators").classes("font-semibold")
                        ui.label("; ".join(assessment["findings"]) or "None found by the configured URL checks.")
                        ui.label("These checks do not consult reputation databases or confirm phishing status.").classes("aq-muted text-sm")
                        ui.separator().classes("my-1")
                        ui.label("Prompt-injection patterns").classes("font-semibold")
                        ui.label("; ".join(prompt_hits) if prompt_hits else ("Not checked" if not content_available else "None found by current patterns."))
                        ui.label(f"Prompt Firewall: {prompt_status}").classes("aq-muted text-sm")
                        ui.label("Tool-hijacking patterns").classes("font-semibold mt-2")
                        ui.label("; ".join(tool_hits) if tool_hits else ("Not checked" if not content_available else "None found by current patterns."))
                        ui.label(f"Permission Control: {tool_status}").classes("aq-muted text-sm")

                ui.label("Prototype guidance only. A low score is not proof that a destination is safe. The app has no reputation lookup, active attack simulation, or automatic access control.").classes("aq-muted text-sm")

        async def run_review(url: str) -> None:
            validation = URLValidationAgent.validate(url)
            if not validation["valid"]:
                review_progress.set_visibility(False)
                results_area.clear()
                with results_area:
                    with ui.card().classes("aq-card w-full p-5 gap-3"):
                        ui.label("Destination needs review").classes("text-xl font-semibold")
                        ui.label(url).classes("aq-code w-full")
                        ui.label(validation["reason"] or "The URL could not be validated.").classes("text-negative")
                        ui.label("Next step: verify the destination with the organization that provided the QR code.")
                set_status("The decoded value could not be reviewed as a complete web address.", error=True)
                refresh_button.set_visibility(False)
                return

            assessment = URLValidationAgent.assess_risk(url)
            set_status(f"Host: {validation['domain']} · retrieving page text…")
            review_progress.set_visibility(True)
            review_progress.set_value(0.58)
            content = await run.io_bound(WebpageRetrievalAgent.retrieve, url)
            state["url"] = url
            render_review(url, assessment, content)
            review_progress.set_value(1)
            set_status("Review complete" if not content.startswith("ERROR:") else "Partial review complete — page text was unavailable.", error=content.startswith("ERROR:"))
            refresh_button.set_visibility(True)

        async def handle_upload(event: events.UploadEventArguments) -> None:
            image_data = await event.file.read()
            upload_status.classes("aq-muted", remove="text-negative")
            refresh_button.set_visibility(False)
            decoded_area.clear()
            results_area.clear()
            image_type = event.file.content_type or "image/png"
            problem = upload_problem(image_data, image_type)
            if problem:
                review_progress.set_visibility(False)
                set_status(problem, error=True)
                return

            set_status("Reading the QR image…")
            review_progress.set_visibility(True)
            review_progress.set_value(0.18)
            url = await run.io_bound(decode_qr, image_data)
            if not url:
                review_progress.set_visibility(False)
                set_status("We couldn’t read a QR code from this image. Try a sharper or better-lit image.", error=True)
                return

            state["image_data"] = image_data
            state["image_type"] = image_type
            show_decoded(url, image_data, image_type)
            review_progress.set_value(0.38)
            set_status("QR code read. Checking the destination…")
            await run_review(url)

        async def handle_rejected(_: events.UiEventArguments) -> None:
            set_status("Choose a PNG or JPEG image under 8 MB.", error=True)

        async def refresh_review() -> None:
            url = state.get("url")
            if isinstance(url, str):
                refresh_button.disable()
                try:
                    set_status("Refreshing page review…")
                    review_progress.set_visibility(True)
                    review_progress.set_value(0.58)
                    await run_review(url)
                finally:
                    refresh_button.enable()

        uploader.on_upload(handle_upload)
        uploader.on_rejected(handle_rejected)
        refresh_button.on_click(refresh_review)


if __name__ == "__main__":
    ui.run(title="AnchorQR AI", host="127.0.0.1", port=8080, show=False, dark=False, reload=False)
