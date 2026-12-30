# Changelog

Engineering journal, newest first. Each entry is added in the same commit as its change, so find the hash with `git log -- CHANGELOG.md`.

## 2026-12-30: Repository clean-up for parking (parking commit)

- Removed `backend/app/reconstruction.py`: it was empty and nothing referenced it.
- New `docs/LIMITATIONS-AND-VALIDATION.md`: what the project demonstrates, what the
  tests do and do not establish, the limits with numbers (a person whose pupils are
  58 mm apart gets every millimetre value 8.6% too large), the validation study that
  has not been done (the agreement statistics exist in `validation.py`; the reference
  data, repeatability and rotation studies do not), the landmark model's size and
  SHA-256 (its licence is unchecked), and a note on privacy.
- `requirements.txt` says why `pytest` is not pinned and that the frontend tests need
  Node. README links the new page.
- `test_repository_hygiene.py` (6 tests): every document link resolves, the model
  file matches the documented hash, the empty module stays gone, git ignores
  environments, secrets and face geometry, nothing of that kind is tracked, and
  every runtime dependency is pinned. Checked by breaking a link, restoring the
  empty module and unpinning a package: the right tests failed.
- CHANGELOG entries are in date order again (the 2026-12-22 entry had been left among
  the 2026-12-25 to 2026-12-26 ones). No text changed.

## 2026-12-30: Methodology document replaced (patch 5, commit 3)

`PSL_AUDIT_AND_METHODOLOGY.md` was the planning document from before the work: it
proposed the status-weight penalty and sex-specific ranges that were dropped, an
eight-category scheme that was never built, a phased plan, and a stray "Facts for
Fact-Forcing Gate" section. It is now the methodology of the index that actually runs.

- Rules, the four metrics with targets, falloffs, weights and source labels, the
  calculation steps, a worked example, the gates, confidence, tiers, the role of all
  36 measurements, the history of what was dropped and why, and the limits.
- The tables were generated from the engine's own profile.
- `test_methodology_doc.py` (7 tests) fails if the document and `psl.py` disagree on
  a metric row, a gate, the tier names, a measurement's role, or the worked example.
  Checked by changing a falloff and a gate in the engine: the right tests failed.

## 2026-12-30: README rewritten (patch 5, commit 2)

The README described the project before the redesign: it called the Lab a table and
the rating engine unconnected. It now matches the code.

- What the app does and does not do, stated first: no 3D reconstruction, no photo
  storage, no demographic inference, and no accuracy validation.
- Pages with their real state, the experimental index in plain terms, run commands,
  the API (endpoints, response keys, error codes), how to run the tests (and that the
  Node-backed tests skip silently without Node), a dated "Last verified" line, and
  known limitations.
- Documentation only; links checked.

## 2026-12-30: Two untrue measurement notes corrected (patch 5, commit 1)

Wording only. No calculation changed.

- Interpupillary width: its note now says it is the scale reference (the image is
  scaled so it equals 63 mm), so it always reads 63.0, is a calibration constant and
  is not an independent measurement. The plain-language name now ends with
  "(scale reference)".
- Facial fifths (% of interpupillary): the "Classical ideal: 20% each" line is gone.
  The five segments run between eye landmarks and do not add up to the interpupillary
  width, so they are not the classical fifths of the full face width. The note says
  the values are for reference only and are not used in the experimental index.
- `test_definition_notes.py` (2 tests) keeps both notes honest.

## 2026-12-29: "How this score works" panel and Lab polish (Lab patch 4, commit 4)

The Lab now explains itself from the same profile the server scores with
(`GET /api/psl/profile`, fetched once and cached), so the page and the engine
cannot drift apart.

- The panel lists the nine method steps, the gates (4 metrics in 3 categories),
  the tiers and why they are not percentiles, what each source label means, and
  all 36 measurements that are not in the score, each with its reason.
- It shows in every state, including "no analysis". If the profile cannot be
  loaded, only the panel is replaced by a short note; the score is unaffected.
- The two long flagged lists and the full exclusion list are closed by default,
  so the score and categories stay at the top.
- Checked in headless Chrome against a real server: the ring counts up (about
  24 after 150 ms, 66 at the end) and shows 66 at once under reduced motion;
  no horizontal overflow at 390 and 1280 px; no JavaScript errors.
- Tests: 3 more in `test_lab_page.py` (13 in all).

## 2026-12-29: Looksmax Lab page (Lab patch 4, commit 3)

The placeholder planning table is replaced by a working page that shows the
index the server calculated for the current analysis. The Lab reuses that
analysis: no second detection, nothing stored, nothing calculated in the browser.

- Scored: the animated ring, the tier, the disclaimer, and confidence worded as
  separate from the score. Three category cards (index, bar, metrics used) open to
  each metric's value, index, target, how it scores, where the target comes from,
  and a note that the curve is a design choice. Flagged and calibration-only
  measurements are listed apart, with reasons.
- Other states: no analysis, an older analysis without an index, too little data
  (values shown, no score or tier, with the reasons) and a broken result (a notice,
  no number).
- The page is drawn from the analysis in the store when it opens, and choosing a
  new photo clears that analysis, so an old score cannot appear for a new photo.
- Reduced motion: the final number is drawn at once and no frames run.
- The Lab moved out of "Not built yet" in the menu and onto the Start page's
  "Also" line, marked Experimental.
- Fixed while building: a list containing `null` passed to `append` prints the
  word "null" in a browser, so the page filters and flattens what it appends.
- Tests: `test_lab_page.py` (10 tests, real page in Node on real responses);
  start-page and menu tests updated for the Lab's new place.

## 2026-12-29: Animated score ring (Lab patch 4, commit 2)

`frontend/js/score-ring.js` draws the Lab score as an SVG ring that fills while
the number counts up from 0 to the real result (about 1.1 s, ease-out).

- It takes only the view-model's `overall`, so there is no way to animate a
  score the server did not return.
