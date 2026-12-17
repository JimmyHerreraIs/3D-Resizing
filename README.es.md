# 3D-Resizing

Convierte la foto de un producto y su altura real en un modelo 3D a tamaño real.

[English](README.md) · Español

> **Estado: en desarrollo.** Todavía no hay una versión publicada. La v0.1
> convierte la foto de un objeto redondo en una malla GLB cerrada y a escala
> real.

## El problema

Una tienda quiere que sus clientes vean un florero o una botella sobre su
propia mesa antes de comprar. Un modelo 3D hecho a mano es caro, y los modelos
generativos inventan la forma y el tamaño. Un objeto redondo se puede medir:
su contorno en una foto y una medida real describen la forma completa.

## Inicio rápido

Necesitas Python 3.11+, Node.js 18+ y Git.

```bash
git clone https://github.com/JimmyHerreraIs/3D-Resizing.git
cd 3D-Resizing
npm ci --ignore-scripts
pip install -e ".[photo]"
resizing3d florero.jpg --height 300
```

Esto genera `florero.glb` a tamaño real. El extra de fotos es pesado (unos
500 MB) y la primera vez descarga el modelo que quita el fondo. Esa primera
ejecución puede tardar varios minutos. Tus fotos no salen de tu computadora.

**Para un buen resultado:** un objeto igual por todos lados, fondo liso que
contraste, luz suave sin sombras duras, y la cámara a la altura de la mitad del
objeto, de lejos y con zoom.

**Límites actuales:** solo objetos redondos, sin color ni relieve, y la parte
de arriba queda cerrada.

## Hoja de ruta

| Versión | Meta |
|---|---|
| v0.1 | De foto y altura a un GLB a tamaño real de un objeto redondo |
| v0.2 | Demo web con realidad aumentada |
| v0.3 | Cajas y etiquetas |
| v0.4 | Relieve descrito por un modelo de visión |
| v0.5 | Objetos libres con un modelo generativo |

## Créditos

El fondo lo quita [LayerKit](https://github.com/JimmyHerreraIs/layerkit).
Los sólidos los construye [Sculta](https://github.com/wrong-nebula/sculta)
(GPL-3.0), que corre como programa aparte.

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Para reportar un problema de seguridad,
lee [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE)
