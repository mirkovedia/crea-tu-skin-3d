# Todas las opciones de la ficha

La ficha es un archivo JSON. Lo que no pongas toma el valor normal. Los colores van como `"#rrggbb"` y se ven en pantalla como los escribes. Las claves que empiezan con `_` se ignoran: sirven para notas.

## General

| Clave | Opciones | Normal |
|---|---|---|
| `nombre` | texto | "Mi skin" |
| `altura_cm` | 60 a 230. Solo cambia el tamaño del GLB, no las proporciones | 175 |
| `fondo` | color. También tiñe la luz de atrás | "#35205a" |
| `piel` | color | "#dba077" |
| `credito` | texto del visor; `""` lo quita | "Hecho con la skill de @mirkovedai" |

Pieles de referencia, de más clara a más oscura: `#fbe0cc` `#f2c7a8` `#e8b996` `#dba077` `#c98f68` `#b5774e` `#9a6140` `#7a4a2f` `#5c3523`.

## Cara

| Clave | Opciones | Normal |
|---|---|---|
| `cara.forma` | redonda, ovalada, cuadrada, alargada, corazon | redonda |
| `cara.mejillas` | 0 a 1: rubor | 0.45 |
| `cara.pecas` | 0 a 1: cantidad | 0 |
| `cara.lunares` | lista de puntos `[x, y]` | [] |
| `nariz.tamano`, `nariz.ancho` | 0.6 a 1.6 | 1 |
| `orejas` | 0.6 a 1.4 | 1 |
| `ojos.tamano` | 0.7 a 1.5 | 1 |
| `ojos.separacion` | 0.85 a 1.15 | 1 |
| `ojos.color` | color del iris; sin él son negros | nada |
| `ojos.pestanas` | 0 a 1 | 0 |
| `cejas.grosor` | 0.4 a 1.8. En 1 son medianas | 1 |
| `cejas.forma` | natural, recta, arqueada, caida | natural |
| `cejas.color` | color; sin él sale del pelo | nada |
| `boca.labios` | 0.6 a 1.8. En 1 son medianos | 1 |
| `boca.color` | color; sin él sale de la piel | nada |
| `barba.tipo` | ninguna, sombra, bigote, candado, completa | ninguna |
| `barba.color` | color; sin él sale del pelo | nada |

**Dónde queda un lunar.** La cara se mide desde su centro: `x` va hacia la izquierda del personaje, que es tu derecha cuando lo miras de frente; `y` va hacia arriba. Referencias: ojos en `[±0.34, -0.02]`, punta de la nariz `[0, -0.30]`, comisuras `[±0.24, -0.45]`, mentón `[0, -0.90]`. Un lunar sobre el labio, a tu derecha: `[0.20, -0.38]`. Las selfies suelen salir espejadas: si no estás seguro del lado, pregunta.

## Pelo

| Clave | Opciones | Normal |
|---|---|---|
| `pelo.estilo` | ver la lista | corto |
| `pelo.color` | color | "#1d1a24" |
| `pelo.volumen` | 0.6 a 1.5 | 1 |
| `pelo.flequillo` | no, corto, largo, lado | corto |
| `pelo.mechones` | finos (lacio, prolijo), normales, gruesos (muy marcado). Vale para corto, lado y atras | normales |
| `pelo.onda` | 0 a 1 | 0.3 |
| `pelo.lados` | normales, degradado (al ras, se va aclarando hacia abajo). Va con corto, lado, atras, rizado, afro, cola y mono | normales |
| `pelo.puntas` | color de las puntas: mechas, californianas o un color fantasía | nada |
| `pelo.largo` | hombros, pecho, espalda. Vale para largo, rizado_largo, rastas, cola y trenzas | hombros |
| `pelo.raya` | medio, lado. Vale para largo, melena y rastas | medio |
| `pelo.entradas` | 0 a 25 | 0 |
| `pelo.semilla` | 1 a 99: otra forma de acomodar los mechones | 1 |
| `pelo.liga` | color de la liga: cola, mono y trenzas | "#e0486a" |

