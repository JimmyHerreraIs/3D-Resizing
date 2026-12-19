# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.0] - 2026-12-19

More output formats: 3MF for 3D printing and the flat outline as SVG and DXF.

### Added

- The package says who wrote it and under which license: author, MIT license and
  project links in its metadata, with the `LICENSE` and the third-party notices inside
  the installed package. The READMEs state the copyright and that the software is
  provided without warranty.
- Each model folder now also has a 3MF file, the modern format for 3D printing: it
  says its unit (millimetres) and keeps the colour of the photo, so a slicer gets the
  real size and the colour without guessing. It stands on the bed like the STL, and is
  rebuilt when the height changes. It is checked with the official `lib3mf` reader and
  `trimesh`: a closed, oriented mesh with the same volume as the STL.

- Each model folder now also has the flat outline of the object at real size as
  `.svg` and `.dxf`, in millimetres: the front view, both sides, with the axis at x = 0
  and the base on y = 0. A hollow model gives its cross section, with the wall and the
  floor. They are plain text written with the standard library, for laser cutting, CNC,
  templates and CAD, and are rebuilt when the height changes. They are checked with
  `ezdxf` (DXF, no audit errors, unit millimetres) and `svgelements` (SVG), which agree
  with the STL on the size.

## [0.2.0] - 2026-12-18

A local tool: one command to install, a file picker, the model in a folder as GLB,
OBJ and STL, and a local page to look at it and change its height.

### Added

- `resizing3d` with no photo opens the file picker of the system, and with no
  `--height` it asks for the height in the terminal (a comma works as a decimal
  point). A picked photo gets its model saved next to it.
- Each run writes a folder with the model as GLB, OBJ (with its material) and STL,
  all at real size, a copy of the photo and `model.json` (the measured outline in
  numbers). The STL stands up (Z vertical) in millimetres so a slicer prints it as
  it is; GLB and OBJ are in metres.
- `resizing3d view FOLDER` opens a page in the browser with the photo and the model
  side by side, to rotate and zoom. It is served only on `127.0.0.1`, works offline
  (the viewer library is bundled) and only serves the files of the model folder. A
  folder name with spaces typed without quotes works.
- When the model is ready the tool asks "Look at it in your browser now? [Y/n]" and
  opens the viewer on yes. `--view` opens it without asking. Nothing is asked when no
  person is at the keyboard.
- The viewer page shows the current height and lets you change it: a new value, a
  unit (mm, cm, m, in) and a **Regenerate** button, enabled only when the value
  differs. The GLB, OBJ and STL are rebuilt from the saved outline. A hollow model
  keeps its wall thickness in millimetres. Only the page served by the viewer can
  ask for this: the request needs a secret token, the page's own origin and a JSON
  body.
- `resizing3d last` shows again the last model that was made or shown, without its
  folder name and without converting the photo again. Only that one path is
  remembered, in a small file in the user's own settings folder.
- `THIRD-PARTY-NOTICES.md` lists the licences of everything included or installed.
- CI builds the package, installs it in a clean environment and converts a drawn
  bottle of known size through the installed command.

### Changed

- The model is now built and written by the project itself, so Node.js and the
  Sculta program are no longer needed. Sizes and triangle counts match v0.1.0 and
  the files pass the Khronos glTF validator without errors or warnings.
- One command installs the tool with everything it needs, including the background
  model: `pipx install git+https://github.com/JimmyHerreraIs/3D-Resizing`. The
  `photo` extra is gone because its libraries are now normal dependencies.
- `-o` now names the model folder instead of a GLB file.
- The colour of the photo is stored in linear light, as glTF expects.
- `resizing3d view` says a folder does not exist instead of "not a folder".

### Fixed

- The viewer now reads the body of a request before refusing it. Before, on Windows,
  the connection could be reset and the page would not see the reason for the refusal.

### Removed

- The dependency on Sculta (GPL-3.0), `package.json` and the Node.js steps in CI.

### Known limits

- Round objects only. A flat or pierced object (a ring shaped vase) comes out as a
  solid round one, because a single front photo cannot show depth.
- One flat colour: no labels, prints or transparency.
- Parts that are not round, like the wire clasp of a swing top bottle, are merged into
  the outline. A frame or border touching the product enters the outline.
- The inner wall of `--hollow` is the outer one moved sideways, so it is thinner on
  steep slopes.
- Changing the height replaces the files; the previous height is not kept.
- The error messages the viewer sends to its page are in English, also on the Spanish
  page.
- Sizes were checked on a drawn bottle with known dimensions (error under 1%), not
  yet against a ruler on a real object.
- Tested on Windows, and the install check also runs on Linux in CI. Not tested on
  macOS. The files were checked with the Khronos glTF validator and `trimesh`, not
  opened by hand in Blender or a slicer.

## [0.1.0] - 2026-12-17

First release: one photo of a round object and its real height become a
true-to-size GLB.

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

### Known limits

- Round objects only. A flat or pierced object (a ring shaped vase) comes out as a
  solid round one, because a single front photo cannot show depth.
- One flat colour: no labels, prints or transparency.
- Parts that are not round, like the wire clasp of a swing top bottle, are
  merged into the outline.
- A frame or border touching the product enters the outline.
- The inner wall of `--hollow` is the outer one moved sideways, so it is thinner
  on steep slopes.
- Sizes were checked on a drawn bottle with known dimensions (error under 1%),
  not yet against a ruler on a real object.

[Unreleased]: https://github.com/JimmyHerreraIs/3D-Resizing/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/JimmyHerreraIs/3D-Resizing/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/JimmyHerreraIs/3D-Resizing/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/JimmyHerreraIs/3D-Resizing/releases/tag/v0.1.0
