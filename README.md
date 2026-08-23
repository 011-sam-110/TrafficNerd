<p align="center">
  <img src="docs/screenshots/situation-room.png" width="820" alt="TrafficNerd Situation Room: map, cameras, disruptions and tube status in the terminal">
</p>

<h1 align="center">TrafficNerd</h1>
<p align="center">London Traffic Intelligence Console — ~900 live JamCam feeds, spatial maps and congestion heatmaps, entirely in your terminal.</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/TUI-Textual-5A2CA0">
  <img src="https://img.shields.io/badge/data-TfL%20JamCam-0019A8">
  <img src="https://img.shields.io/badge/no%20API%20key-required-success">
</p>

A Textual terminal app that turns the free TfL JamCam network into a full traffic-ops console.
Browse ~900 live London cameras, plot them on an ASCII map of the city, draw a geofence to batch
cameras, watch congestion estimated live from image diffs, and run a four-pane "Situation Room"
dashboard, all rendered in the terminal with no API key and no web browser.

This is the terminal-first predecessor to [Provenance](https://github.com/011-sam-110/Provenance),
which took the same idea (open camera and disruption feeds, no API key) to a browser-based global
map. TrafficNerd stayed focused on London and the terminal; Provenance is the actively developed one.

## ✨ Features
- **~900 live cameras** — browse, search (`/`) and view every TfL JamCam with VIM-style keys; camera images render inline on iTerm2 / Kitty-class terminals (OSC 1337 / Kitty graphics) and fall back to Unicode block-art anywhere else.
- **Spatial map + heatmap** — an ASCII map of London plots all cameras by lat/lon (no tiles), each glyph colour-graded by a live congestion score.
- **Nearby + geofence** — a haversine-sorted "nearest cameras" panel with bearings, and a draw mode that ray-casts a polygon to batch-select every camera inside it.
- **Multi-view screens** — a 2×2 / 3×3 independently-refreshing camera grid, split-screen compare, and a Braille force-directed network graph of cameras within ~300 m.
- **Congestion estimation** — per-refresh mean-absolute pixel diff produces a `[▓▓▓░░] BUSY` score with a sparkline trend.
- **Watch mode + alerts** — background polling fires a Textual toast (and optional OS notification) on scene change; favourites groups let you cycle a patrol route.
- **Time-lapse + VCR playback** — records refresh frames to a local cache and plays them back with a full transport strip.
- **Situation Room** — a single-screen dashboard combining the map, a camera grid, the disruption feed and tube/road status.
- **CLI deep-links** — `--camera`, `--near LAT,LON`, `--grid`, `--situation`, `--watch GROUP --notify` make it scriptable (a weekday-morning watch cron is one line).

## 📸 Screenshots
| Spatial map of all ~900 cameras | Live camera view |
|---|---|
| ![](docs/screenshots/map.png) | ![](docs/screenshots/viewer.png) |
| *Every JamCam plotted by lat/lon; London's shape and the Thames emerge.* | *A camera rendered as block-art, with haversine-nearby cameras and a congestion readout.* |

Searchable browser over every feed (red marks unavailable cameras):

![](docs/screenshots/browser.png)

> Captured with the Unicode block-art image fallback; on an iTerm2 / Kitty terminal the camera images render at full photo fidelity.

## 🛠 Stack
Python 3.10+ · [Textual](https://textual.textualize.io/) (TUI) · httpx (async) · Pydantic · Pillow + a custom inline / block-art image renderer. Data from the public **TfL JamCam** API (`/Place/Type/JamCam`, plus road disruptions and tube status) — free, no auth.

## 🚀 Run
```bash
pip install -e .
trafficnerd
```
Or with deep-links:
```bash
trafficnerd --near 51.5074,-0.1278        # jump to the nearest camera
trafficnerd --situation                    # straight into Situation Room
trafficnerd --watch "Morning Commute" --notify
```
Best in an iTerm2 / Kitty-class terminal (Windows Terminal, WezTerm, iTerm2, Kitty) for inline camera
images; any terminal works with the Unicode block-art fallback.

## 🧠 How it works
```
trafficnerd/
├── api/      httpx client + Pydantic models (cameras, disruptions, tube status)
├── geo/      haversine · lat/lon → terminal-grid projection · geofence ray-cast · network graph
├── image/    fetch + render (inline / block-art) · pixel-diff congestion · palettes · time-lapse recorder
├── state/    favourites · watch mode · congestion history
├── notify/   OS notification dispatcher (win10toast / notify-send)
└── ui/       Textual app, screens (browser/viewer/map/grid/compare/graph/situation/timelapse) + widgets
```
The TfL camera list is fetched async, projected onto the terminal grid for the map, and each
camera's image is diffed frame-to-frame to estimate congestion. See `architecture.md` for the full
API/framework decisions and feature catalogue.

## 🗺 Roadmap
A personal project; the core console (browse, view, map, nearby, grid, congestion, situation room,
favourites, CLI deep-links) is built, with a pytest suite covering the geo maths
(haversine / projection / geofence) and models.
- [ ] Network-graph screen: finish the background layout worker (it currently errors on teardown)
- Known limitation: image fidelity depends on the terminal's graphics protocol; depends on the public TfL JamCam API staying open.
