# Requirements – Camera-Based Reader for the Visually Impaired

## Functional requirements
- FR1: The user presses one button to capture a printed page and hear it read aloud.
- FR2: The system corrects skew, perspective and uneven lighting before OCR.
       The page must be found first: only a shape that looks like an A4 page (side ratio 0.707 +-15 %,
       corners 90 +-15 degrees, at least 10 % of the photo) is accepted. Phase 2 (28/12, not yet tried on
       the Pi): if there is none, a sheet of another size (receipt, card, leaflet) is accepted when all 4
       corners are in the photo and it is clearly brighter than the table on every side; otherwise error 2.
       Text lines whose angle changes along the page (fan-shaped skew) are straightened by the `shear`
       step; when its measurement is not reliable the step does nothing (no new error).
       Phase 2 (code/orient.py, docs/giai-doan-2.md B; not yet measured on the Pi): the page may lie at any angle (0-360 degrees) as long as
       its 4 corners are inside the photo; it is turned upright before OCR. A page with a corner outside
       the photo gives error 2.
- FR3: The system recognizes English and Vietnamese text fully offline (Tesseract `eng`, `vie`, `vie+eng`).
- FR4: Text is read in the correct reading order, including 2-column pages.
       Tables with ruling lines are read cell by cell, row by row (`table.enabled`, `code/layout.py`):
       the header row once, then in every row the first cell and "column name: cell" for the others
       (`table.style: header`), or only the cells (`table.style: cells`). A page without such a table
       is read exactly as before (no new error). Tables without lines are read line by line.
       Phase 2 (docs/giai-doan-2.md A): no cell may be lost silently.
- FR5: The user can pause/resume, go back about 10 s (BACK: to the start of the sentence that was
       playing 10 s earlier; each press goes back 10 s more), re-read the whole page (REPEAT) and change
       the speed (3 levels: 0.5x, 1.0x, 1.5x), with 5 buttons (CAPTURE, PAUSE, BACK, REPEAT, SPEED)
       and no long presses.
       PAUSE while reading stops the audio at once and resumes where it stopped;
       PAUSE at any other stage takes effect after the current step finishes.
- FR6: The reading language is detected for every page (`language: auto`): the page is read with
       Tesseract `vie+eng`, the share of words carrying Vietnamese-only letters or tone marks decides
       (`code/langid.py`), and the page is spoken with the voice of that language. No button, one
       language per page. When the text is too short to decide, `lang_detect.default` is used (no new error).
       `language: en` or `vi` fixes the language (no detection). Error messages are always Vietnamese.
- FR7: Audio feedback: one clear beep when a button press is actually carried out, and one beep
       when the page has been read. One beep also tells that the device is ready after start-up
       (docs/giai-doan-2.md C4). Spoken messages are used only for errors
       (camera error, no page found, image is blurred, no text found, no page to repeat).
- FR8: Dropped on 28/12 (was: start automatically when powered on, without network). The program is started by
       hand; `deploy/autostart.sh` stays as an option (docs/giai-doan-2.md C).
- FR9: Each captured page is a separate session. Its data (photo, processed image, text, audio)
       is kept only temporarily: it stays after the page has been read (so REPEAT and BACK still work)
       and is deleted when CAPTURE starts a new session. CAPTURE also cancels a running session.

## Non-functional requirements
- NFR1: Reading accuracy (CER, English and Vietnamese) is measured and reported.
- NFR2: Time from button press to first spoken sentence is measured on the Pi and reported (mean, standard deviation, slowest).
        Phase 2 aims to shorten it (docs/giai-doan-2.md D).
- NFR3: Every button press is confirmed by a beep; its delay is measured and reported.
- NFR4: Works without internet; all processing on the Raspberry Pi 5.
- NFR5: Usable without sight: large tactile buttons, no screen needed.
- NFR6: Code is modular and configurable (language, voice, camera, input) via config.yaml.
