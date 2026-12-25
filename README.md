# Crea tu skin 3D

Manda una foto tuya a Claude y recibe tu propio muñeco 3D: fotos para tus redes, un visor para girarlo y animarlo, el modelo con seis gestos y una figura lista para imprimir.

*English: a Claude skill that turns a selfie into a stylized 3D character, with images, an interactive viewer, a rigged GLB and a printable STL. Ask in any language.*

![Seis personas inventadas hechas con la skill](imagenes/portada.jpg)

## Úsala sin instalar nada

Sirve en la web, en la compu y en el celular, también en Android. Abre un chat nuevo en [Claude](https://claude.ai), adjunta tu foto y pega esto:

```text
Crea mi skin 3D con la foto que adjunto.
Clona https://github.com/mirkovedia/crea-tu-skin-3d, lee skills/crea-tu-skin-3d/SKILL.md y sigue sus pasos.
Mi nombre: 
Mi ropa y mis colores: 
```

Claude tiene que poder ejecutar código. En las cuentas personales viene activado; si te dice que no puede, revisa "Cloud code execution and file creation" en Settings › Capabilities.

## O instálala, para usarla siempre

- **Web y app de escritorio:** baja [crea-tu-skin-3d.zip](https://github.com/mirkovedia/crea-tu-skin-3d/raw/main/crea-tu-skin-3d.zip), sin descomprimirlo. En Claude entra a [Plugins](https://claude.ai/plugins) › Add › Upload plugin y súbelo.
- **Claude Code:**
  ```text
  /plugin marketplace add mirkovedia/crea-tu-skin-3d
  /plugin install crea-tu-skin-3d@mirkovedai
  ```

Después, en un chat nuevo: *"Crea mi skin 3D con esta foto"*.

## La foto

Una de frente, con luz pareja y la cara completa. Si usas lentes, gorra o el pelo de cierta forma, que se vea. Tiene que ser tuya o de alguien que te dio permiso. Si es de un niño, que la mande su mamá, su papá o quien lo cuida.

Este repositorio no recibe tu foto: se queda en tu chat con Claude.

## Lo que recibes

![Los archivos que entrega](imagenes/archivos.jpg)

| Archivo | Para qué sirve |
|---|---|
| `foto.png`, `perfil.png`, `sin_fondo.png` | Redes, foto de perfil, miniaturas |
| `visor.html` | Girar el muñeco, cambiarle el color de la ropa y ver sus gestos |
| `skin.glb` | Modelo con huesos y animaciones para Blender, una web o un juego |
| `figura.stl` | Figura de 12 cm para imprimir. También se abre en Claude 3D Builds |
| `skin.json` | La ficha, para pedir cambios otro día |

## No salió igual a la primera

Es normal. Dile qué cambiar, con palabras simples: *"mi pelo es más lacio"*, *"hazme la piel un tono más clara"*, *"ponme los lados degradados"*, *"me falta un lunar aquí"*.

![Peinados](imagenes/peinados.jpg)
![Ropa y accesorios](imagenes/ropa.jpg)

## Lo que todavía no hace

Tatuajes, silla de ruedas, prótesis a la vista, animales, dos personas en una misma figura ni retratos realistas. Tampoco famosos, personajes conocidos ni logos de marcas ajenas.

¿Encontraste un error? Cuéntalo en [Issues](https://github.com/mirkovedia/crea-tu-skin-3d/issues), sin subir fotos de nadie.

## Por si quieres correrla sin Claude

```bash
pip install numpy scipy pillow
python3 skills/crea-tu-skin-3d/scripts/crear_skin.py skills/crea-tu-skin-3d/ejemplos/marta.json --salida mi_skin
```

Todas las opciones están en [parametros.md](skills/crea-tu-skin-3d/references/parametros.md).

---

Hecha por Mirko, [@mirkovedai](https://www.instagram.com/mirkovedai). Licencia [MIT](LICENSE): puedes usarla y cambiarla, dejando el crédito. No es un producto oficial de Anthropic.