| Estilo | Cómo se ve |
|---|---|
| `corto` | Corto con textura, mechones hacia adelante |
| `lado` | Corto peinado hacia un lado, con raya |
| `atras` | Peinado hacia atrás, frente libre |
| `rapado` | Toda la cabeza al ras |
| `rizado` | Rulos cerrados pegados a la cabeza |
| `afro` | Rulos con mucho volumen |
| `melena` | Lacio o con onda hasta el mentón |
| `largo` | Suelto, más largo atrás |
| `rizado_largo` | Rulos arriba y tirabuzones que cuelgan |
| `rastas` | Rastas, trencitas largas o twists |
| `cola` | Tirante, con cola de caballo alta |
| `mono` | Tirante, con moño arriba |
| `trenzas` | Raya al medio y dos trenzas |
| `calvo` | Sin pelo |

Colores de referencia: negro `#1d1a24`, castaño oscuro `#2a1c16`, castaño `#5a3620`, castaño claro `#8a5a34`, rubio `#e2b765`, rubio oscuro `#b98a4a`, pelirrojo `#b5522a`, canoso `#b9b4ae`, blanco `#e6e2dc`.

## Cuerpo y ropa

| Clave | Opciones | Normal |
|---|---|---|
| `cuerpo.complexion` | 0.85 a 1.3 | 1 |
| `ropa.arriba.tipo` | polera (manga corta), manga_larga, hoodie, camisa (manga larga), camisa_corta, saco (traje, blazer o bata), musculosa (sin mangas) | polera |
| `ropa.arriba.color` | color | "#25222f" |
| `ropa.arriba.cordon` | color de los cordones del hoodie | crema |
| `ropa.arriba.franjas` | color: dos líneas finas en cada manga | nada |
| `ropa.arriba.botones` | color de los botones de la camisa o el saco | según la tela |
| `ropa.arriba.corbata` | color. Va con camisa, camisa_corta y saco | nada |
| `ropa.arriba.camisa` | color de la camisa que asoma bajo el saco | "#f3eee6" |
| `ropa.arriba.estampado` | adelante; ver abajo | nada |
| `ropa.arriba.espalda` | atrás; ver abajo | nada |
| `ropa.abajo.tipo` | pantalon, short, falda, vestido (sigue el color de arriba) | pantalon |
| `ropa.abajo.largo` | corta, media, larga. Vale para falda y vestido | corta |
| `ropa.abajo.vuelo` | 0.9 a 1.4: qué tan ancha cae la falda o el vestido | 1 |
| `ropa.abajo.color` | color | "#3f3c4d" |
| `ropa.abajo.franjas` | color: dos líneas finas a los costados | nada |
| `ropa.zapatillas.color`, `.suela`, `.cordones`, `.medias` | color | oscuro y crema |

**Estampado.** Lleva uno de estos tres: `texto` (hasta 14 letras), `icono` (estrella, rayo, codigo, diamante, corazon, circulo) o `imagen` (ruta de un PNG con fondo transparente, que sale a un solo color). Además `color`, `tamano` (chico, mediano, grande) y `lugar` (centro, izquierda, derecha).

```json
"estampado": {"texto": "{dev}", "color": "#fbf6ee", "tamano": "mediano", "lugar": "centro"}
```

En la camisa y el saco el centro lleva botones: usa izquierda o derecha.

**Espalda.** Acepta lo mismo, sin `lugar`, y además `numero` (hasta 3 cifras), que sale grande debajo del nombre:

```json
"espalda": {"texto": "MATEO", "numero": "10", "color": "#fbf6ee"}
```

**Conjuntos que salen bien:**

- Camiseta de fútbol: `polera` con `espalda`, `short` y medias del color del equipo. Sin el escudo ni la marca.
- Traje: `saco` y `pantalon` del mismo color, `corbata`, zapatillas marrones o negras con la `suela` oscura para que parezcan zapatos.
- Bata de médico o de laboratorio: `saco` blanco con la `camisa` celeste.
- Vestido: `musculosa`, `polera` o `manga_larga` arriba y `vestido` abajo.
- Uniforme: `camisa_corta` o `camisa` con el nombre en `estampado`, chico y a la izquierda.

## Accesorios

