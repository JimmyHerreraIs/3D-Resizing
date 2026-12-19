# 3D-Resizing

Turn a product photo and its real height into a true-to-size 3D model.

English · [Español](README.es.md)

> **Status: v0.3.0.** A local tool: one command to install, a file picker, the
> model as GLB, OBJ, STL and 3MF plus the flat outline as SVG and DXF, all at real
> size, and a local page to look at it. See the
> [known limits](CHANGELOG.md).

![The viewer: the photo of a water bottle on the left and its true-to-size 3D model on the right](docs/images/viewer.png)

The local viewer: your photo next to the model, which you can rotate and zoom. The
labels follow the language of your browser.

## The problem

A shop wants customers to see a vase or a bottle on their own table before
buying. Hand-made 3D models are expensive, and generative models invent the
shape and the size. Round objects can simply be measured: the outline in a
photo plus one real dimension describes the whole shape.

## Quick start

You need Python 3.11+ and Git. One command installs the tool, with its background
model, and gives you `resizing3d`:

```bash
pipx install git+https://github.com/JimmyHerreraIs/3D-Resizing
resizing3d vase.jpg --height 300
```

No `pipx`? Use `pip install git+https://github.com/JimmyHerreraIs/3D-Resizing`,
better inside a virtual environment.

Or run `resizing3d` alone: a window asks for the photo, the terminal asks for the
height (in millimetres: 30 cm is 300), and the model is saved next to the photo.
Your photos stay on your computer.

## Commands

| Command | What it does |
|---|---|
| `resizing3d photo.jpg --height 300` | Makes the model in a folder named after the photo |
| `resizing3d` | Same, but you pick the photo in a window and type the height |
| `--hollow 2.5` | A container: walls 2.5 mm thick, a floor and an open mouth (bottle, vase, cup). Without it the model is solid |
| `-o folder` | Choose the folder for the files |
| `--view` | Open the model in your browser when it is ready (otherwise it asks) |
| `resizing3d view folder` | Look at a finished model in your browser |
| `resizing3d last` | Look again at the last model, without typing its folder |

## What you get

The tool writes a folder (`vase/`) with the same model in several formats. All of
them are at real size.

| File | Units | What it is for | Where you can use it |
|---|---|---|---|
| `vase.glb` | metres | The web and augmented reality | Web pages and shops (`<model-viewer>`, Three.js, Shopify 3D media), augmented reality on Android (Google Scene Viewer), Blender, Godot |
| `vase.obj` + `vase.mtl` | metres | Editing the shape and the colour | Blender, MeshLab, Maya, 3ds Max, Cinema 4D, ZBrush |
| `vase.stl` | millimetres, standing up | 3D printing | Slicers such as PrusaSlicer, Cura, Bambu Studio and OrcaSlicer. It has no colour |
| `vase.3mf` | millimetres, standing up | 3D printing, better than STL: it says its unit and keeps the colour of the photo | PrusaSlicer, Cura, Bambu Studio, OrcaSlicer, Windows 3D Builder |
| `vase.svg` | millimetres, flat | The outline seen from the front at real size (a hollow model gives its cross section, with the wall) | Inkscape, Illustrator, LightBurn (laser cutting), any browser |
| `vase.dxf` | millimetres, flat | The same outline for CAD and CNC | AutoCAD, LibreCAD, Fusion, LightBurn |
| `vase-photo.*` | | A copy of your photo, shown next to the model | The viewer |
| `model.json` | | The measured outline in numbers (never the photo), to change the height later | The viewer's **Regenerate** button |

The flat outline has the axis of the object at x = 0 and the base on y = 0. It is
useful for laser cutting, CNC, templates, packaging design and as a first sketch in CAD.

The lists name programs that read these formats. The files are checked with the
Khronos glTF validator (GLB), with the official `lib3mf` reader (3MF), with `ezdxf` (DXF) and
`svgelements` (SVG), and with `trimesh` (the 3D ones); they have not been opened by hand in each program yet. Augmented reality on iPhone needs USDZ, which comes with the web demo.

## Look at it in your browser

When the model is ready the tool asks if you want to see it now (Enter means yes).
Later, `resizing3d view vase` opens a page with the photo and the model side by
side, to rotate and zoom. The page is served only on your computer (`127.0.0.1`) and
works offline. Press Ctrl+C to stop it.

Stopped it and want to see the model again? `resizing3d last` opens the last model
that was made or shown, with its last height, without the folder name and without
converting the photo again. The tool remembers only that one path, in a small file
in your own settings folder (`%LOCALAPPDATA%\resizing3d` on Windows); nothing is
sent anywhere. Opening a model only shows it: nothing is changed.

## Change the height

Typed the wrong height? Under the photo, the page shows the current height. Write a
new one, choose mm, cm, m or in, and press **Regenerate**: all the files are
built again at that height, without choosing the photo again. This **replaces** the
files: the previous height is not kept, so copy the folder first if you want both. A
hollow model keeps its wall thickness in millimetres, so a taller object is taller,
not thicker. Folders made before this feature open without the edit box.

## For a good result

An object that is the same all around, a plain contrasting background without frames
or borders, soft light without hard shadows, the camera level with the middle of the
object and far away using zoom.

**Current limits:** round objects only, one flat colour (the median colour of the
photo, no labels or prints), no relief, and the top is closed unless you use
`--hollow`. One front photo cannot show depth, so a flat or pierced object (a ring
shaped vase, for example) comes out as a solid round one.

## Roadmap

| Version | Goal |
|---|---|
| v0.1 (done) | Photo and height to a true-to-size GLB of a round object |
| v0.2 (done) | Local tool: one-command install, file picker, GLB, OBJ and STL, local viewer |
| v0.3 (done) | More outputs: 3MF for 3D printing, SVG and DXF outline |
| v0.4 | Boxes and product labels, and surface relief described by a vision model |
| v0.5 | Free-form objects through a generative model |
| Later | Web demo with augmented reality (needs USDZ for iPhone) |

## Credits

Background removal by [LayerKit](https://github.com/JimmyHerreraIs/layerkit).
Background model: [U²-Net-p](src/resizing3d/models/) by Xuebin Qin et al.
(Apache-2.0). All licences: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, see
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE), Copyright (c) 2026 Jimmy Herrera. Anyone may use, change and sell it,
as long as the copyright notice and the license text are kept. The software is
provided "as is", without warranty of any kind: the author is not liable for any
claim or damage that comes from using it. The licenses of the third-party parts are
in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
