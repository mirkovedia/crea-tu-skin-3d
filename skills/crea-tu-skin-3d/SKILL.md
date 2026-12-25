---
name: crea-tu-skin-3d
description: "Crea la skin 3D de una persona, estilo muñeco de vinilo, a partir de su foto o de una descripción. Entrega una foto del personaje, un visor para girarlo y animarlo, un modelo GLB con huesos y seis gestos, y una figura STL lista para imprimir. Úsala cuando alguien pida su skin, su avatar 3D, su muñeco, una figura suya para imprimir o un personaje humano para su marca, y también para cambiar una skin hecha antes con su skin.json. English: turn a selfie into a stylized 3D character, avatar or printable figurine. No sirve para objetos, animales, personajes famosos ni retratos realistas."
---

# Crea tu skin 3D

Convierte a una persona en un muñeco 3D de cabeza grande, ojos de botón y ropa a su gusto. El programa `scripts/crear_skin.py` ya sabe modelar. Tu trabajo es mirar bien la foto, llenar una ficha (`skin.json`) y corregirla hasta que la persona se reconozca.

Habla en el idioma de la persona. No le expliques la ficha ni el código si no pregunta.

## Paso a paso

1. **Junta lo que falta.** Basta una foto de frente con buena luz, o una descripción. Si ya hay foto, no hagas un cuestionario: usa lo que se ve y pregunta, en un solo mensaje, el nombre y si quiere sumar algo (su ropa favorita, un accesorio, un color de fondo). Si no contesta, sigue con lo que tienes.
2. **Mira la foto con atención** y escribe `skin.json` con la tabla de abajo. Pon solo lo que cambia: lo demás se completa solo. Todas las opciones están en `references/parametros.md`; léelo antes de la primera ficha.
   Si la foto está como archivo, mide los colores en vez de adivinarlos: con Pillow, saca el promedio de un cuadrito de la mejilla con luz, otro del pelo y otro del labio. Si hay un brillo fuerte o un tinte de color en la luz, usa un tono intermedio.
3. **Haz la prueba rápida:**
   ```bash
   python3 RUTA_DE_LA_SKILL/scripts/crear_skin.py skin.json --salida mi_skin --rapido
   ```
   Tarda menos de un minuto y deja `mi_skin/vistas.png`: la cara y el cuerpo desde varios lados.
4. **Abre `vistas.png` y compárala con la foto, una al lado de la otra.** Corrige en este orden, que es el que más pesa en el parecido: forma del pelo, color de piel, cejas, labios, barba, lentes, forma de la cara, ropa. Haz siempre una segunda vuelta: la primera casi nunca es la mejor. Tres como mucho.
5. **Crea todo** con el mismo comando, sin `--rapido`. Tarda uno o dos minutos.
6. **Entrega** y pregunta una sola cosa: qué le cambiarían.

## De la foto a la ficha

| Qué mirar | Qué poner |
|---|---|
| Contorno de la cara | `cara.forma`: redonda, ovalada, cuadrada, alargada, corazon |
| Color de piel | `piel`: el color de la mejilla con luz, no el de la sombra. Lo que escribes es lo que se ve |
| Largo y forma del pelo | `pelo.estilo` y `pelo.largo`. Elige por la silueta, no por el nombre del corte |
| Lados al ras, corte degradado | `pelo.lados`: `degradado`, junto con el estilo de arriba |
| Pelo lacio, con onda o con rulos | Lacio: `pelo.onda` de 0 a 0.15 y `pelo.mechones`: `finos`. Con onda: 0.3 a 0.8. Rulos: estilo `rizado`, `rizado_largo` o `afro` |
| Frente tapada o libre | `pelo.flequillo`: no, corto, largo, lado |
| Mucho o poco volumen | `pelo.volumen`: de 0.6 a 1.5 |
| Mechas o puntas teñidas | `pelo.puntas`: el color de las puntas |
| Entradas o frente amplia | `pelo.entradas`: de 0 a 25 |
| Cejas gruesas, finas, rectas | `cejas.grosor` (0.7 finas, 1 medianas, 1.4 gruesas) y `cejas.forma` |
| Labios | `boca.labios` (0.8 finos, 1 medianos, 1.4 gruesos) y `boca.color` si se nota |
| Nariz | `nariz.tamano` y `nariz.ancho`: muévelos poco, entre 0.75 y 1.3 |
| Barba | `barba.tipo`: sombra si está recién afeitado, bigote, candado, completa |
| Lunares y pecas | `cara.lunares` con su lugar, `cara.pecas` de 0 a 1. Un lunar bien puesto ayuda mucho |
| Lentes, gorra, gorro, sombrero, velo, aretes, audífonos | `accesorios` |
| Contextura | `cuerpo.complexion`: de 0.85 a 1.3. Si dudas, deja 1 |
| Ropa | `ropa`: tipo y colores de cada prenda, y un estampado propio |