- The text alternative ("Experimental index 58 out of 100, tier HTN. Entertainment
  only, not a percentile.") is final from the first frame. The animated digits and
  the drawing are hidden from screen readers, so nothing is announced per frame.
- With reduced motion the final state is drawn at once and no frame is requested.
  `cancel()` jumps to the final state, so leaving the page cannot leave a loop running.
- The animation ends on the exact rounded result.
- `fake_dom.mjs` gained `createElementNS`, so tests can check the ring is real SVG.
- Tests drive a fake clock frame by frame (`test_score_ring.py`, 10 tests).

## 2026-12-29: Looksmax Lab view-model (Lab patch 4, commit 1)

`frontend/js/lab-model.js` decides what the Lab page will show from the `psl`
part of an analysis. It has no DOM and no network access, and it calculates
nothing: the index, tier and reasons all come from the server.

- Five states: `none`, `old` (analysis made before the index existed),
  `unavailable`, `insufficient` and `scored`.
- A score is shown only for a complete `scored` result. A null, string, negative
  or over-100 index, a missing tier or a bad category index becomes
  `unavailable`, with no number that could pass for a score.
- Flagged and calibration-only measurements are listed apart from the score.
- Confidence is a separate field and never alters an index.
- Tests run the real module in Node on real `/analyze` responses
  (`test_lab_model.py`, 17 tests).

## 2026-12-28: Retire the placeholder Looksmax engine (PSL patch 3, commit 4)

`backend/app/looksmax.py` was the first, unconnected sketch of a rating engine:
one preset with placeholder cut-offs, so it could never give a tier. `psl.py`
replaces it. Its tests are kept and still pass; nothing is deleted.

- The six tier names now live in one place, `psl.TIERS`. `looksmax.TIERS` is the
  same list, imported, so the two can no longer disagree.
- `looksmax.py` opens with a DEPRECATED notice that points to `psl.py`.
- `test_looksmax_retired.py` fails if any app module imports the old engine
  again, if the tier names split, or if the notice is removed.

Not done here: the README still describes the old engine and says the Lab is
not connected. That is corrected with the other documentation in patch 5.

## 2026-12-28: The JSON export carries the experimental index (PSL patch 3, commit 3)

The Reports JSON export gains one field, `experimental_psl_index`: the whole
`psl` result of that analysis, with its profile id and version, the status, the
indices, the per-measurement audit with reasons, the confidence and the
disclaimer. A saved file can now be traced to the exact scoring profile that
produced a number, and the number can be rechecked from `/api/psl/profile`.

- It is the only change to the export. The format stays `craniofacial-analysis/1`
  because a field was added and none removed or changed; the measurement rows and
  the CSV columns are unchanged, and tests still check both.
- An analysis made before this version has no index, so the field is `null`
  instead of the export failing (tested with an old-style analysis).
- `test_reports_export.py` runs the real Reports page in Node, so these checks
  exercise the actual download code.

The export carries the "not a percentile" disclaimer inside the field, so the
score does not travel without it.

## 2026-12-28: Published PSL profile (PSL patch 3, commit 2)

New `GET /api/psl/profile` publishes everything a result depends on, so a score
can be checked by hand: the profile id and version, the minimum-data gates, each
metric's inputs, target band, falloff, weight and provenance, the method as
plain numbered steps, labels that say what each kind of provenance does and does
not mean, and an eligibility table with every one of the 36 measurements and the
reason it is scored, flagged or excluded. It needs no photo.

- `test_api_psl_profile.py` rebuilds an index for 25 random faces using only the
  published numbers, with none of the engine's scoring code, and checks it
  equals the engine's answer. That test found a real inconsistency: the engine
  built the overall from category numbers it had already rounded to one decimal,
  so a hand calculation from the published method could differ by about 0.05.
  The overall is now computed from unrounded numbers and rounded only for
  display. Example results from the earlier commit (such as the hand-worked 58.3)
  are unchanged.
- The provenance labels are tested not to overclaim: community conventions are
  "not from a cited study", classical canons are "not population data", and no
  metric is labelled as literature.
- The profile in the endpoint and the one in an analysis carry the same id and
  version.

Limit: this documents the scoring. It does not validate it against any outside
rating.

## 2026-12-28: The experimental index in the analysis response (PSL patch 3, commit 1)

`POST /analyze` now returns a new top-level `psl` key: the result of
`psl.evaluate()` for that photo's measurements and photo checks. Nothing that was
already in the response changed (a test lists the eleven existing keys and checks
that `psl` is the only addition), so older clients and saved exports keep
working.

- The result has the same shape every time: `status` (`scored`,
  `insufficient_data` or `unavailable`), `overall` (`index` and `tier`, both
  `null` unless scored), `metrics`, `categories`, `coverage`, a per-measurement
  `measurements` audit with reasons, `confidence` and the disclaimer.
- Not enough usable data gives `insufficient_data` with the reasons and no index
  or tier. A lower third of zero or a face cropped by the photo edge are both
  tested end to end.
- The index is extra information, so it can never break an analysis: if scoring
  raises, the analysis is still returned with `status: "unavailable"` and the
  cause is logged.
- The photo checks are passed in and lower the reported confidence only. A test
  shows the index is the same with or without the warnings that the 20 x 30 test
  image trips.

Limits: the index is only as good as its four approximate inputs, and nothing in
this commit checks it against real photos. The Lab page does not show it yet
(patch 4). `looksmax.py` is untouched and still unused.

## 2026-12-27: Property tests for the PSL index (PSL patch 2, commit 2)

`test_psl_properties.py` checks rules that must hold for any input, using 40
fixed seeds so a failure can be repeated: every index stays between 0 and 100
and the overall sits among its categories; moving a value away from its target
never raises its index; key order and photo warnings cannot change an index;
the height ratio ignores the size of the face; and missing values or NaN give an
`insufficient_data` result with strict-JSON output, never a number or an error,
including a lower third of zero.

These show the scoring maths is consistent. They do not show that the index
means anything about a real face.

## 2026-12-27: Experimental PSL index engine (PSL patch 2, commit 1)

New `backend/app/psl.py` turns an existing analysis into an experimental,
entertainment-only index. It is not connected to the API or the Lab page yet
(patch 3 and 4). It reads values that are already measured; it never detects a
face and stores nothing.

How it works, in the order it runs:

1. Eligibility. A metric is used only if every measurement it reads is currently
   `approximate`, is not an alias, and has a value. Flagged (`needs_verification`)
   and `unreliable` measurements are listed with a reason but never scored.
   A missing value is left out, never counted as zero.
2. Normalisation. Each value becomes 0 to 100 from an explicit target band and a
   straight-line falloff to zero.
3. Aggregation. Weighted mean per category, then over the categories that have a
   score.
4. Gates. At least 4 independent metrics in at least 3 categories, and no
   cropped face. Otherwise the result is `insufficient_data`, with no index, no
   tier and no per-metric indices, and a list of reasons.
5. Confidence is reported beside the index and never changes it. It is never
   "high".

Versioned profile `psl-experimental` 1.0.0 has four metrics: mean canthal tilt
(Eyes); left-right difference in canthal tilt and in outer eye corner height
(Symmetry); middle against lower third height (Proportions). Targets are a
community convention (tilt +5 to +8 degrees) or classical canons (symmetry,
equal thirds). The falloff widths and weights are labelled `design_choice`
because no study fixes them. No range is called "literature": the profile has no
cited study, and a test enforces that a "literature" entry needs a citation.
Eye corner height is divided by the assumed pupil distance so no metric depends
on the 63 mm assumption.

Two existing measurements were found unsuitable for scoring and are excluded
with the reason stored in the result:

- `interpupillary_width` is always exactly 63 mm, because the whole face is
  scaled to that value. Checked with random landmarks. It describes the
  calibration, not the face.
- `fifths` and `fifths_pct` are five segments across the eyes divided by the
  pupil distance. They are not the classical facial fifths, and the "20% each"
  note on `fifths_pct` cannot hold, since the five segments together span more
  than the pupil distance. Their note text is unchanged for now.

Honest limits: only four metrics currently qualify, so the gates need all four.
The index has no validation against any outside rating. The tier is one of six
evenly spaced bins of 0 to 100, not a community threshold. `looksmax.py` is
unchanged and still unused; patch 3 decides how it is retired.

`test_psl.py` (43 tests) includes a result worked out by hand and checks that
changing flagged values, the pupil distance or the photo warnings cannot change
the index. Removing each of four safety checks in turn made a test fail.

## 2026-12-27: Phone layout fixes and regression pass (UI redesign, commit 4)

The light theme was checked at phone (390 px), tablet (768 px) and desktop
(1280 px) widths in headless Chrome with a mocked analysis, on every page.

- Landmark Studio on a phone listed every control before the photo, which
  started about 1,250 px down the page. When the layout is stacked the photo now
  comes first, then the controls, then the long landmark table. The wide layout
  is unchanged (controls left, photo right).
- Photo quality chips kept stretching into tall ovals when their label wrapped
  on a narrow screen. They now keep their natural height.

Results of the pass:

- No horizontal overflow on any of the 9 pages at 390, 768 or 1280 px.
- No JavaScript errors or failed page loads while visiting every page.
- The phone menu opens, sets `aria-expanded`, and closes after choosing a page.
- Full suite: 399 tests pass, also with a non-UTF-8 locale (the Windows
  encoding check).

Not checked: real photographs (the test image is a flat grey picture, so the
landmark dots do not sit on a face), a real phone, screen readers, and how
long first-time users take to find things. These need a person.

## 2026-12-27: Page polish for the light theme (UI redesign, commit 3)

After the colour and shell work, every page was screenshotted in the new theme
and the problems that showed up were fixed. Most pages needed nothing more
than the new tokens.

- Face Analyzer: on wide screens the photo card now stays in view while the long
  results list scrolls beside it, so the dots can be checked against the numbers
  without scrolling back up. The picture is capped to fit the window (with a
  240 px floor) and letterboxed on the dark stage, never stretched. Below 981 px
  the layout stacks and nothing sticks.
- Status chips in table cells wrap as rounded boxes instead of stretched ovals
  ("Needs verification" on two lines).
- The coloured legend dots get a thin edge, because the pale yellow and pink
  stage colours disappeared on a white card.
- New guard in `test_page_styles.py`: any colour written in `app.css` outside
  `:root` must be on a short list with a stated reason, and pages may only set
  inline colours for the landmark-group dots. `test_results_layout.py` now
  checks that table chips may wrap instead of matching one exact line of CSS.

Left alone on purpose: the Looksmax Lab page. It is rebuilt in patch 4 from real
analysis data, so restyling its placeholder table now would be thrown away.
The Start page was reworked on 2026-12-26 and needed no change.

Checked in headless Chrome at 1280 px with a portrait test image: the card top
sticks at 72 px, its bottom stays inside an 800 px window, and at 900 px it is
not sticky. Not checked: real photos, a phone-sized window (commit 4).

## 2026-12-27: Light application shell (UI redesign, commit 2)

The sidebar, header and shared buttons and chips are restyled for the light
theme on top of the new tokens. Pages are not touched in this commit.

- Sidebar: a brand mark drawn in CSS (the same ring as the tab icon, now green),
  40 px menu rows, a soft-green current page with a green bar and bold text, so
  the current page is not shown by colour alone, and focus rings drawn inside the
  row so the scrolling sidebar cannot clip them.
- Header: fixed minimum height and the page background colour.
- The mobile Menu button is a secondary button instead of a solid green one.
- Buttons get a pressed state and secondary buttons a soft-green hover. Status
  chips get a white fill so they read on tinted cards.
- The browser tab icon is green to match.
- The dark landmark stage and its tooltip are unchanged. New `test_shell.py`
  holds these decisions in place, including that the old blue is gone.

## 2026-12-27: Light design tokens with checked contrast (UI redesign, commit 1)

The app moves from a dark navy theme to a white and forest-green research
theme. This commit changes colours only: the `:root` tokens, the few colour
literals that assumed a dark page, and the declared colour scheme. Layout and
behaviour are unchanged. The sidebar, header and page layouts follow in the
next commits.

- New tokens: page `#F6F8F6`, card `#FFFFFF`, secondary surface `#EEF3EF`,
  soft green `#E7F2EB`, border `#DEE6E0`, text `#202A25`, primary green
  `#176B4D`.
- Three values from the brief failed WCAG AA and were adjusted: secondary text
  `#718078` (4.15:1 on white) is now `#5C6A62` (5.7:1); white-on-`#23875C`
  buttons (4.48:1) use the darker green; the status colours are darker than the
  dark theme's so they read as text on white.
- Form controls, the secondary button and the drop zone use a new
  `--line-strong` border (3.4:1 on white) so their edges are visible. Cards keep
  the pale border, which is decoration.
- The landmark stage and its tooltip stay dark.
- New `test_contrast.py` reads the tokens from `app.css` and fails if any text,
  status, button or focus-ring pair drops below its threshold.

Not checked here: how the new colours look on a real monitor in daylight, and
the legend dots (they reuse the bright stage colours and now sit on white).

## 2026-12-26: Draw the Start page at once and check the server afterwards

The Start page waited for the server's methodology answer before it drew
anything, only so it could show a warning if the server was down. A slow or hung
server left a blank page, and a down server still offered an upload that could
only fail.

- The page now draws immediately. The server check runs afterwards.
- If the server cannot be reached, a red notice appears at the top ("Could not
  reach the server. Is it still running? Photo upload is switched off. Start the
  server, then reload this page."), the drop zone is switched off and says why.
  Nothing changes when the server is fine.
- Frontend and tests only. No API, export or measurement value changed.
- Tests, added to `backend/tests/test_start_here.py` (3 new, 1 replaced): the
  warning and the switched-off upload when the server is down, no warning when
  it is up, and the page still being drawn when the server check never answers.
  Checked in headless Chrome: with the check delayed by 3 s the heading was on
  screen after 0.1 s, and with the request blocked the notice and the
  switched-off upload appeared. Only the page's first visit to the server is
  covered. Whether the server comes back later is not detected until a reload.

## 2026-12-26: Two-column Start page, upload first, shorter limits notice

The Start page was a single column of equal boxes. The limits notice, three steps
and a button came before anything you could do, and a list of "Other pages"
repeated the side menu.

- On a wide screen the steps and your last analysis now sit side by side. On a
  narrow screen they stack. With no analysis yet there is one column.
- The photo chooser is the first thing in its card, with the three steps under
  it. Measured in headless Chrome, the upload control starts 426 px from the top
  on a 1280 px screen (the old button was at 550 px) and 584 px on a 390 px
  phone (the old button was at 927 px).
- The limits notice keeps every limit but is worded more tightly (420 characters
  instead of 465) and spaced more tightly. Its height fell from 209 px to
  195 px on a wide screen and from 418 px to 325 px on a phone. It still comes
  before the upload.
- The "Other pages" card is now one line: Landmark Studio, Measurements,
  Reports and Settings and Methodology as links, each with a short description
  on hover, then the pages not built yet. A "Prefer the full page?" link under
  the steps opens the Face Analyzer.
- The older disclaimer test file now reads Node's output as UTF-8, like the newer
  ones, because the "·" separators on this page would otherwise fail it under a
  strict non-UTF-8 locale.
- Frontend and tests only. No API, export or measurement value changed.
- Tests: `backend/tests/test_start_layout.py` (6 tests, run in Node; the
  stylesheet is checked as text). The two-column look itself was checked in
  Chrome, not by the tests. Overflow is 0 px at both widths, with and without a
  stored analysis.

## 2026-12-26: Summarise the last analysis in plain words on the Start page

The "Your last analysis in this tab" card was developer data: an Analysis ID, the
raw timestamp `2026-12-22 00:00:00 UTC`, and a quality line that read backwards
("7 [OK] 0 [Check] 1 [Info]"). It showed no photo and no next step. After a
failed upload it kept showing the old result, although starting the upload had
already cleared it.

- The card now shows the photo as a thumbnail, its file name, the time as
  `22 Dec 2026, 14:05 UTC`, and the photo checks in one sentence, for example
  "6 of 7 photo checks passed. To look at: landmarks outside the photo." A failed
  check is always named and shown in the warning colour. Checks that are only
  "for information" are not counted as passes or failures.
- Three next steps sit under it: Open results, Landmark Studio, Export.
- The Analysis ID is no longer on this page. It is still in the JSON export and
  on the Reports page.
- The card redraws when an upload fails, so it never shows a result that no
  longer exists.
- Frontend and tests only. No API, export or measurement value changed.
- Tests: `backend/tests/test_start_summary.py` (7 tests, run in Node). The
  thumbnail was checked once in headless Chrome; the tests check its address and
  alt text, not how it looks.

## 2026-12-26: Choose a photo straight from the Start page

Starting an analysis took three steps on two pages: press the blue button on
Start here, choose a file on the Analyzer, then press Analyze. The button only
changed page.

- Start here now has a drop zone. Click it, press Enter on it, or drop a photo
  on it. The photo is analysed and the results open on the Analyzer.
- A wrong file type, a photo over 10 MB, a server error and an unreachable
  server each show their message on the Start page, and the page stays put.
- The rules for choosing and analysing a photo (file types, the 10 MB limit,
  what is remembered, keeping the browser's view of the photo size) now live in
  one new file, `frontend/js/session.js`. The Analyzer uses it too, so the two
  pages cannot drift apart. The Analyzer behaves as before.
- The older Analyzer test file now reads Node's output as UTF-8, like the newer
  ones, so the whole suite also passes under a non-UTF-8 Windows or Linux locale.
- Frontend and tests only. No API, export or measurement value changed.
- Tests: `backend/tests/test_start_upload.py` (10 tests, run in Node with a fake
  network and image). Drag and drop is tested by calling the drop handler, not
  by dragging in a real browser; choosing a file and a server error were also
  checked once in headless Chrome.

## 2026-12-25: Put "what to do first" ahead of system details

The first page opened with a "System status" card (model file, fingerprint,
MediaPipe and Python versions) and eight equal cards, four of them for pages
that do not exist yet. The side menu mixed built and unbuilt pages. The page
also leaned on a background glow, a gradient logo with a drop shadow and a
slide-in on every page, which read as a template.

- The first page is now "Start here". The limits notice stays first, then three
  numbered steps (choose a photo, check the dots, read the results) with one
  button, then a plain list of the pages that work.
- Software versions, the model file and its fingerprint are no longer on the
  first page. They were already on Settings and Methodology, which is where the
  first page now points. If the server cannot be reached, the first page still
  says so.
- The side menu keeps pages that work under Analysis, Output and Reference.
  Facial Intelligence Map, Comparison and Looksmax Lab sit last under "Not built
  yet" (muted, without a tag each). Every route still exists.
- Removed the background glow, the gradient and shadow on the logo, the
  slide-in animation on each page and the hover lift on cards.
- Frontend only. No API, export or measurement value changed.
- Tests: `backend/tests/test_start_here.py` (9 tests; 7 fail on the old
  frontend). `test_dashboard_disclaimer.py` now states the rule directly: the
  limits come before the steps and before everything but the title and intro.
  Checked in headless Chrome: no sideways overflow on any page at 1280 px or
  390 px. Not tested: how a first-time user actually reads the page.

## 2026-12-25: Show each measurement once, in plain language

The Analyzer listed about 45 measurements in one flat table under headings such
as "PSL: FWHR", with repeats (the lower-to-middle height ratio and the canthal
tilt difference each appeared twice, and alar width and nasal width were the
same number). A first-time user had no way to tell which ones mattered.

- The Analyzer now opens with a short summary under plain headings: Height of
  the face, Width of the face, Eyes, Nose, Jaw and lower face, Left and right
  balance. Each measurement appears once.
- A few jargon names are reworded in the summary only (for example "Bizygomatic
  width" is "Cheekbone width"). The names chosen in the 2026-12-23 naming audit
  are left as they were.
- The trust label (Approximate, Needs verification, Unreliable) stays beside
  every number. Nothing that carries a warning is hidden.
- The summary leaves out repeats, old names and measurements that have no value
  in this photo. "Show all measurements" opens the full list with the technical
  names, and it still holds every measurement.
- Display text only. Measurement ids, API paths, the definitions endpoint and
  exports are unchanged; no measurement value changed.
- New file `frontend/js/plain.js` holds the grouping and the plain names.
- Tests: `backend/tests/test_measurement_summary.py` (9 tests). Seven of them
  fail on the old page. They run the real page in Node. They check structure and
  text, not how it feels to a first-time user, which has not been tested.

## 2026-12-25: Stop the Analyzer results table overflowing the page

The measurement table on the Analyzer page was wider than its card. On a
1280 px screen it pushed the page 87 px sideways, and on a 390 px phone 185 px.
Two causes: every value cell was forbidden from wrapping, and the table had no
way to scroll inside its card. The five facial fifths also printed as one
run-together string (`29.36,26.47,17.23,22.25,25.77 mm`).

- The five fifths now read `29.36 · 26.47 · 17.23 · 22.25 · 25.77 mm`, one unit,
  and that cell is allowed to wrap.
- The table sits in a `.scroll-x` box, so a table that is too wide scrolls
  inside its card instead of widening the page.
- Status chips may wrap inside table cells.
- Measured in headless Chrome: 0 px sideways overflow on all nine pages at
  1280 px and 390 px (the Analyzer was 87 px and 185 px before).
- Only the display changed. No API, export or measurement value changed.
- Tests: `backend/tests/test_results_layout.py` (7 tests; 6 fail on the old code).
  Layout was checked in Chrome once; the tests guard the cell text and the CSS
  rules, not pixel widths.

## 2026-12-25: Fix the Analyzer page failing to open after a size-mismatch warning

- **Problem:** When the server reads a photo at a different size than the browser shows it (usually a rotation flag), the analysis carries a warning. Opening the Face Analyzer again with such an analysis (leave the page and come back) failed with "This page could not be shown: Cannot read properties of null (reading 'naturalWidth')". Cause: the page builds the results before the photo has been loaded into an image object, and the warning text read the browser's photo size from that image. Reproduced in headless Chrome and with a fake document.
- **Change:** The browser's photo size is now stored on the analysis (`browserSize`) at the moment the analysis is made, and the warning reads it from there. If an analysis has no recorded size, the warning says "a different size" instead of failing. The warning wording is unchanged.
- **Files:** `frontend/js/pages/analyzer.js`, `backend/tests/test_analyzer_revisit.py`.
- **Tests:** Four tests open the real Analyzer page in Node with a photo that never finishes loading: the page opens with a size mismatch; the warning states both sizes; an analysis without a recorded browser size still opens; no warning appears when the sizes match. Three fail on the old page. Full suite: 324 passed.
- **Limits:** This stops the crash. It does not fix the cause of a mismatch, and the warning still tells the user not to trust the numbers.

## 2026-12-24: Put the calibration record into the JSON export

- **Problem:** The Reports page says every export carries the calibration status "so a number can be traced back to how it was produced". The JSON export's only calibration field was `calibration_status`, which copies the maths engine's generic label `inherited_from_input` and says nothing about where the millimetre scale came from. The `calibration` object that every analysis has carried since 2026-12-23 (method, assumed 63 mm, measured iris distance, "not physically calibrated", what the scale does not guarantee) was not exported, so a saved file could not be traced back to how its numbers were scaled.
- **Change:** The JSON export now includes a `calibration` field taken from the analysis, or `null` for an older analysis that does not have one. `calibration_status` and every other field are unchanged, so the export format stays `craniofacial-analysis/1` and anything reading old exports still works. The CSV is unchanged: its columns are fixed and each row already carries its own calibration text. The backend is not touched.
- **Files:** `frontend/js/pages/reports.js`, `backend/tests/test_reports_export.py`, and a small addition to the test helper `backend/tests/js/fake_dom.mjs` (it now remembers click handlers and has a `body`, so a test can press a page's buttons).
- **Tests:** Five tests run the real Reports page in Node against a real `/analyze` response from the backend and read the file the page would download: the export carries the calibration record exactly as the analysis has it; `calibration_status` is still there; the set of export fields is the old set plus `calibration`; an analysis without calibration exports `null` instead of failing; the CSV columns and row count are unchanged. Three of them fail on the old page. Checked once in headless Chrome against the real server: a real download held the `calibration` object next to `calibration_status`. That used the stand-in analysis from the tests, not a face photo. Full suite: 320 passed.
- **Limits:** This makes the export honest about how the scale was set. It does not make the scale more accurate: it is still an assumed 63 mm iris distance. The CSV does not carry the new record, and the Measurements page does not display it.

## 2026-12-23: Test the maths on general rules, and fix an undefined canthal tilt

- **Problem:** The existing tests check single numbers on one hand-made face. Nothing checked rules that must hold for every face: moving a face must not change any measurement, resizing it must scale lengths and leave ratios, percentages and angles alone, and a face that cannot give a number must give `None`, never NaN or infinity.
- **Change:** New test module `test_anthropometric_properties.py` with 149 cases from fixed seeds. It checks translation invariance, uniform scaling (lengths scale by the factor; ratios, percentages and angles do not), degenerate faces (zero pupil separation, zero alar width, zero midface height, zero upper-face height, coincident points in the tilt and jaw angles, all landmarks at one point, a face a billion times too small) and numerical stability (40 random faces and sizes from 1e-3 to 1e6). Which outputs are lengths comes from the `unit` field in `definitions.py`, and comparisons allow exactly the engine's rounding step.
- **A failed property, explained:** When the outer and inner canthus of one eye coincide, the tilt came out as exactly `0.0` degrees, the same as a level eye. Cause: `np.arctan2(0, 0)` returns 0 without an error, so a line with no length was given a direction. The jaw angles already returned `None` for the same situation. `_canthal_tilt_deg()` now returns `None` when the two points are no more than 1e-6 apart in the image plane, and the tilt difference (in both the angles and the symmetry sections) is `None` if either tilt is. Valid inputs give the same numbers as before, and a genuinely level eye still gives `0.0`. `looksmax.py` already ignores a missing tilt.
- **Files:** `backend/app/anthropometrics.py`, `backend/tests/test_anthropometric_properties.py`.
- **Tests:** Three of the new tests fail on the old engine (the two coincident-canthus cases and the symmetry value). Translation, scaling and the other degenerate cases already held. Full suite: 315 passed.
- **Limits:** These tests show the maths is consistent, not that measurements are accurate on real faces. The `1e-6` limits are absolute, so a face smaller than that is reported as undefined; the extractor always scales to 63 mm first. `jaw_width_diff` is still a placeholder that is always `None`, and the tests allow exactly that one missing value on a plausible face. The 3D canthal tilt ignores depth (z) by design.

## 2026-12-23: Correct measurement names that claimed more than the maths does

- **Problem:** Three display names promised something the formula does not calculate. "Chin projection" (`chin_projection`) is the vertical subnasale-to-menton height, the same number as lower third height; projection would mean how far forward the chin sits, which a y-only formula cannot show. "Midface ratio" (`midface_ratio`) and "Chin projection ratio" (`chin_projection_ratio`) are the same number, the lower third divided by the middle third. "Facial width-to-height ratio (FWHR)" divides by the height from the top of the face mesh, which is not a hairline, and its note printed literature ranges that were measured with a different height. Confirmed by reading `anthropometrics.py` and running it on a hand-made face.
- **Change:** Display text only. IDs, value paths and the maths are unchanged. `chin_projection` is now "Lower-third vertical height (legacy alias)"; `chin_projection_ratio` is "Lower-to-middle facial height ratio" and `midface_ratio` the same name plus "(legacy alias)"; `fwh_ratio` is "Bizygomatic width / mesh-top-to-subnasale height ratio (experimental)". Definitions and notes now say what is calculated, that an alias must be counted once, and that the FWHR is not comparable with published values. The literature ranges were removed from the FWHR note. Statuses are unchanged.
- **Files:** `backend/app/definitions.py`, `backend/tests/test_definition_audit.py`.
- **Tests:** 17 tests, five of which fail on the old names. They check that IDs and value paths are kept, that every definition still resolves to an engine output, that each name matches the number the engine returns on a hand-made face (lower third 20, ratio 20/30, FWHR over a height of 50), that no y-only formula is called a projection, that aliases point at real originals and still count once, and that the warning statuses are kept. In headless Chrome the Measurements page shows the new names with their status chips and no horizontal overflow at 1280 and 375 px. Full suite: 166 passed.
- **Limits:** The categories "PSL: Jaw & Chin" and "PSL: Midface" still group these under chin and midface headings, and the Lab planning table still uses the old terms. `PSL_AUDIT_AND_METHODOLOGY.md` is untouched and still uses the old names. The FWHR note states that published values generally use another upper boundary; that statement comes from general knowledge of the literature and was not checked against a source here.

## 2026-12-23: Say how the measurement scale was set, in every analysis

- **Problem:** The scale comes from assuming the iris centres are 63 mm apart, but a response only said that in the unit labels and in general notes on the Methodology page. The maths engine labels its own output `input_coordinate_units` and `inherited_from_input`, while the definitions say "mm (estimated)". Nothing in an analysis response said how the scale was set or that it is not a physical calibration.
- **Change:** `/analyze` now returns a `calibration` object built by `calibration_metadata()` in `definitions.py`: the method, `status: "estimated"`, `physically_calibrated: false`, the unit, the reference landmarks (468 and 473), the assumed 63 mm, the iris distance measured in this photo, the resulting mm-per-pixel scale, a description of the scaling, and two lists: what the scale guarantees and what it does not. `/api/methodology` returns the same description without measured values as `calibration_model`. Existing fields, the engine's own unit and `calibration_status` are unchanged.
- **Files:** `backend/app/definitions.py`, `backend/app/main.py`, `backend/tests/test_calibration_metadata.py`.
- **Tests:** Ten tests: every analysis has the object; it says estimated and not physical; the landmark indices and 63 mm match the constants the extractor uses; the measured distance matches `ipd_pixels` and scale times distance gives back 63 mm; the limits are stated; the method description has no invented numbers; the old response fields and engine labels still exist; and the real extractor (with a stand-in detector) produces a mesh whose iris distance is what the metadata says. Full suite: 149 passed.
- **Limits:** The Reports export does not include the new object yet; it still carries only the engine's `calibration_status`. The frontend does not display it. Neither is changed here.

## 2026-12-23: Refuse to analyse when the measurement scale cannot be set

- **Problem:** The extractor scales the face so the two iris centres (landmarks 468 and 473) are 63 mm apart. If that distance was 0 or below 1e-6, it skipped the scaling and carried on, so the response held unscaled pixel-sized numbers that the interface labels as estimated millimetres. A NaN distance did the same, because `NaN > 1e-6` is false. Confirmed by running the old extractor on a fake detector: irises at the same point and a NaN iris coordinate both returned a normal result.
- **Change:** `scale_to_reference_ipd()` in `geometry.py` (no MediaPipe in it, so it is easy to test) sets the scale and raises `CalibrationError` if the iris distance is not finite and above `MIN_IPD`, or if the iris coordinates are not finite. `CalibrationError` is a `ValueError`, so the existing handler in `main.py` already returns HTTP 422 with the message. The 63 mm figure is now the named constant `REFERENCE_IPD_MM`.
- **Files:** `backend/app/geometry.py`, `backend/app/landmark_extractor.py`, `backend/tests/test_calibration.py`, `backend/tests/test_api.py`.
- **Tests:** 20 new tests: a valid distance gives exactly 63 mm and every point gets the same factor; zero, near-zero and non-finite iris coordinates (NaN, +inf, -inf, each side) are refused with a message naming landmarks 468 and 473; the input array is not changed; a distance just above the limit is accepted; the real extractor, run with a stand-in detector, scales a normal face and stops on coincident or NaN irises (these two fail on the old extractor); the API returns 422 with the reason. Full suite: 139 passed.
- **Limits:** This only stops an unusable scale. A usable but wrong scale (a real pupil distance that is not 63 mm, or an iris landmark placed badly) still gives plausible-looking numbers. The accepted minimum of 1e-6 is a numerical safety value, not an anatomical one.

## 2026-12-22: Document the Windows "blocked by Application Control" error

- **Problem:** On some Windows computers MediaPipe fails to load with `WinError 4551` because an Application Control policy blocks one of its DLL files. The workarounds existed only as loose notes on one computer, so anyone who cloned the project and hit the error had nothing to follow.
- **Change:** Added `docs/TROUBLESHOOTING-WINDOWS.md` and a link to it from the README run section. The options are ordered from least to most invasive: WSL first, then finding the blocking policy, a different MediaPipe version, a Defender exclusion, and turning off Smart App Control last with a warning that it cannot be re-enabled without a reset. Personal paths and unverified claims about which Windows update causes the block were left out.
- **Files:** `docs/TROUBLESHOOTING-WINDOWS.md`, `README.md`.
- **Tests:** None; documentation only. The WSL steps and the older MediaPipe version have not been run against this project from this write-up, and which policy applies on a given computer is not confirmed. Full suite unchanged: 119 passed.

## 2026-12-22: Give the photo canvases a text description

- **Problem:** The Analyzer and Studio draw the photo and landmarks on a `<canvas>`, which is only pixels. A screen reader announces it as nothing, so the main thing on the page had no text alternative. Confirmed by reading the code: neither canvas had a role or label.
- **Change:** Both canvases now have `role="img"` and an `aria-label` from `canvasLabel()` in `overlay.js`: "Analyzed photo with facial landmarks overlay" once there is an analysis, and "Selected photo, not analyzed yet" before. The Analyzer updates it each time it redraws, so the label never claims an analysis that has not happened.
- **Files:** `frontend/js/overlay.js`, `frontend/js/pages/analyzer.js`, `frontend/js/pages/studio.js`, `backend/tests/test_canvas_accessibility.py`.
- **Tests:** Four tests render the real Analyzer and Studio pages in Node with a fake document (skipped when Node is not installed) and check the role and label before and after an analysis. They fail before the change. This describes the picture only; the landmark positions are still reachable by hover only, and a screen reader user cannot judge whether the dots sit on the face. Checking with a real screen reader is still needed. Full suite: 119 passed.

## 2026-12-22: Landmark Studio tooltip shows how far to trust each landmark

- **Problem:** The Studio says wrong landmark positions are the most likely cause of wrong measurements, but the hover tooltip gave only the index and name. The status (Approximate, Needs verification, Unreliable) was in the table lower on the page, away from the photo where you judge the position.
- **Change:** `landmarkTipText()` in `overlay.js` builds the tooltip text, and the Studio uses it. A named landmark now reads like "Landmark 10: Top of face mesh (trichion, approx.) (Unreliable)". A plain mesh point is unchanged and has no status.
- **Files:** `frontend/js/overlay.js`, `frontend/js/pages/studio.js`, `backend/tests/test_landmark_tooltip.py`.
- **Tests:** Four tests (skipped when Node is not installed): all 23 named landmarks show their real status, the hairline point says Unreliable, a mesh point has no status, and an unknown status is shown without brackets. They fail before the change because the function did not exist. The status labels come from `definitions.py`, so a new landmark is covered automatically. In headless Chrome, hovering the hairline point showed "(Unreliable)" and the nose tip "(Approximate)"; the analysis there was built by the real engine from a synthetic mesh, not from a real face photo. Full suite: 115 passed.

## 2026-12-21: Show placeholders while a photo is analysed

- **Problem:** Pressing Analyze changed only a line of text and a thin progress bar, while the results area stayed empty or showed the previous run's content.
- **Change:** While the request runs, the results area shows grey placeholder cards (the Panel Raised colour) and is marked `aria-busy`; the placeholders are hidden from screen readers. If the analysis fails, the normal results area comes back along with the error message. The pulse animation is switched off by the existing reduced-motion rule.
- **Files:** `frontend/css/app.css`, `frontend/js/ui.js`, `frontend/js/pages/analyzer.js`, `backend/tests/test_loading_skeleton.py`.
- **Tests:** Four tests (skipped when Node is not installed): the placeholder cards are hidden from screen readers, have the right number of bars, use the right colour and respect reduced motion. They fail before the change. The Analyzer wiring was checked by hand in headless Chrome against the real server, with a held request: the placeholders showed, the button was disabled, and after an error they were gone and the normal results area returned. Full suite: 111 passed.

## 2026-12-21: Put the limits first on the Dashboard

- **Problem:** The only warning on the Dashboard was one sentence in the lead paragraph, plus a small badge in the top bar. A first-time visitor could read the status and session cards without meeting the main limits.
- **Change:** A card titled "Experimental research tool" now comes straight after the page title, before System status. It says: not a medical device and not clinically validated; distances rest on a 63 mm pupil-distance assumption; nothing has been checked against reference measurements; the photo is analysed on this computer and not saved. The lead sentence no longer repeats the warning. Wording follows the existing README and Methodology text.
- **Files:** `frontend/js/pages/dashboard.js`, `frontend/css/app.css`, `backend/tests/test_dashboard_disclaimer.py`.
- **Tests:** Two tests run the real `dashboard.js` in Node with a fake document (skipped when Node is not installed): the card comes before the first grid, which holds System status, and its text names the four limits. Both fail before the change. Full suite: 107 passed.

## 2026-12-21: Make status chips make sense to a screen reader

- **Problem:** The chips already show a word, so colour is not the only signal. But a screen reader read only that word out of context ("Check", "OK", "Info"), which says little, and read the measurement chips with no hint that they are a status. A review note said chips "use colour alone"; that was not accurate, and this change fixes the real gap.
- **Change:** `statusChip` and `qualityChip` keep the same visible word and size, hide it from screen readers (`aria-hidden`), and add a visually hidden phrase they hear instead: "Status: Needs verification", "Check passed", "Check flagged", "For information only". Added the `.sr-only` utility class. In headless Chrome the chips had identical sizes before and after.
- **Files:** `frontend/js/ui.js`, `frontend/css/app.css`, `backend/tests/test_chip_accessibility.py`, `backend/tests/js/fake_dom.mjs`.
- **Tests:** Five tests run the real `ui.js` in Node with a small fake document (skipped when Node is not installed). Three fail before the change. This tests the markup, not a real screen reader, which still needs checking by hand. Full suite: 105 passed.

## 2026-12-21: Name the type scale as CSS tokens

- **Problem:** The five sizes the page uses most (page title 26px, card heading 15px, body 15px, nav and tag labels 11px, monospace 0.92em) were typed as plain numbers in several rules, so changing one meant hunting for it.
- **Change:** Added `--text-page-title`, `--text-card-heading`, `--text-body`, `--text-label` and `--text-mono` to `:root` and used them in the six rules that had those values. The values are identical, so nothing looks different. The other sizes (12px, 13px and the two inline sizes in `studio.js` and `measurements.js`) have no token yet and are unchanged.
- **Files:** `frontend/css/app.css`, `backend/tests/test_css_tokens.py`.
- **Tests:** Three checks: every token is defined with its value, every token is used, and no `--text-*` variable is used without being defined. Two fail before the change. In headless Chrome the computed sizes of body, h1, card h2, nav label, tag and code were identical before and after. Full suite: 100 passed.

## 2026-12-21: The Lab counts a value once, whatever it is called

- **Problem:** The Lab's rule is that a tier needs at least 4 calculated metrics. Presets for `alar_base_width` and `nasal_width` (the same number) would have counted as two, so the minimum could be met with fewer independent measurements than it claims.
- **Change:** `evaluate()` counts metrics through `canonical_measurement_id()`. The tier is still the mean over the metrics that were rated. The Lab is still not connected to the app and its ranges are still placeholders; this only fixes the counting rule before it is wired in.
- **Files:** `backend/app/looksmax.py`, `backend/tests/test_looksmax.py`.
- **Tests:** Two new tests, both failing before the change: duplicates count once (used was 2, not 1), and a genuinely different second metric still meets the minimum (used was 3, not 2). Full suite: 97 passed.

## 2026-12-21: Declare the three PSL outputs that repeat an earlier value

- **Problem:** `nasal_width` equals `alar_base_width`, `chin_projection` equals `lower_third_height`, and `midface_ratio` equals `chin_projection_ratio` (found by comparing every output on a random face). Nothing in the definitions said so, so a rating or a count of "how many measurements" could count one value twice.
- **Change:** Each copy has a `duplicate_of` field in `definitions.py`, and `canonical_measurement_id()` maps an id to the measurement it really comes from. The values and the API output are unchanged.
- **Files:** `backend/app/definitions.py`, `backend/tests/test_duplicate_measurements.py`.
- **Tests:** Four new tests: declared copies are equal, any two equal outputs must be declared (so a new accidental duplicate is caught), targets are real, and the id mapping. Full suite: 95 passed.

## 2026-12-21: Missing facial fifths are None, not an empty list

- **Problem:** When the pupils coincide, `fifths` came back as `[]` while `fifths_pct` came back as `None`. Every other unavailable value is `None`. The Measurements page shows `None` as "n/a" but `[]` as a blank, and the JSON and CSV exports differed between the two.
- **Change:** `fifths` is `None` when it cannot be calculated, and `fifths_pct` follows it.
- **Files:** `backend/app/anthropometrics.py`, `backend/tests/test_psl_measurements.py`.
- **Tests:** A new test for coinciding pupils checks both values are `None`. It fails against the old code (`[] is None`).

## 2026-12-21: Landmark Studio group checkboxes start ticked

- **Problem:** The Studio makes one checkbox per group the server defines (7), but its starting options listed only 3 (vertical, eyes, nose). For the four PSL groups (pupils, mouth, jaw, cheek) the checkbox read an unset value, so it showed unticked while the points were drawn. The first click ticked a box that was already on, so it appeared to do nothing. Found by reading the code and confirmed by comparing the group names in `overlay.js` and `definitions.py`; not tried in a browser.
- **Change:** `defaultGroups(defs)` in `overlay.js` builds the starting options from the groups the server sends, and the Studio uses it.
- **Files:** `frontend/js/overlay.js`, `frontend/js/pages/studio.js`, `backend/tests/test_frontend_groups.py`.
- **Tests:** One test runs the real `overlay.js` in Node and checks every server group starts ticked. It is skipped when Node is not installed. It fails without the change only because `defaultGroups` did not exist, so it guards the new function, not the old inline code.

## 2026-12-20: Document how head rotation is handled

- **Problem:** The Methodology page and README did not say what happens when the pose matrix cannot be used, nor that the rotation maths has only been tested on synthetic points.
- **Change:** Added the rule to the coordinate conventions the server sends to the Methodology page, and a limitation to the README. Both statements match `remove_head_rotation` as tested.
- **Files:** `backend/app/definitions.py`, `README.md`.
- **Tests:** None needed for the wording. Full suite: 89 passed.

## 2026-12-20: Say what an unusable head pose means for the measurements

- **Problem:** With no usable pose matrix the quality check said only that MediaPipe "returned no pose matrix". That is wrong for a matrix that was rejected, and it hid the consequence: head rotation is left in, so the numbers are less reliable.
- **Change:** The note now says the pose was not usable, head turn was not checked, and rotation was not removed. The check stays "info" (see the open decision in the checkpoint).
- **Files:** `backend/app/quality.py`, `backend/tests/test_quality.py`.
- **Tests:** The existing missing-pose test now also checks the note, and fails against the old text. Full suite: 89 passed.

## 2026-12-20: Never apply a mirrored or invalid head-pose matrix

- **Problem:** If MediaPipe's pose matrix were a mirror image (negative determinant), the code skipped the head-pose report but still applied it, so the face was flipped left to right before every measurement. A matrix with invalid numbers would crash the SVD. Neither case has been seen on a real photo; the guard closes the gap listed in the project handover.
- **Change:** `remove_head_rotation` now returns the points unchanged, with a head pose of `None`, when the matrix is missing, smaller than 3x3, contains invalid numbers, or is a mirror image.
- **Files:** `backend/app/geometry.py`, `backend/tests/test_head_rotation.py`.
- **Tests:** Three regression tests (mirror, invalid numbers, wrong size), all failing before the fix. Full suite: 89 passed.

## 2026-12-20: Move head-rotation removal into a testable function

- **Problem:** The step that turns the face back to frontal lived inside `extract_from_bgr`, which needs the MediaPipe model and a photo, so no test could reach it. The pose maths had only been checked by hand.
- **Change:** Moved it, unchanged, into `remove_head_rotation` in `geometry.py`. The extractor now calls it. Behaviour is identical: the old and new code give the same points and head pose on 5,000 random matrices, including mirrored ones.
- **Files:** `backend/app/geometry.py`, `backend/app/landmark_extractor.py`, `backend/tests/test_head_rotation.py`.
- **Tests:** Seven new tests on synthetic points: identity, turning a face back, head pose, scale and shift ignored, distances kept, no matrix, input not changed. These check the maths and the row-vector convention, not real photos.

## 2026-12-19: Document the PSL set, the Lab engine and the duplicate measurements

- **Problem:** The README still described the Lab as listing metrics only and said nothing about the PSL measurements, the rating engine, or that three pairs of PSL outputs are the same calculation. A rating that counted each of them would overstate how many metrics it used.
- **Change:** Updated "How it works" and "Pages", and added a "Known limitations" section. Facts were checked in the code: `looksmax.py` is not imported by the app, and the face width-to-height ratio reads the top-of-mesh landmark.
- **Files:** `README.md`.
- **Tests:** None needed. No code changed.

## 2026-12-19: Known-answer tests for PSL angles, eye opening and symmetry

- **Problem:** The jaw angles, eye-opening ratios and left/right height differences had no tests of their numbers.
- **Change:** Seven tests on the hand-made face: right-angle and 45 degree jaw angles, an angle that cannot be calculated, eye-opening ratios, and height differences in either direction. The eyelid points are set by index because the engine reads them by index, not through `LANDMARKS`.
- **Files:** `backend/tests/test_psl_angles_and_symmetry.py`.
- **Tests:** Full suite passes. No application code changed.

## 2026-12-19: Known-answer tests for the PSL distances and proportions

- **Problem:** The PSL measurements added on 2026-12-17 were only checked for existing and being defined. Nothing checked that their numbers were right.
- **Change:** Added a hand-made symmetric face (`conftest.py`) and nine tests with answers worked out by hand: eye widths, facial fifths, face width-to-height ratio, jaw width, chin projection, and the empty cases.
- **Files:** `backend/tests/conftest.py`, `backend/tests/test_psl_measurements.py`.
- **Tests:** Full suite passes. No application code changed.

## 2026-12-19: Report jaw width difference as unavailable

- **Problem:** `jaw_width_diff` was hardcoded to `0.0`, so every face was shown and exported as having no jaw width difference, although its definition says the value is always None.
- **Change:** Return `None`. The API sends `null`, the pages show `n/a` and the CSV cell is blank.
- **Files:** `backend/app/anthropometrics.py`, `backend/tests/test_anthropometrics.py`, `backend/tests/test_definitions.py`.
- **Tests:** One regression test, failing before the fix. Full suite: 63 passed. API, page, CSV and JSON output checked in a browser with synthetic landmarks.

## 2026-12-18: Return 400 for empty and over-sized images

- **Problem:** OpenCV raises `cv2.error` instead of returning `None` for an empty file or an image with too many pixels, so `POST /analyze` answered 500.
- **Change:** Treat that error as an unreadable image, which gives the existing 400 message.
- **Files:** `backend/app/main.py`, `backend/tests/test_api.py`.
- **Tests:** Two regression tests, both failing before the fix. Full suite: 62 passed.
