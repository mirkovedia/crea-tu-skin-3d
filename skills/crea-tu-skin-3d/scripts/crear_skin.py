#!/usr/bin/env python3
"""Crea una skin 3D estilo muñeco a partir de una ficha (skin.json).

    python3 crear_skin.py skin.json --salida mi_skin            todo: fotos, modelo, visor y figura
    python3 crear_skin.py skin.json --salida mi_skin --rapido   solo vistas.png, para corregir el parecido
"""
import argparse
import json
import os
import sys
import time

FALTAN = [m for m in ('numpy', 'scipy', 'PIL') if not __import__('importlib.util').util.find_spec(m)]
if FALTAN:
    sys.exit('Falta instalar: pip install ' + ' '.join({'PIL': 'pillow'}.get(m, m) for m in FALTAN) + ' --break-system-packages')

import math
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha
import foto
import salida
from armar import Personaje


def camara(az, el, dist, y, x=0., z=0.):
    return (x + dist * math.sin(az) * math.cos(el), y + dist * math.sin(el), z + dist * math.cos(az) * math.cos(el))


def vistas(P, ruta, W=300):
    """Hoja para revisar: cara de frente y de perfil, y cuerpo de frente, tres cuartos, perfil y espalda."""
    fondo = P.cfg['fondo']
    quieto = P.para_foto('Relajado', 0.)
    cy = float(P.esq.reposo['Head'][1][1] + P.esq.centro[1])
    H = int(W * 1.62)
    caras = [(0., .02), (.62, .05), (math.pi / 2, .05)]
    cuerpos = [(0., .05), (.62, .08), (math.pi / 2, .08), (math.pi, .08)]
    ancho_cara = 4 * W // 3
    a = [foto.foto(quieto, ancho_cara, int(ancho_cara * 1.06), camara(az, el, 9.6, cy), (0, cy + .02, 0), 20, fondo, False, luces=az - .35) for az, el in caras]
    b = [foto.foto(quieto, W, H, camara(az, el, 20, 3.15), (0, 3.15, 0), 21.5, fondo, luces=az - .35) for az, el in cuerpos]
    hoja = Image.new('RGB', (4 * W, a[0].height + H))
    for i, im in enumerate(a):
        hoja.paste(im, (i * ancho_cara, 0))
    for i, im in enumerate(b):
        hoja.paste(im, (i * W, a[0].height))
    hoja.save(ruta)


def retratos(P, en):
    """Foto de cuerpo entero saludando, la misma sin fondo, y foto de perfil para redes."""
    L = P.para_foto('Saludo', .30)
    a, b = foto.foto(L, 1080, 1350, camara(.16, .06, 21, 3.3), (-.1, 3.22, 0), 23.5, P.cfg['fondo'], luces=0., sin_fondo=True)
    a.save(en('foto.png'))
    x0, y0, x1, y1 = b.getbbox()
    b.crop((max(0, x0 - 24), max(0, y0 - 24), min(b.width, x1 + 24), min(b.height, y1 + 24))).save(en('sin_fondo.png'))
    y = float(P.esq.reposo['Head'][1][1] + P.esq.centro[1])
    L = P.para_foto('Retrato')
    v = np.vstack([p[0] for p in L if p[5] in ('piel', 'pelo', 'tela')])
    arriba = max(float(v[:, 1].max()), y + 1.2)                                     # que entre el peinado
    alto = arriba - (y - 1.75)
    foto.foto(L, 1080, 1080, camara(.30, .05, 21, y), (0, arriba - alto / 2 + .12, 0), math.degrees(2 * math.atan((alto + .55) / 2 / 21)), P.cfg['fondo'], False, luces=0.).save(en('perfil.png'))


def figura(P, ruta):
    f = P.cfg['figura']
    partes = []
    for p, v, n in P.posado(f['pose'], {'Saludo': .30, 'Pulgar': .25, 'Explicando': .10}.get(f['pose'], 0.), [p for p in P.piezas if p['imprime']] + P.solo_impresion):
        if p['imprime'] and np.ptp(v, axis=0).max() > .02:
            partes.append((v, p['f']))
    return salida.stl(ruta, partes, f['alto_mm'], f['alto_mm'] / 270, f['base'])


def main():
    a = argparse.ArgumentParser(description='Crea una skin 3D a partir de una ficha.')
    a.add_argument('ficha', help='archivo .json con los datos del personaje')
    a.add_argument('--salida', default='mi_skin', help='carpeta donde se guarda todo')
    a.add_argument('--rapido', action='store_true', help='solo la hoja de vistas')
    a.add_argument('--sin-figura', action='store_true', help='no hace el STL para imprimir')
    a = a.parse_args()
    try:
        dado = json.load(open(a.ficha, encoding='utf-8'))
        cfg = ficha.completar(dado)
    except FileNotFoundError:
        sys.exit(f'No encuentro la ficha: {a.ficha}')
    except json.JSONDecodeError as e:
        sys.exit(f'La ficha no es un JSON válido (línea {e.lineno}, columna {e.colno}): {e.msg}')
    except ficha.FichaMal as e:
        sys.exit('Hay cosas por corregir en la ficha:\n' + str(e))
    for e in (cfg['ropa']['arriba']['estampado'], cfg['ropa']['arriba']['espalda']):
        if e and e['imagen'] and not os.path.exists(os.path.expanduser(e['imagen'])):
            sys.exit(f'No encuentro la imagen del estampado: {e["imagen"]}')
    os.makedirs(a.salida, exist_ok=True)
    en = lambda n: os.path.join(a.salida, n)
    t0 = time.time()
    paso = lambda m: print(f'[{time.time() - t0:5.1f} s] {m}', flush=True)
    P = Personaje(cfg)
    paso('personaje armado: ' + format(sum(len(p['f']) for p in P.piezas), ',').replace(',', '.') + ' triángulos')
    vistas(P, en('vistas.png'))
    paso('vistas.png lista: mírala junto a la foto antes de seguir')
    if a.rapido:
        return
    if os.path.abspath(a.ficha) != os.path.abspath(en('skin.json')):                 # la ficha viaja con el resto, para pedir cambios otro día
        with open(en('skin.json'), 'w', encoding='utf-8') as f:
            json.dump(dado, f, ensure_ascii=False, indent=2)
    retratos(P, en)
    paso('foto.png, sin_fondo.png y perfil.png')
    salida.glb(en('skin.glb'), cfg['nombre'], P.piezas, P.esq, cfg['altura_cm'] / 100)
    paso(f'skin.glb ({os.path.getsize(en("skin.glb")) / 1e6:.1f} MB)')
    salida.visor(en('visor.html'), cfg, en('skin.glb'))
    paso(f'visor.html ({os.path.getsize(en("visor.html")) / 1e6:.1f} MB)')
    if not a.sin_figura:
        medida, n = figura(P, en('figura.stl'))
        paso('figura.stl: ' + ' x '.join(f'{x:.0f}' for x in medida) + f' mm, {os.path.getsize(en("figura.stl")) / 1e6:.0f} MB')


if __name__ == '__main__':
    main()