Ejemplo corto:

```json
{
  "nombre": "Valentina",
  "fondo": "#1f5c57",
  "piel": "#e0ab84",
  "cara": {"forma": "ovalada", "lunares": [[0.24, -0.36]]},
  "ojos": {"color": "#7a4a24", "pestanas": 0.8},
  "pelo": {"estilo": "largo", "color": "#5a3620", "largo": "pecho", "raya": "lado", "flequillo": "no"},
  "ropa": {
    "arriba": {"tipo": "hoodie", "color": "#f2b01e", "estampado": {"icono": "corazon", "tamano": "chico", "lugar": "izquierda"}},
    "abajo": {"tipo": "pantalon", "color": "#4b6390"}
  },
  "accesorios": {"lentes": {"forma": "redondos", "color": "#b98a3a"}}
}
```

En `ejemplos/` hay seis personas inventadas y muy distintas. Úsalas para ver cómo se combina todo, nunca como resultado: cada persona se lleva un muñeco propio.

## Si no se parece

- **"No es mi pelo".** Es lo que más se nota. Prueba otro estilo antes de tocar números: `lado` y `atras` cambian más que cualquier volumen. Si el pelo se ve muy de punta, baja `onda` y usa `mechones: finos`. `semilla` acomoda los mechones de otra manera.
- **Se ve más clara o más oscura que en la foto.** Cambia `piel` un paso y vuelve a mirar. No la aclares "por las dudas".
- **Parece otra edad.** Cejas más finas, ojos más grandes y mejillas más rosadas dan cara de niño. Cejas gruesas, nariz un poco más grande, `barba: sombra` o pelo canoso suman años.
- **Se ve genérica.** Falta lo suyo: un lunar, los lentes que usa siempre, su color, una palabra en la polera.
- **El programa avisa de un error.** Dice qué dato está mal y qué opciones hay. Corrige la ficha, no el programa.

## Lo que todavía no hace

Tatuajes, silla de ruedas, prótesis a la vista, animales y dos personas en una misma figura. Si la persona lo pide, dilo claro desde el principio y ofrece lo que sí se puede. Para una pareja o una familia, haz una ficha por persona.

## Qué se entrega

Muestra primero `foto.png`. Después, en una lista corta, para qué sirve cada archivo:

- `foto.png`: de cuerpo entero, saludando.
- `perfil.png`: cuadrada, para la foto de perfil de sus redes.
- `sin_fondo.png`: recortada, para ponerla en miniaturas, historias o diseños.
- `visor.html`: se abre en el navegador, con internet, para girar el muñeco, cambiarle el color de la ropa y ver seis gestos. Pesa varios MB: entrégalo como archivo. No lo copies a mano dentro de un artefacto. Si tienes una herramienta que publica archivos desde el disco, úsala.
- `skin.glb`: el modelo con huesos y animaciones, para Blender, una web o un juego.
- `figura.stl`: la figura de 12 cm, de una sola pieza y con base, para imprimir.
- `skin.json`: la ficha. Con ella se piden cambios otro día sin empezar de cero.

## Si la quiere imprimir

`figura.stl` se abre en el programa de cualquier impresora 3D. En los planes de Claude que incluyen 3D Builds, la persona también puede adjuntarla y pedir "Abre este archivo en 3D Builds" para revisarla, cambiar el tamaño y bajar el 3MF para su impresora.

Avisa lo que importa: sale de un solo color, necesita soportes, y con trenzas, rastas, lentes, sombrero o pelo muy suelto conviene hacerla de 15 cm o más (`figura.alto_mm`: 150). Los cables de los audífonos y los aretes no se imprimen.

## Reglas

- La foto tiene que ser de la persona que pide la skin, o de alguien que le dio permiso. Si es de un niño, que la pida su mamá, su papá o quien lo cuida.
- Pon velo, sombrero o ropa típica solo si está en la foto o si la persona lo pide.
- No hagas famosos, personajes conocidos ni el muñeco de otro creador.
- No pongas logos ni nombres de marcas ajenas en la ropa. Ofrece un color, un icono, una palabra propia o el logo de la marca de la persona (`estampado.imagen`).
- El muñeco va siempre vestido y en poses normales.
- No armes armas con `piezas`, ni de juguete ni en miniatura.
- La foto solo sirve para mirarla: no la metas en ningún archivo que entregues.

Skill creada por Mirko, [@mirkovedai](https://www.instagram.com/mirkovedai). El visor lleva una línea con ese crédito; si la persona no la quiere, pon `"credito": ""` en la ficha.
