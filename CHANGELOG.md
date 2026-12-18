# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Radius profile measurement of round objects.
- True-to-size GLB export with Sculta.
- `resizing3d` command: one photo and a height into a GLB, using LayerKit.
- A progress message before each step.
- The model is painted with the median colour of the photo.
- Loose fragments around the product are ignored when measuring it.
- `--hollow` option: walls, floor and an open mouth for containers.
- Background removal runs U²-Net-p directly with ONNX Runtime, so the first run
  no longer spends minutes preparing unused libraries.
