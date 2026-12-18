# Third-party notices

This project is MIT licensed (see [LICENSE](LICENSE)). It includes, or installs, the
following work by others. The tool never uploads your photos: everything runs on your
computer.

## Included in this repository

| Work | Where | Licence |
|---|---|---|
| [`<model-viewer>`](https://modelviewer.dev/) 4.4.0, by Google | `src/resizing3d/web/model-viewer.min.js`, unchanged, with its [licence](src/resizing3d/web/LICENSE) | Apache-2.0 |
| [Lit](https://lit.dev/), bundled inside `<model-viewer>` | same file | BSD-3-Clause |
| [three.js](https://threejs.org/), bundled inside `<model-viewer>` | same file | MIT |
| [U²-Net-p](https://github.com/xuebinqin/U-2-Net) model, by Xuebin Qin et al. | `src/resizing3d/models/u2netp.onnx`, with its [notes and licence](src/resizing3d/models/) | Apache-2.0 |

The copyright notices of the bundled libraries are kept inside `model-viewer.min.js`.

## Installed with the tool (not copied here)

| Work | Licence |
|---|---|
| [NumPy](https://numpy.org/) | BSD-3-Clause |
| [ONNX Runtime](https://onnxruntime.ai/) | MIT |
| [Pillow](https://python-pillow.org/) | HPND |
| [LayerKit](https://github.com/JimmyHerreraIs/layerkit) | MIT |
