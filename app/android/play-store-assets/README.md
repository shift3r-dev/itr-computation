# Google Play assets

- `icon-512.png`: 512 x 512 high-resolution store icon.
- `feature-graphic-1024x500.png`: 1024 x 500 Play feature graphic.
- `store-listing-en-US.md`: English listing copy, declarations and screenshot plan.

The Android project includes legacy, round, adaptive, and monochrome launcher icon variants generated from the same artwork.

The build output at `app/build/outputs/bundle/release/app-release.aab` is intentionally unsigned. Sign a release bundle with the publisher's private upload key before uploading it to Play Console.

Capture at least four real 1080 x 1920 phone screenshots from a release-like
build using synthetic ITR data. Never show a real PAN, address, income or bank
account in store artwork.
