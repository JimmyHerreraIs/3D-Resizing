# 3D-Resizing

Convierte la foto de un producto y su altura real en un modelo 3D a tamaño real.

[English](README.md) · Español

> **Estado: v0.3.0.** Una herramienta local: un comando para instalar, un selector
> de archivos, el modelo en GLB, OBJ, STL y 3MF más el contorno plano en SVG y DXF,
> todo a tamaño real, y una página local para verlo. Mira los [límites conocidos](CHANGELOG.md).

![El visor: la foto de una botella de agua a la izquierda y su modelo 3D a tamaño real a la derecha](docs/images/viewer.png)

El visor local: tu foto junto al modelo, que puedes girar y acercar. Los textos siguen
el idioma de tu navegador.

## El problema

Una tienda quiere que sus clientes vean un florero o una botella sobre su
propia mesa antes de comprar. Un modelo 3D hecho a mano es caro, y los modelos
generativos inventan la forma y el tamaño. Un objeto redondo se puede medir:
su contorno en una foto y una medida real describen la forma completa.

## Inicio rápido

Necesitas Python 3.11+ y Git. Un solo comando instala la herramienta, con su
modelo que quita el fondo, y te da `resizing3d`:

```bash
pipx install git+https://github.com/JimmyHerreraIs/3D-Resizing
resizing3d florero.jpg --height 300
```

¿Sin `pipx`? Usa `pip install git+https://github.com/JimmyHerreraIs/3D-Resizing`,
mejor dentro de un entorno virtual.

O ejecuta solo `resizing3d`: una ventana te pide la foto, la terminal te pide la
altura (en milímetros: 30 cm es 300) y el modelo se guarda junto a la foto. Tus
fotos no salen de tu computadora.

## Comandos

| Comando | Qué hace |
|---|---|
| `resizing3d foto.jpg --height 300` | Crea el modelo en una carpeta con el nombre de la foto |
| `resizing3d` | Lo mismo, pero eliges la foto en una ventana y escribes la altura |
| `--hollow 2.5` | Un recipiente: paredes de 2,5 mm, fondo y la boca abierta (botella, florero, vaso). Sin esto el modelo es macizo |
| `-o carpeta` | Elige la carpeta para los archivos |
| `--view` | Abre el modelo en tu navegador al terminar (si no, te pregunta) |
| `resizing3d view carpeta` | Mira un modelo terminado en tu navegador |
| `resizing3d last` | Vuelve a ver el último modelo, sin escribir su carpeta |

## Qué obtienes

La herramienta escribe una carpeta (`florero/`) con el mismo modelo en varios
formatos. Todos están a tamaño real.

| Archivo | Unidades | Para qué sirve | Dónde se puede usar |
|---|---|---|---|
| `florero.glb` | metros | La web y la realidad aumentada | Páginas web y tiendas (`<model-viewer>`, Three.js, medios 3D de Shopify), realidad aumentada en Android (Google Scene Viewer), Blender, Godot |
| `florero.obj` + `florero.mtl` | metros | Editar la forma y el color | Blender, MeshLab, Maya, 3ds Max, Cinema 4D, ZBrush |
| `florero.stl` | milímetros, de pie | Imprimir en 3D | Laminadores como PrusaSlicer, Cura, Bambu Studio y OrcaSlicer. No lleva color |
| `florero.3mf` | milímetros, de pie | Imprimir en 3D, mejor que el STL: dice su unidad y conserva el color de la foto | PrusaSlicer, Cura, Bambu Studio, OrcaSlicer, 3D Builder de Windows |
| `florero.svg` | milímetros, plano | El contorno visto de frente a tamaño real (un modelo hueco da su corte, con la pared) | Inkscape, Illustrator, LightBurn (corte láser), cualquier navegador |
| `florero.dxf` | milímetros, plano | El mismo contorno para CAD y CNC | AutoCAD, LibreCAD, Fusion, LightBurn |
| `florero-photo.*` | | Una copia de tu foto, que se muestra junto al modelo | El visor |
| `model.json` | | El contorno medido en números (nunca la foto), para cambiar la altura después | El botón **Volver a generar** del visor |

