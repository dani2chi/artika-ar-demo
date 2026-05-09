# Artika AR Preview — Demo

One-piece proof-of-concept: customer on a phone taps **View in Your Room** and sees a framed Artika piece anchored on their wall at real-world scale. No app install.

## Files

```
index.html                       # The demo page (model-viewer)
assets/sample.glb                # 3D asset for Android / WebXR  (you generate)
assets/sample.usdz               # 3D asset for iOS AR Quick Look (you generate)
pipeline/generate_framed_art.py  # Blender script: image + dimensions -> GLB
pipeline/glb_to_usdz.sh          # GLB -> USDZ (uses Apple tools if available)
```

## Quickstart — show Nancy on her phone

### 1. Generate the GLB

Install Blender 4.x (free, https://www.blender.org/download/), then:

```bash
blender -b -P pipeline/generate_framed_art.py -- \
  --image=/path/to/an-artika-piece.jpg \
  --width=60 --height=80 \
  --frame_width=4 --frame_depth=3 \
  --frame_color=#2a1c10 \
  --output=assets/sample.glb
```

`--width` and `--height` are the **printed artwork** size in cm. The frame is added around it.

### 2. Generate the USDZ (iOS)

```bash
./pipeline/glb_to_usdz.sh assets/sample.glb assets/sample.usdz
```

The script tries Apple's `usdzconvert`, then `xcrun reality convert`, then `gltf2usd`. macOS is easiest. If you only have a Mac for this conversion step, that's fine — generate USDZs in a build job and ship them to your CDN.

### 3. Serve the page

The page must be served over HTTPS (or `localhost`) for AR to work. Quickest way:

```bash
cd /Users/collins/artika-ar-demo
python3 -m http.server 8000
# then on your phone, on the same Wi-Fi:
#   http://<your-mac-lan-ip>:8000
# (LAN http works for Android Scene Viewer; iOS Quick Look requires HTTPS — use ngrok)
```

For iPhone testing, expose with HTTPS via ngrok:

```bash
ngrok http 8000
# open the https://...ngrok-free.app URL on your iPhone, tap "View in Your Room"
```

## What you get

- **iOS** → AR Quick Look opens, drag to place on wall, real scale, share-sheet built in
- **Android** → Google Scene Viewer opens via ARCore, tap on wall to place
- **Desktop** → 3D rotate-and-zoom preview (fallback)

## Production pipeline (after the demo lands)

This demo is the visual layer. The production pipeline that scales to every Artika SKU is:

1. New artwork is finalised (image + size + frame style chosen) in Artika's existing flow.
2. Hook fires: run `generate_framed_art.py` with that image + dims → GLB.
3. Run `glb_to_usdz.sh` → USDZ.
4. Upload both to your CDN under a stable key (e.g. `cdn.artika.ai/ar/<sku>.glb`).
5. Product page renders `<model-viewer src="…/<sku>.glb" ios-src="…/<sku>.usdz" …>` with the SKU's metadata.

The Blender step takes ~10–30 seconds per piece on a small VM. For 5–10 frame styles the meshes are reused — only the artwork texture changes.

## Notes on AR behaviour

- **Wall vs floor on iOS:** AR Quick Look starts in floor-detection mode. The user drags the frame upward onto the wall — Apple's UX, not configurable. Industry-standard for art previews.
- **Real-world scale is locked** (`ar-scale="fixed"`) — the customer cannot accidentally resize the piece. They see exactly what they're buying.
- **Lighting** uses model-viewer's neutral environment so frame and artwork colour don't shift weirdly.
