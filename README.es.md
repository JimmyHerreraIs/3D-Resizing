# 3D-Resizing

Convierte la foto de un producto y su altura real en un modelo 3D a tamaño real.

[English](README.md) · Español

> **Estado: v0.1.0.** La foto de un objeto redondo y su altura real se
> convierten en una malla GLB a escala real. Mira los
> [límites conocidos](CHANGELOG.md).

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
altura y el modelo se guarda junto a la foto.

Esto genera una carpeta `florero/` a tamaño real y muestra cada paso mientras
trabaja:

| Archivo | Sirve para |
|---|---|
| `florero.glb` | la web y la realidad aumentada (metros) |
| `florero.obj` (y `florero.mtl`) | editar en Blender u otros programas (metros) |
| `florero.stl` | imprimir en 3D (milímetros, de pie) |

La carpeta también guarda una copia de tu foto. Usa `-o carpeta` para elegir la
carpeta.

Cuando el modelo está listo, la herramienta pregunta si quieres verlo ahora (Enter
es que sí; `--view` evita la pregunta). Para verlo después, ejecuta
`resizing3d view florero`: abre en tu navegador una
página con la foto y el modelo lado a lado, para girar y acercar. La página solo se
sirve en tu computadora (`127.0.0.1`) y funciona sin internet. Ctrl+C la detiene.

¿Lo detuviste con Ctrl+C y quieres volver a verlo? `resizing3d last` abre el último
modelo que hiciste o miraste, con su última altura, sin escribir la carpeta ni
convertir la foto otra vez. La herramienta recuerda solo esa ruta, en un archivo
pequeño de tu carpeta de ajustes (`%LOCALAPPDATA%\resizing3d` en Windows); no se
envía a ningún lado.

¿Escribiste mal la altura? Bajo la foto, la página muestra la altura actual. Escribe
una nueva, elige mm, cm, m o in y pulsa **Volver a generar**: el GLB, el OBJ y el STL
se construyen de nuevo con esa altura, sin elegir otra vez la foto. Un modelo hueco
conserva el grosor de sus paredes en milímetros: un objeto más alto es más alto, no
más grueso. Funciona porque cada carpeta guarda `model.json`, el contorno medido en
números (nunca la foto); las carpetas hechas antes de esto se abren sin esa caja.
El modelo que quita el fondo viene incluido y tus fotos no salen de tu
computadora.

Para una botella, un florero o un vaso, agrega `--hollow 2.5` y tendrá paredes
de 2,5 mm, fondo y la boca abierta. Sin esa opción el modelo es macizo.

**Para un buen resultado:** un objeto igual por todos lados, fondo liso que
contraste y sin marcos ni bordes, luz suave sin sombras duras, y la cámara a la altura de la mitad del
objeto, de lejos y con zoom.

**Límites actuales:** solo objetos redondos, un solo color liso (el color
mediano de la foto, sin etiquetas ni estampados), sin relieve, y la parte de
arriba queda cerrada salvo que uses `--hollow`. Una foto de frente no muestra la profundidad, así que
un objeto plano o con hueco (un florero en forma de aro, por ejemplo) sale como
uno redondo y macizo.

## Hoja de ruta

| Versión | Meta |
|---|---|
| v0.1 (hecho) | De foto y altura a un GLB a tamaño real de un objeto redondo |
| v0.2 | Herramienta local: instalación en un comando, selector de archivo, GLB, OBJ y STL, visor local |
| v0.3 | Cajas y etiquetas |
| v0.4 | Relieve descrito por un modelo de visión |
| v0.5 | Objetos libres con un modelo generativo |
| Más adelante | Demo web con realidad aumentada |

## Créditos

El fondo lo quita [LayerKit](https://github.com/JimmyHerreraIs/layerkit).
Modelo que quita el fondo:
[U²-Net-p](src/resizing3d/models/), de Xuebin Qin y otros (Apache-2.0). Todas las licencias:
[THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

## Contribuir

Lee [CONTRIBUTING.md](CONTRIBUTING.md). Para reportar un problema de seguridad,
lee [SECURITY.md](SECURITY.md).

## Licencia

[MIT](LICENSE)