El contorno plano tiene el eje del objeto en x = 0 y la base en y = 0. Sirve para
corte láser, CNC, plantillas, diseño de empaques y como primer boceto en CAD.

Las listas nombran programas que leen estos formatos. Los archivos se comprobaron
con el validador de glTF de Khronos (GLB), con el lector oficial `lib3mf` (3MF), con `ezdxf` (DXF) y
`svgelements` (SVG), y con `trimesh` (los 3D); todavía no se abrieron a mano en cada programa. La realidad aumentada en iPhone necesita USDZ, que llegará con la
demo web.

## Míralo en tu navegador

Cuando el modelo está listo, la herramienta pregunta si quieres verlo ahora (Enter
es que sí). Después, `resizing3d view florero` abre una página con la foto y el
modelo lado a lado, para girar y acercar. La página solo se sirve en tu computadora
(`127.0.0.1`) y funciona sin internet. Ctrl+C la detiene.

¿Lo detuviste y quieres volver a verlo? `resizing3d last` abre el último modelo que
hiciste o miraste, con su última altura, sin escribir la carpeta y sin convertir la
foto otra vez. La herramienta recuerda solo esa ruta, en un archivo pequeño de tu
carpeta de ajustes (`%LOCALAPPDATA%\resizing3d` en Windows); no se envía a ningún
lado. Abrir un modelo solo lo muestra: no cambia nada.

## Cambiar la altura

¿Escribiste mal la altura? Bajo la foto, la página muestra la altura actual. Escribe
una nueva, elige mm, cm, m o in y pulsa **Volver a generar**: todos los archivos
se construyen de nuevo con esa altura, sin elegir otra vez la foto. Esto **reemplaza**
los archivos: la altura anterior no se conserva, así que copia la carpeta antes si
quieres tener las dos. Un modelo hueco conserva el grosor de sus paredes en
milímetros: un objeto más alto es más alto, no más grueso. Las carpetas hechas antes
de esta función se abren sin esa caja.

## Para un buen resultado

Un objeto igual por todos lados, fondo liso que contraste y sin marcos ni bordes,
luz suave sin sombras duras, y la cámara a la altura de la mitad del objeto, de lejos
y con zoom.

**Límites actuales:** solo objetos redondos, un solo color liso (el color mediano de
la foto, sin etiquetas ni estampados), sin relieve, y la parte de arriba queda
cerrada salvo que uses `--hollow`. Una foto de frente no muestra la profundidad, así
que un objeto plano o con hueco (un florero en forma de aro, por ejemplo) sale como
uno redondo y macizo.

## Hoja de ruta

| Versión | Meta |
|---|---|
| v0.1 (hecho) | De foto y altura a un GLB a tamaño real de un objeto redondo |
| v0.2 (hecho) | Herramienta local: instalación en un comando, selector de archivo, GLB, OBJ y STL, visor local |
| v0.3 (hecho) | Más salidas: 3MF para imprimir en 3D, contorno en SVG y DXF |
| v0.4 | Cajas y etiquetas de producto, y relieve descrito por un modelo de visión |
| v0.5 | Objetos libres con un modelo generativo |
| Más adelante | Demo web con realidad aumentada (necesita USDZ para iPhone) |

## Créditos

El fondo lo quita [LayerKit](https://github.com/JimmyHerreraIs/layerkit).
Modelo que quita el fondo: [U²-Net-p](src/resizing3d/models/), de Xuebin Qin y otros
(Apache-2.0). Todas las licencias: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Para reportar un problema de seguridad,
lee [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE), Copyright (c) 2026 Jimmy Herrera. Cualquiera puede usarlo, modificarlo y
venderlo, siempre que conserve el aviso de copyright y el texto de la licencia. El
software se ofrece "tal cual", sin garantía de ningún tipo: el autor no responde por
reclamos ni daños que resulten de usarlo. Las licencias de las partes de terceros están
en [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
