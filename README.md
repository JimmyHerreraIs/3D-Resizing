# 3D-Resizing

Turn a product photo and its real height into a true-to-size 3D model.

English · [Español](README.es.md)

> **Status: v0.1.0.** One photo of a round object and its real height become a
> GLB mesh at real scale. See the [known limits](CHANGELOG.md).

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
height, and the model is saved next to the photo.

This writes a folder `vase/` at real size and prints each step while it works:

| File | For |
|---|---|
| `vase.glb` | the web and augmented reality (metres) |
| `vase.obj` (and `vase.mtl`) | editing in Blender or other programs (metres) |
| `vase.stl` | 3D printing (millimetres, standing up) |

The folder also keeps a copy of your photo. Use `-o folder` to choose the folder.

When the model is ready the tool asks if you want to see it now (Enter means yes;
`--view` skips the question). To look at it later, run `resizing3d view vase`: it opens a page in your browser
with the photo and the model side by side, to rotate and zoom. The page is served
only on your computer (`127.0.0.1`) and works offline. Press Ctrl+C to stop it.

Stopped it with Ctrl+C and want to see the model again? `resizing3d last` opens the
last model that was made or shown, with its last height, without the folder name or
converting the photo again. The tool remembers only that one path, in a small file in
your own settings folder (`%LOCALAPPDATA%\resizing3d` on Windows); nothing is sent
anywhere.

Typed the wrong height? Under the photo, the page shows the current height. Write
a new one, choose mm, cm, m or in, and press **Regenerate**: the GLB, OBJ and STL
are built again at that height, without choosing the photo again. A hollow model
keeps its wall thickness in millimetres, so a taller object is taller, not thicker.
This works because each folder keeps `model.json`, the measured outline in numbers
(never the photo); folders made before this feature open without the edit box. The
background model is included, and your photos stay on your computer.

For a bottle, a vase or a cup, add `--hollow 2.5` to get walls 2.5 mm thick, a
floor and an open mouth. Without it the model is solid.

**For a good result:** an object that is the same all around, a plain
contrasting background without frames or borders, soft light without hard shadows, the camera level with
the middle of the object and far away using zoom.

**Current limits:** round objects only, one flat colour (the median colour of
the photo, no labels or prints), no relief, and the top is closed unless you use `--hollow`. One front photo cannot show depth, so a flat or pierced object (a ring
shaped vase, for example) comes out as a solid round one.

## Roadmap

| Version | Goal |
|---|---|
| v0.1 (done) | Photo and height to a true-to-size GLB of a round object |
| v0.2 | Local tool: one-command install, file picker, GLB, OBJ and STL, local viewer |
| v0.3 | Boxes and product labels |
| v0.4 | Surface relief described by a vision model |
| v0.5 | Free-form objects through a generative model |
| Later | Web demo with augmented reality |

## Credits

Background removal by [LayerKit](https://github.com/JimmyHerreraIs/layerkit).
Background model: [U²-Net-p](src/resizing3d/models/)
by Xuebin Qin et al. (Apache-2.0). All licences:
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, see
[SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