| Clave | Opciones |
|---|---|
| `accesorios.lentes` | `{"forma": "redondos" / "cuadrados" / "ovalados", "color": "#17141c", "oscuros": false}`. Con `oscuros` en true son de sol |
| `accesorios.audifonos` | "cable" o "vincha", con `accesorios.color_audifonos` |
| `accesorios.gorra` | `{"color": "#c4243b", "visera": "#25222f", "atras": false}` |
| `accesorios.gorro` | de lana: `{"color": "#8c2f3f", "pompon": "#fbf6ee"}`. Sin `pompon` sale liso |
| `accesorios.sombrero` | `{"forma": "ala_ancha" / "bombin" / "vaquero", "color": "#8a6a45", "cinta": "#3a2a22"}` |
| `accesorios.velo` | hiyab o velo: `{"color": "#5b7f86"}`. Cubre el pelo, las orejas y el cuello |
| `accesorios.aretes` | `{"tipo": "punto" / "aro", "color": "#e8b84a"}` |

`true` pone el accesorio con sus valores normales. Gorra, gorro, sombrero y velo van de a uno. Con sombrero, los audífonos son `cable`; con velo, `vincha`.

## Piezas propias

Para sumar un objeto simple que no está en la lista. Cada pieza lleva `forma` (bola, caja, cilindro, capsula, anillo), `tamano` (mitad del ancho, alto y fondo), `posicion`, `giro` en grados, `color` y `lugar` (cabeza, torso, mano_derecha, mano_izquierda). El cilindro y la cápsula van parados, a lo largo del alto. En el anillo, el primer número es el radio y el tercero el grosor. Hasta 60.

Referencias, con el frente hacia `+z` y la izquierda del personaje hacia `+x`:

- **torso**: el cero está en la cintura. Pecho `[0, 1.0, 0.74]`, espalda `[0, 1.0, -0.74]`, hombros a `x ±0.8, y 1.45`.
- **cabeza**: el cero está en su centro y mide 1 de radio. Con pelo, suma entre 0.1 y 0.4.
- **mano**: el cero está en la muñeca, los dedos van hacia `+y` y la palma mira hacia `+z`.

Recetas ya probadas:

```json
"piezas": [
  {"_nota": "mochila", "forma": "caja", "tamano": [0.55, 0.60, 0.22], "posicion": [0, 0.95, -0.95], "color": "#e8a23a"},
  {"_nota": "bolsillo de la mochila", "forma": "caja", "tamano": [0.38, 0.24, 0.10], "posicion": [0, 0.72, -1.20], "color": "#b5742a"},
  {"_nota": "medalla", "forma": "cilindro", "tamano": [0.14, 0.025, 0.14], "posicion": [0, 1.0, 0.78], "giro": [90, 0, 0], "color": "#e8b84a"},
  {"_nota": "celular", "forma": "caja", "tamano": [0.17, 0.31, 0.03], "posicion": [0, 0.34, 0.17], "color": "#e0486a", "lugar": "mano_derecha"},
  {"_nota": "lazo, mitad de arriba", "forma": "bola", "tamano": [0.17, 0.12, 0.08], "posicion": [0.50, 0.98, 0.52], "giro": [0, 20, -55], "color": "#e0486a", "lugar": "cabeza"},
  {"_nota": "lazo, mitad de abajo", "forma": "bola", "tamano": [0.17, 0.12, 0.08], "posicion": [0.74, 0.76, 0.50], "giro": [0, 20, -5], "color": "#e0486a", "lugar": "cabeza"},
  {"_nota": "lazo, centro", "forma": "bola", "tamano": [0.07, 0.07, 0.07], "posicion": [0.62, 0.88, 0.58], "color": "#fbf6ee", "lugar": "cabeza"}
]
```

El lazo está medido para `melena`; en otros peinados acércalo o aléjalo mirando `vistas.png`.

## Figura para imprimir

| Clave | Opciones | Normal |
|---|---|---|
| `figura.pose` | Relajado, Saludo, Pulgar, Explicando | Relajado |
| `figura.alto_mm` | 60 a 250, con base | 120 |
| `figura.base` | true o false | true |

## El programa

```
python3 scripts/crear_skin.py skin.json --salida carpeta [--rapido] [--sin-figura]
```

Necesita Python 3 con numpy, scipy y Pillow. No usa internet. El visor sí la necesita la primera vez que se abre, porque baja three.js.

Gestos del modelo y del visor: Saludo, Explicando, Baile, Pulgar, Caminando y Relajado. Todos empiezan y terminan igual, así que se pueden repetir sin saltos.
