# Kadbel Instagram media

Public images used by Buffer for the @get.kadbel Instagram posts.

- `weekN/` : the JPG images for each week (1080 x 1350).
- `tools/make.py posts.json OUTDIR` : makes the PNG images in the Kadbel style (black, orange, logo). Needs Python with playwright and Chromium.
- `tools/week1.json` : example input.
- `log.md` : what was posted each week and how it did.
- `tools/reel/make_reel.py CONFIG.json OUT.mp4` : makes an animated 12.5 s Reel (word-slam hook, phone with real Kadbel screens, zooms, taps, colour-flash cuts, end card, beat). Config keys are documented at the top of the script; `tools/reel/example-waste.json` is an example. Screens of the real app (sample cafe data) are in `tools/reel/screens/`.
