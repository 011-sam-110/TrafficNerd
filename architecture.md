```
████████╗██████╗  █████╗ ███████╗███████╗██╗ ██████╗    ███╗   ██╗███████╗██████╗ ██████╗
╚══██╔══╝██╔══██╗██╔══██╗██╔════╝██╔════╝██║██╔════╝    ████╗  ██║██╔════╝██╔══██╗██╔══██╗
   ██║   ██████╔╝███████║█████╗  █████╗  ██║██║         ██╔██╗ ██║█████╗  ██████╔╝██║  ██║
   ██║   ██╔══██╗██╔══██║██╔══╝  ██╔══╝  ██║██║         ██║╚██╗██║██╔══╝  ██╔══██╗██║  ██║
   ██║   ██║  ██║██║  ██║██║     ██║     ██║╚██████╗    ██║ ╚████║███████╗██║  ██║██████╔╝
   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚═╝     ╚═╝ ╚═════╝    ╚═╝  ╚═══╝╚══════╝╚═╝  ╚═╝╚═════╝
```

> **"This runs in a TERMINAL?"**
> 900 live London JamCam feeds. Spatial maps. Thermal palettes. Ghost overlays. Situation Room mode.
> A fully-featured traffic intelligence console — entirely inside your shell.

---

## Table of Contents

