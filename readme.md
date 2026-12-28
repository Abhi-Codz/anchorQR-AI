# AnchorQR AI

AnchorQR AI is a NiceGUI demo for reviewing a QR destination before opening it. It is an early prototype; its findings are guidance, not proof that a destination is safe or harmful.

## How the demo works

1. Upload a PNG or JPEG QR image up to 8 MB. The app decodes the image and shows the destination.
2. Check whether the destination is a complete HTTP or HTTPS address. The app declines links with embedded login details or private, loopback, and link-local IP addresses.
3. Review local URL clues, retrieve page text, and check that text for configured prompt-injection and tool-use phrases.
4. Show the score, review status, suggested next step, and expandable details. Use **Refresh page review** to retrieve the page text again.

The interface has a light theme and a dark theme based on `#0D1117`. The result and next step appear before the detailed checks, and the layout adjusts for smaller screens.

## Current scope

- URL clues are local checks. The app does not consult a URL reputation service or confirm whether a page is phishing.
- Page checks use configured phrase patterns. The app does not use an AI model or simulate attacks.
- The score is a simple prototype measure, not a validated risk model.
- Review statuses are recommendations. The app does not open, block, or control access to the destination.
- When page text is unavailable, the app labels the review as partial and says content indicators were not checked.
- No performance results or effectiveness claims are included in this draft.

## Technology

The application uses Python and NiceGUI for the browser interface. QR decoding and image handling use `pyzbar` and Pillow. Page retrieval uses `requests` and BeautifulSoup. OpenCV remains in the project dependencies. Package versions are listed in `requirements.txt`.

## Run locally on Windows

```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

Open `http://127.0.0.1:8080` in a browser. If the port is already in use, stop the other local service or change the `port` value in `ui.run` in `app.py`.

## Test notes

The local checks and their observed outcomes are recorded in [the test case report](docs/AnchorQR_AI_Test_Cases.docx). The browser preview could not connect to the local app during the latest review, so the refreshed layout and theme still need a visual pass in a browser.