1. [API & Framework Decisions](#api--framework-decisions)
2. [Complete Feature Catalog](#complete-feature-catalog)
3. [Codebase Structure](#codebase-structure)
4. [Data Flow](#data-flow)
5. [Technology Stack](#technology-stack)
6. [Key Implementation Notes](#key-implementation-notes)
7. [Development Phases](#development-phases)
8. [Rejected Alternatives](#rejected-alternatives)

---

## API & Framework Decisions

### API: TfL JamCam  ✓

**Webtris is unsuitable.** Traffic flow statistics only (vehicle counts, speeds, quality scores).
No camera image endpoints. Cannot serve this project.

**TfL JamCam API — confirmed choice:**
- Free, no authentication or API key required
- ~900 cameras across all 33 London boroughs
- `GET https://api.tfl.gov.uk/Place/Type/JamCam` — returns JSON with name, coords, availability, image URLs
- Image URL: `https://s3-eu-west-1.amazonaws.com/jamcams.tfl.gov.uk/{camera_id}.jpg` — refreshes every ~5 min

**Additional TfL endpoints (no auth, same base URL family):**

| Endpoint                              | Used For                                  |
|---------------------------------------|-------------------------------------------|
| `/Place/Type/JamCam`                  | Full camera list with coords + image URLs |
| `/Road/all/Disruption`                | Live road incidents overlay               |
| `/Line/Mode/tube/Status`              | Tube line status sidebar                  |

---

### TUI Framework: Textual  ✓

**notcurses Python bindings are broken.** PyPI package ships with empty `__init__.py`. `NameError`
on import. Python bindings cover a fraction of the C library. Fixing requires building from source —
unreasonable dependency burden.

**Textual — confirmed choice:**
- Pure Python, installs cleanly via pip
- VIM-style keybindings are a first-class concept (Binding API)
- Active development, large community, excellent docs
- Composable widget system — lists, panels, grids, overlays
- Built on Rich for text rendering; 30fps animation support

---

### Image Rendering: term-image  ✓

Auto-detects the best available protocol per terminal:

| Protocol            | Supported Terminals                             |
|---------------------|-------------------------------------------------|
| Sixel               | xterm, mlterm, foot, WezTerm, Windows Terminal  |
| Kitty graphics      | Kitty, Ghostty                                  |
| iTerm2 inline       | iTerm2, WezTerm                                 |
| Unicode block art   | Any terminal — always works, lower fidelity     |

---

## Complete Feature Catalog

### ═══ CORE MVP ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 1 | **Camera Browser** | — | Scrollable list of all ~900 JamCam feeds with name and availability |
| 2 | **Camera Viewer** | `Enter` | Full-panel view of the selected camera's current image |
| 3 | **VIM Navigation** | `j` `k` `gg` `G` | Move through lists; `q` back/quit |
| 4 | **Real-time Search** | `/` | Filters camera list by name as you type |
| 5 | **Auto-Refresh** | — | Viewer polls and redraws every 30 seconds |
| 6 | **Availability Indicator** | — | Greyed-out entries for cameras marked unavailable by TfL |
| 7 | **Manual Refresh** | `r` | Force-fetch the latest image immediately |
| 8 | **Info Panel** | — | Shows camera coordinates, ID, and last-updated timestamp |

---

### ═══ SPATIAL & NAVIGATION ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 9  | **Spatial Map** | `m` | ASCII schematic of London with all 900 cameras plotted as glyphs (`●`/`○`). Pan with arrow keys, zoom with `+`/`-`. Lat/lon projected onto terminal grid — no external tile dependency. |
| 10 | **Nearby Cameras Panel** | — | Sidebar in ViewerScreen listing N closest cameras by haversine distance with bearing label ("140m NW — Cannon St"). Arrow keys navigate; Enter jumps without returning to browser. |
| 11 | **Geofence Draw Mode** | `d` on map | Enter draw mode: arrow keys move cursor, Space drops vertex, Enter closes polygon. All cameras inside are batch-selected into a temporary group. Ray-casting hit-test — no geo library needed. |
| 12 | **Borough Quick-Jump** | `1`–`9` | Number keys jump to a predefined borough shortlist (1=City, 2=Westminster, 3=Southwark, etc.) without typing. |

---

### ═══ MULTI-VIEW SCREENS ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 13 | **Grid View** | `g` | 2×2 or 3×3 live camera grid (GridScreen). Each cell auto-refreshes independently. Tab/arrows move focus; Enter expands to ViewerScreen. Feels like a CCTV console. |
| 14 | **Split-Screen Compare** | `c` | CompareScreen: lock current camera to left pane, browser opens for second pick. Both panes refresh independently. Tab toggles focus pane. |
| 15 | **Camera Network Graph** | `n` | GraphScreen: 900 cameras as a force-directed node graph. Edges connect cameras within ~300m. Rendered in Braille Unicode for smooth curves. Nodes colored by congestion score — red clusters pulse with live traffic. |

---

### ═══ INTELLIGENCE & CONGESTION ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 16 | **Congestion Estimation** | — | Per-refresh image diff (mean absolute pixel difference) produces a congestion score. Displayed as `[▓▓▓░░] BUSY` in the status bar. Sparkline trend (`▁▂▄▆█`) over last N cycles shown in sidebar. |
| 17 | **Live Heatmap Overlay** | — | On MapScreen, each camera glyph is colored by its congestion score: blue (quiet) → yellow → red (busy). Updates every global refresh cycle. Watch the city wake up in real time. |
| 18 | **Watch Mode + Alerts** | `w` | Toggle per-camera watch mode. Background polling triggers a Textual toast notification on scene change. Optionally dispatches OS-level notifications (win10toast on Windows, notify-send on Linux). |
| 19 | **TfL Disruptions Overlay** | — | Fetches `/Road/all/Disruption` at startup. Cameras within 200m of an incident are flagged with a `!` in BrowserScreen and on MapScreen. ViewerScreen sidebar shows incident details (type, severity, start time). |
| 20 | **Ghost Mode** | `G` | If recording is active, overlays today's frame against yesterday's same-camera same-time frame. Diff panel highlights changed pixels; unchanged pixels faded. Uses `Pillow.ImageChops.difference()`. |

---

### ═══ RECORDING & PLAYBACK ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 21 | **Time-Lapse Recording** | `t` | Saves each auto-refresh JPEG to `~/.cache/trafficnerd/{camera_id}/{timestamp}.jpg`. Auto-prunes frames older than 24h; caps total disk usage. |
| 22 | **VCR Playback** | `T` | TimelapseScreen with a full control strip: `⏮ ⏪ ⏸ ▶ ⏩ ⏭  [████████░░]  08:23→09:47  ×2`. `j`/`l` step frame-by-frame. `,`/`.` halve/double speed. |
| 23 | **GIF Export** | — | From playback, export recorded frames as animated GIF via Pillow `save(append_images=...)`. A morning rush-hour timelapse at London Bridge as a shareable GIF. |
| 24 | **Screenshot Save** | `s` | Writes current camera JPEG to `~/Desktop/{camera_name}_{timestamp}.jpg`. One `httpx` call + `Path.write_bytes()`. |

---

### ═══ COOL FACTOR — "THIS RUNS IN A TERMINAL?" ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 25 | **SITUATION ROOM MODE** | `S` | *The* screenshot. Single-screen full dashboard: ASCII map of London (top-left), 2×2 camera grid (top-right), live disruption feed (bottom-left), tube/road status strip (bottom-right). Everything refreshes simultaneously. Dark background, amber Rich text. Looks like the real London Traffic Control Centre. |
| 26 | **DIRECTOR MODE** | `D` | Auto-switcher: watches all cameras in the current favourites group and cuts to whichever has the highest recent congestion score. Dwell time configurable (default 15s). Status bar: `AUTO ▶ cutting in 8s — 6 cameras in rotation`. Space freezes/resumes. Like sitting in a TV gallery during a live incident. |
| 27 | **THERMAL / NIGHT-VISION PALETTES** | `C` | Cycles color grading on Unicode block-art output: green-phosphor (night vision), amber-on-black (thermal), B&W film noir, standard greyscale. Rich Color objects on block characters — trivial to swap. The green-glow terminal output is an extraordinary differentiator. |
| 28 | **RADAR SWEEP STARTUP ANIMATION** | — | On launch before the browser is ready: a rotating radar sweep across London's terminal grid (radial gradient of block chars). As each camera's data arrives, its glyph blinks in from the sweep. Turns a loading spinner into booting a military ops terminal. Textual animation API, ~30fps. |
| 29 | **TUBE STATUS SIDEBAR** | — | Compact strip in ViewerScreen: `● Jubilee — Good Service` / `● Central — Part Suspended`. Each line's color dot matches its official TfL color. Clicking a line filters BrowserScreen to cameras near that surface route. |

---

### ═══ PERSONALISATION & CLI ═══

| # | Feature | Key | Description |
|---|---------|-----|-------------|
| 30 | **Favourites Groups** | `f` | Named groups: "Morning Commute", "South Circular", "City of London". `f` opens panel; select a group → cycle with `n`/`p` without returning to browser. Patrol route through your city. Stored in `~/.config/trafficnerd/favourites.json`. |
| 31 | **Area Filter** | — | Filter camera list by London borough or road name prefix. |
| 32 | **CLI Deep-Links** | — | `--camera "Blackfriars Bridge"` / `--near lat,lon` / `--grid "cam1,cam2,cam3,cam4"` / `--watch "My Commute" --notify`. Makes TrafficNerd scriptable — a cron job that fires watch mode every weekday morning is trivial. |
| 33 | **Offline Mode / Cache** | — | If TfL API is unreachable, serve the last-fetched camera list from local JSON cache with `⚠ Offline — cached data` banner. |
| 34 | **Camera Count Badge** | — | Browser header: `900 cameras / 23 unavailable` — updated on each full refresh. |
| 35 | **Last-Seen Timestamp** | — | `Image last changed: 3m ago` — tracks when image diff last exceeded noise threshold, not just when fetched. |

---

## Codebase Structure

```
TrafficNerd/
├── trafficnerd/
│   ├── __init__.py
│   ├── main.py                      # CLI entry point; argparse flags + launches Textual app
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── client.py                # httpx.AsyncClient — cameras, disruptions, tube status
│   │   └── models.py                # Pydantic: Camera, Disruption, TubeLineStatus
│   │
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── app.py                   # TrafficNerdApp(App) — root app, global key dispatch
│   │   ├── screens/
│   │   │   ├── __init__.py
│   │   │   ├── browser.py           # BrowserScreen: list + search + disruption flags
│   │   │   ├── viewer.py            # ViewerScreen: image + metadata + nearby + tube + congestion
│   │   │   ├── map.py               # MapScreen: ASCII London map + heatmap + geofence draw mode
│   │   │   ├── grid.py              # GridScreen: 2×2/3×3 independently-refreshing camera grid
│   │   │   ├── compare.py           # CompareScreen: two cameras side-by-side
│   │   │   ├── graph.py             # GraphScreen: Braille force-directed camera network
│   │   │   ├── situation.py         # SituationRoomScreen: full dashboard (map+grid+feed+tube)
│   │   │   └── timelapse.py         # TimelapseScreen: VCR controls + frame playback
│   │   └── widgets/
│   │       ├── __init__.py
│   │       ├── camera_list.py       # CameraList(ListView): filterable, disruption-aware entries
│   │       ├── image_panel.py       # ImagePanel(Widget): term-image + color palette swap
│   │       ├── congestion_bar.py    # CongestionBar: [▓▓▓░░] BUSY + sparkline trend
│   │       ├── nearby_panel.py      # NearbyPanel: haversine-sorted camera list with bearing
│   │       ├── tube_strip.py        # TubeStrip: colored line status dots
│   │       ├── disruption_feed.py   # DisruptionFeed: live incident list widget
│   │       ├── heatmap.py           # Heatmap: congestion-graded glyph colors on map
│   │       ├── vcr_controls.py      # VCRControls: ⏮⏪⏸▶⏩⏭ playback control strip
│   │       └── radar_sweep.py       # RadarSweep: rotating sweep startup animation
│   │
│   ├── image/
│   │   ├── __init__.py
│   │   ├── renderer.py              # Fetches image bytes; drives term-image with active palette
│   │   ├── diff.py                  # Mean absolute pixel diff → congestion score; ghost overlay
│   │   ├── recorder.py              # Time-lapse capture; cache management; GIF export
│   │   └── palette.py               # Color grading: greyscale, green-phosphor, amber, B&W noir
│   │
│   ├── geo/
│   │   ├── __init__.py
│   │   ├── haversine.py             # Distance + bearing calculations (nearby cameras, disruptions)
│   │   ├── projection.py            # Lat/lon → terminal cell coordinates for MapScreen
│   │   ├── geofence.py              # Ray-casting polygon hit-test; draw-mode cursor state machine
│   │   └── graph.py                 # Camera network graph: 300m edge threshold; Braille rendering
│   │
│   ├── state/
│   │   ├── __init__.py
│   │   ├── favourites.py            # Named groups; CRUD; ~/.config/trafficnerd/favourites.json
│   │   ├── watch.py                 # Watch mode: per-camera background polling; alert dispatch
│   │   └── congestion.py            # Per-camera diff score ring buffer; sparkline data
│   │
│   └── notify/
│       ├── __init__.py
│       └── dispatcher.py            # OS notifications: win10toast (Windows) / notify-send (Linux)
│
├── tests/
│   ├── __init__.py
│   ├── test_api_client.py           # Mocked HTTP: cameras, disruptions, tube status
│   ├── test_models.py               # Pydantic model validation
│   ├── test_renderer.py             # Image fetch/decode + palette application
│   ├── test_diff.py                 # Congestion scoring; ghost diff output
│   ├── test_haversine.py            # Distance/bearing accuracy
│   ├── test_projection.py           # Lat/lon → grid cell correctness
│   ├── test_geofence.py             # Ray-casting hit-test edge cases
│   └── test_favourites.py           # CRUD + JSON persistence round-trips
│
├── pyproject.toml
├── ARCHITECTURE.md                  # This file
└── README.md
```

---

## Data Flow

### Startup Sequence

```
Launch
  └─> main.py parses argparse flags
        └─> TrafficNerdApp.on_mount()
              └─> RadarSweep animation starts (radar_sweep.py)
              └─> Parallel async fetches (httpx.AsyncClient):
                    ├─> api/client.py: fetch_cameras()        # GET /Place/Type/JamCam
                    ├─> api/client.py: fetch_disruptions()    # GET /Road/all/Disruption
                    └─> api/client.py: fetch_tube_status()    # GET /Line/Mode/tube/Status
              └─> geo/projection.py: project all 900 lat/lons → terminal grid cells
              └─> Spatial join: flag cameras within 200m of a disruption zone (haversine)
              └─> RadarSweep completes; glyphs blink in as data loads
              └─> BrowserScreen populates CameraList widget
```

### Camera Navigation

```
User selects a camera (BrowserScreen)
  └─> BrowserScreen.push_screen(ViewerScreen(camera))
        └─> ViewerScreen.on_mount()
              ├─> image/renderer.py: fetch_image(camera.image_url)
              │     └─> httpx.AsyncClient.get(image_url) → bytes
              │           └─> palette.py: apply active color grading
              │                 └─> term-image renders → ImagePanel.update()
              ├─> geo/haversine.py: sort all cameras by distance → NearbyPanel
              ├─> state/congestion.py: load score history → CongestionBar sparkline
              └─> Disruptions within 200m → DisruptionFeed sidebar

Auto-refresh (every 30s)
  └─> ViewerScreen._refresh_timer fires
        ├─> Same fetch_image path as above
        ├─> image/diff.py: compare new frame vs previous → congestion score
        │     └─> state/congestion.py: append to ring buffer → redraw sparkline
        └─> state/watch.py: if score > threshold → notify/dispatcher.py
```

### Situation Room Mode

```
User presses S → SituationRoomScreen mounts
  ├─> Top-left:    MapScreen widget (ASCII London + heatmap overlay)
  ├─> Top-right:   GridScreen widget (2×2 camera grid, current favourites group)
  ├─> Bottom-left: DisruptionFeed widget (live incidents, scrolling)
  └─> Bottom-right: TubeStrip widget (all line statuses, colored dots)

Global refresh cycle (every 30s)
  └─> All four quadrants refresh simultaneously via independent set_interval workers
```

### Director Mode

```
User presses D → Director mode activates on current favourites group
  └─> state/congestion.py: poll latest score for each camera in group
        └─> Sort by highest score → select active camera
              └─> ViewerScreen switches to highest-congestion camera
                    └─> Status bar: "AUTO ▶ cutting in Ns — M cameras in rotation"
                          └─> set_interval(dwell_time) → repeat
  Space → freeze on current camera; Space again → resume cycle
```

### Time-Lapse & Ghost Mode

```
User presses t (record)
  └─> image/recorder.py: save JPEG bytes to ~/.cache/trafficnerd/{camera_id}/{timestamp}.jpg
        └─> Auto-prune: delete frames older than 24h; enforce disk cap

User presses T (playback) → TimelapseScreen
  └─> recorder.py: load frame list for camera_id, sorted by timestamp
        └─> VCRControls widget: render control strip
              └─> set_interval(speed) → renderer.py renders next frame
                    └─> j/l step frames; ,/. adjust speed multiplier

User activates Ghost Mode (G)
  └─> recorder.py: find frame from yesterday ±5min for same camera
        └─> image/diff.py: Pillow.ImageChops.difference(today, yesterday)
              └─> Diff panel: changed pixels highlighted, unchanged faded
```

---

## Technology Stack

| Concern               | Library                  | Version  | Notes                                                       |
|-----------------------|--------------------------|----------|-------------------------------------------------------------|
| TUI framework         | textual                  | ≥0.70    | Screens, widgets, key bindings, 30fps animation             |
| HTTP client           | httpx                    | ≥0.27    | Async; cameras, disruptions, tube status, image fetch       |
| Data modelling        | pydantic                 | ≥2.0     | Camera, Disruption, TubeLineStatus models                   |
| Image rendering       | term-image               | ≥0.7     | Auto-detects Sixel/Kitty/iTerm2/Unicode fallback            |
| Image processing      | Pillow                   | ≥10.0    | Image diff (congestion), ghost mode, GIF export             |
| OS notifications      | win10toast / notify-send | latest   | Platform-conditional; dispatched via notify/dispatcher.py   |
| Testing               | pytest + pytest-httpx    | latest   | Mocked HTTP; fixture images                                 |
| Packaging             | hatchling (pyproject)    | latest   | PEP 517 build backend                                       |

---

## Key Implementation Notes

### Async Architecture
- All I/O (API calls, image downloads) is async throughout via `httpx.AsyncClient`.
- Textual's `@work` decorator runs background tasks without blocking the UI event loop.
- `set_interval` drives auto-refresh timers per screen/widget independently.
- Startup fetches (cameras + disruptions + tube status) run as a concurrent `asyncio.gather`.

### VIM-Style Keybindings
All screens declare BINDINGS; screen-local bindings shadow app-level ones where needed:

```python
BINDINGS = [
    Binding("j",      "cursor_down",   "Down",      show=False),
    Binding("k",      "cursor_up",     "Up",        show=False),
    Binding("g,g",    "scroll_top",    "Top",       show=False),
    Binding("G",      "scroll_bottom", "Bottom",    show=False),
    Binding("slash",  "focus_search",  "Search"),
    Binding("r",      "refresh",       "Refresh"),
    Binding("q",      "pop_screen",    "Back/Quit"),
    Binding("enter",  "select",        "View"),
    Binding("m",      "map",           "Map"),
    Binding("s",      "screenshot",    "Save Image"),
    Binding("S",      "situation",     "Situation Room"),
    Binding("D",      "director",      "Director Mode"),
    Binding("t",      "record",        "Record"),
    Binding("T",      "playback",      "Playback"),
    Binding("w",      "watch",         "Watch Mode"),
    Binding("c",      "compare",       "Compare"),
    Binding("C",      "cycle_palette", "Color Mode"),
    Binding("f",      "favourites",    "Favourites"),
    Binding("g",      "grid",          "Grid View"),
    Binding("n",      "graph",         "Network Graph"),
]
```

### Image Panel & Color Palettes
`image/palette.py` defines a registry of color grading functions applied before term-image
rendering. Each palette maps luminance → Rich Color:

| Palette ID   | Effect                                      |
|--------------|---------------------------------------------|
| `greyscale`  | Standard (default)                          |
| `phosphor`   | Green-on-black, night vision aesthetic      |
| `thermal`    | Amber-on-black, heat signature look         |
| `noir`       | Pure B&W, high-contrast film aesthetic      |

`C` key cycles through palettes; applies immediately on next render.

### Congestion Scoring
`image/diff.py` uses `Pillow.ImageChops.difference()` to produce a per-pixel diff, then
computes a mean absolute difference score (0.0 → quiet, 1.0 → maximum change).

`state/congestion.py` maintains a ring buffer of the last 10 scores per camera ID,
used to render the sparkline (`▁▂▃▄▅▆▇█`). The heatmap on MapScreen reads each camera's
most recent score and maps it through a blue→yellow→red gradient.

### Geo Calculations
All spatial operations are pure Python — no GeoPandas, Shapely, or external geo libraries:

| Module                | Algorithm                                         |
|-----------------------|---------------------------------------------------|
| `geo/haversine.py`    | Haversine formula for distance + compass bearing  |
| `geo/projection.py`   | Linear lat/lon → terminal grid cell mapping       |
| `geo/geofence.py`     | Ray-casting algorithm for polygon containment     |
| `geo/graph.py`        | 300m threshold edge generation; Braille rendering |

### Radar Sweep Animation
`ui/widgets/radar_sweep.py` uses Textual's `call_later`/`set_interval` to step a rotation
angle at ~30fps. At each angle, it computes which terminal cells fall along the sweep line
and renders a radial gradient of block characters. As the API response arrives, camera glyphs
blink in from the cells they project to — no camera appears before its data is loaded.

### Error Handling
- Network errors surface as dismissable Rich-styled error banners (no crashes).
- Unavailable cameras (TfL `available: false`) shown greyed out; selecting shows
  `Camera currently unavailable` rather than fetching.
- Offline mode: on API failure, loads cached camera JSON from
  `~/.cache/trafficnerd/cameras.json` and displays `⚠ Offline — cached data` banner.

### CLI Flags (main.py / argparse)

```
trafficnerd                                       # normal interactive launch
trafficnerd --camera "Blackfriars Bridge"         # jump directly to viewer
trafficnerd --near 51.5074,-0.1278                # open with nearest camera pre-selected
trafficnerd --grid "Tower Bridge,London Bridge,Waterloo Bridge,Lambeth Bridge"
trafficnerd --watch "Morning Commute" --notify    # headless watch mode with OS alerts
trafficnerd --situation                           # launch directly into Situation Room
```

---

## Development Phases

### Phase 1 — API Verification
- [ ] Implement `api/client.py` and `api/models.py` (cameras only)
- [ ] Standalone script: call TfL API, print camera names + image URLs
- [ ] Download one image; confirm URL validity
- [ ] Verify no rate limiting under normal usage

### Phase 2 — Image Rendering Proof of Concept
- [ ] Install `term-image`; render a downloaded camera JPEG in the terminal
- [ ] Confirm Sixel/Kitty support in target terminal
- [ ] Establish correct cell-size calculation for image panel region

### Phase 3 — Core TUI (MVP)
- [ ] `BrowserScreen` with filterable `CameraList`
- [ ] `ViewerScreen` with `ImagePanel` and 30s auto-refresh
- [ ] VIM keybindings wired up across both screens
- [ ] End-to-end flow: launch → browse → view → back
- [ ] Availability indicator (greyed-out entries)
- [ ] Error banners and graceful degradation

### Phase 4 — Geo Foundation
- [ ] `geo/haversine.py` — distance + bearing (unit tested)
- [ ] `geo/projection.py` — lat/lon → terminal cell (unit tested)
- [ ] `MapScreen` with all 900 cameras plotted as glyphs; pan/zoom
- [ ] `NearbyPanel` in `ViewerScreen`
- [ ] Borough quick-jump keybindings (`1`–`9`)

### Phase 5 — Intelligence Layer
- [ ] `api/client.py` extended: disruptions + tube status fetches
- [ ] `api/models.py` extended: `Disruption`, `TubeLineStatus` models
- [ ] Disruptions spatial join (haversine); `!` flags in BrowserScreen + MapScreen
- [ ] `DisruptionFeed` sidebar in `ViewerScreen`
- [ ] `TubeStrip` widget in `ViewerScreen`
- [ ] Camera count badge + offline cache mode

### Phase 6 — Congestion & Heatmap
- [ ] `image/diff.py` — pixel diff congestion scoring
- [ ] `state/congestion.py` — per-camera ring buffer
- [ ] `CongestionBar` widget (status bar indicator + sparkline)
- [ ] Heatmap overlay on `MapScreen` (blue→yellow→red gradient)
- [ ] Last-seen timestamp tracking

### Phase 7 — Multi-View Screens
- [ ] `GridScreen` (2×2 and 3×3 independently-refreshing grid)
- [ ] `CompareScreen` (side-by-side dual-camera with Tab focus switching)
- [ ] `geo/geofence.py`; draw mode on `MapScreen` (`d` key)
- [ ] `geo/graph.py` + `GraphScreen` (Braille network graph)

### Phase 8 — Recording & Playback
- [ ] `image/recorder.py` — per-camera JPEG cache + disk management
- [ ] `TimelapseScreen` with `VCRControls` widget
- [ ] GIF export via Pillow
- [ ] Ghost Mode (`image/diff.py` extension; ghost overlay panel)
- [ ] Screenshot save (`s` key → Desktop JPEG)

### Phase 9 — Cool Factor
- [ ] `ui/widgets/radar_sweep.py` — startup animation (~30fps)
- [ ] `image/palette.py` — four color grading modes; `C` key cycles
- [ ] `SituationRoomScreen` — four-quadrant dashboard (`S` key)
- [ ] Director Mode (`D` key) — congestion-ranked auto-switcher with configurable dwell
- [ ] Watch mode + `notify/dispatcher.py` — OS-level alerts

### Phase 10 — Personalisation & CLI
- [ ] `state/favourites.py` — named groups; CRUD; JSON persistence
- [ ] Favourites panel (`f` key) with `n`/`p` patrol navigation
- [ ] `state/watch.py` — per-camera background polling integration
- [ ] `argparse` CLI flags in `main.py` (all deep-link + headless modes)
- [ ] Area filter by borough / road name

---

## Rejected Alternatives

| Option                      | Reason Rejected                                                          |
|-----------------------------|--------------------------------------------------------------------------|
| Webtris API                 | No camera image data; traffic statistics only                            |
| notcurses Python bindings   | Broken PyPI package; empty `__init__.py`; complex native build required  |
| curses (stdlib)             | No image rendering support; too low-level for this scope                 |
| urwid                       | Older, less active; no image protocol support                            |
| blessed                     | Thin wrapper over curses; same image limitations                         |
| Scraped Highways England    | Fragile; against ToS; TfL has a proper open API                          |
| External geo libraries      | GeoPandas/Shapely unnecessary overhead — all geo ops are pure Python     |
| ML congestion models        | Image diff is sufficient and zero-dependency                             |
| External map tile service   | Terminal grid IS the map; no tile API needed                             |
