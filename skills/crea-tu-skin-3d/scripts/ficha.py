"""La ficha del personaje (skin.json): valores por defecto, opciones válidas y avisos claros cuando algo está mal."""
import copy
import difflib
import re

COLOR, TEXTO, SI_NO = 'color', 'texto', 'si_no'

# valor por defecto y qué se acepta: lista = opciones, (mín, máx) = número, COLOR, TEXTO, SI_NO
ESQUEMA = {
    'nombre': ('Mi skin', TEXTO),
    'altura_cm': (175, (60, 230)),
    'fondo': ('#35205a', COLOR),
    'credito': ('Hecho con la skill de @mirkovedai', 'libre'),
    'piel': ('#dba077', COLOR),
    'cara': {'forma': ('redonda', ['redonda', 'ovalada', 'cuadrada', 'alargada', 'corazon']), 'mejillas': (.45, (0, 1)), 'pecas': (0, (0, 1)), 'lunares': ([], 'puntos')},
    'nariz': {'tamano': (1, (.6, 1.6)), 'ancho': (1, (.6, 1.6))},
    'orejas': (1, (.6, 1.4)),
    'ojos': {'tamano': (1, (.7, 1.5)), 'separacion': (1, (.85, 1.15)), 'color': (None, COLOR), 'pestanas': (0, (0, 1))},
    'cejas': {'grosor': (1, (.4, 1.8)), 'forma': ('natural', ['natural', 'recta', 'arqueada', 'caida']), 'color': (None, COLOR)},
    'boca': {'labios': (1, (.6, 1.8)), 'color': (None, COLOR)},
    'barba': {'tipo': ('ninguna', ['ninguna', 'sombra', 'bigote', 'candado', 'completa']), 'color': (None, COLOR)},
    'pelo': {'estilo': ('corto', ['corto', 'lado', 'atras', 'rapado', 'rizado', 'afro', 'melena', 'largo', 'rizado_largo', 'rastas', 'cola', 'mono', 'trenzas', 'calvo']), 'color': ('#1d1a24', COLOR), 'volumen': (1, (.6, 1.5)), 'mechones': ('normales', ['finos', 'normales', 'gruesos']), 'lados': ('normales', ['normales', 'degradado']), 'puntas': (None, COLOR),
             'flequillo': ('corto', ['no', 'corto', 'largo', 'lado']), 'onda': (.3, (0, 1)), 'largo': ('hombros', ['hombros', 'pecho', 'espalda']), 'raya': ('medio', ['medio', 'lado']),
             'entradas': (0, (0, 25)), 'semilla': (1, (1, 99)), 'liga': ('#e0486a', COLOR)},
    'cuerpo': {'complexion': (1, (.85, 1.3))},
    'ropa': {
        'arriba': {'tipo': ('polera', ['polera', 'manga_larga', 'hoodie', 'camisa', 'camisa_corta', 'saco', 'musculosa']), 'color': ('#25222f', COLOR), 'cordon': (None, COLOR), 'franjas': (None, COLOR),
                   'botones': (None, COLOR), 'corbata': (None, COLOR), 'camisa': ('#f3eee6', COLOR),
                   'estampado': (None, {'texto': (None, TEXTO), 'icono': (None, ['estrella', 'rayo', 'codigo', 'diamante', 'corazon', 'circulo']), 'imagen': (None, TEXTO), 'color': ('#fbf6ee', COLOR),
                                        'tamano': ('mediano', ['chico', 'mediano', 'grande']), 'lugar': ('centro', ['centro', 'izquierda', 'derecha'])}),
                   'espalda': (None, {'texto': (None, TEXTO), 'numero': (None, TEXTO), 'icono': (None, ['estrella', 'rayo', 'codigo', 'diamante', 'corazon', 'circulo']), 'imagen': (None, TEXTO), 'color': ('#fbf6ee', COLOR),
                                      'tamano': ('mediano', ['chico', 'mediano', 'grande'])})},
        'abajo': {'tipo': ('pantalon', ['pantalon', 'short', 'falda', 'vestido']), 'largo': ('corta', ['corta', 'media', 'larga']), 'vuelo': (1, (.9, 1.4)), 'color': ('#3f3c4d', COLOR), 'franjas': (None, COLOR)},
        'zapatillas': {'color': ('#25222f', COLOR), 'suela': ('#fbf6ee', COLOR), 'cordones': (None, COLOR), 'medias': ('#fbf6ee', COLOR)}},
    'accesorios': {
        'lentes': (None, {'forma': ('redondos', ['redondos', 'cuadrados', 'ovalados']), 'color': ('#17141c', COLOR), 'oscuros': (False, SI_NO)}),
        'audifonos': (None, ['cable', 'vincha']), 'color_audifonos': ('#fbf6ee', COLOR),
        'gorra': (None, {'color': ('#25222f', COLOR), 'visera': (None, COLOR), 'atras': (False, SI_NO)}),
        'gorro': (None, {'color': ('#8c2f3f', COLOR), 'pompon': (None, COLOR)}),
        'sombrero': (None, {'forma': ('ala_ancha', ['ala_ancha', 'bombin', 'vaquero']), 'color': ('#8a6a45', COLOR), 'cinta': (None, COLOR)}),
        'velo': (None, {'color': ('#5b7f86', COLOR)}),
        'aretes': (None, {'tipo': ('punto', ['punto', 'aro']), 'color': ('#e8b84a', COLOR)})},
    'piezas': ([], 'piezas'),
    'figura': {'pose': ('Relajado', ['Relajado', 'Saludo', 'Pulgar', 'Explicando']), 'alto_mm': (120, (60, 250)), 'base': (True, SI_NO)},
}
PIEZA = {'forma': ('bola', ['bola', 'caja', 'cilindro', 'capsula', 'anillo']), 'tamano': ([.2, .2, .2], 'tres'), 'posicion': ([0, 0, 0], 'tres'), 'giro': ([0, 0, 0], 'tres'), 'color': ('#fbf6ee', COLOR),
         'lugar': ('torso', ['cabeza', 'torso', 'mano_derecha', 'mano_izquierda'])}


DEGRADADO = ('corto', 'lado', 'atras', 'rizado', 'afro', 'cola', 'mono')                # peinados que aceptan los lados al ras


class FichaMal(Exception):
    pass


def _uno(ruta, v, tipo, defecto, mal):
    if tipo == 'libre':
        if v is not None and not isinstance(v, str):
            mal.append(f'"{ruta}" tiene que ser un texto, o "" para que no salga.')
        return v or ''
    if v is None:
        if defecto is not None and not isinstance(tipo, dict):
            mal.append(f'"{ruta}" está vacío. Bórralo para usar el valor normal ({defecto}).')
        return v
    if isinstance(tipo, list):
        if v not in tipo:
            cerca = difflib.get_close_matches(str(v).lower(), tipo, 1, .5)
            mal.append(f'"{ruta}": "{v}" no existe.' + (f' ¿Quisiste decir "{cerca[0]}"?' if cerca else '') + ' Opciones: ' + ', '.join(tipo) + '.')
    elif isinstance(tipo, tuple):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            mal.append(f'"{ruta}" tiene que ser un número entre {tipo[0]} y {tipo[1]}.')
        elif not tipo[0] <= v <= tipo[1]:
            mal.append(f'"{ruta}" vale {v} y tiene que estar entre {tipo[0]} y {tipo[1]}.')
    elif tipo == COLOR:
        if not (isinstance(v, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', v)):
            mal.append(f'"{ruta}": "{v}" no es un color. Escríbelo así: "#25222f".')
    elif tipo == TEXTO:
        if isinstance(v, int) and not isinstance(v, bool):                     # el 10 de la camiseta puede venir sin comillas
            v = str(v)
        if not isinstance(v, str) or not v.strip():
            mal.append(f'"{ruta}" tiene que ser un texto.')
    elif tipo == SI_NO:
        if not isinstance(v, bool):
            mal.append(f'"{ruta}" tiene que ser true o false.')
    elif tipo in ('puntos', 'tres'):
        n = 2 if tipo == 'puntos' else 3
        filas = v if tipo == 'puntos' else [v]
        if not isinstance(filas, list) or any(not isinstance(q, (list, tuple)) or len(q) != n or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in q) for q in filas):
            mal.append(f'"{ruta}" tiene que ser ' + ('una lista de puntos [x, y]' if n == 2 else 'tres números [x, y, z]') + '.')
    return v


def _mezclar(ruta, esquema, dado, mal):
    out = {}
    if not isinstance(dado, dict):
        mal.append(f'"{ruta or "la ficha"}" tiene que ser un grupo de datos entre llaves.')
        dado = {}
    for k in dado:
        if k not in esquema and not k.startswith('_'):
            cerca = difflib.get_close_matches(k, list(esquema), 1, .5)
            mal.append(f'No conozco "{(ruta + "." if ruta else "") + k}".' + (f' ¿Quisiste decir "{cerca[0]}"?' if cerca else ' Puedes usar: ' + ', '.join(esquema) + '.'))
    for k, d in esquema.items():
        r = (ruta + '.' if ruta else '') + k
        if isinstance(d, dict):
            out[k] = _mezclar(r, d, dado.get(k) or {}, mal)
            continue
        defecto, tipo = d
        v = dado.get(k, copy.deepcopy(defecto))
        if isinstance(tipo, dict):                                             # accesorio opcional: null o un grupo
            out[k] = None if v is None or v is False else _mezclar(r, tipo, {} if v is True else v, mal)
        elif tipo == 'piezas':
            out[k] = [_mezclar(f'{r}[{i}]', PIEZA, q, mal) for i, q in enumerate(v)] if isinstance(v, list) else (mal.append(f'"{r}" tiene que ser una lista.') or [])
        else:
            out[k] = _uno(r, v, tipo, defecto, mal)
    return out


def colores_de_material(f, ruta=''):
    """Pasa cada color pedido al color que hay que pintar para que se vea igual en pantalla."""
    from malla import compensar
    if isinstance(f, dict):
        return {k: v if k in ('fondo', 'nombre', 'credito', 'texto', 'imagen') else compensar(v, True) if k == 'piel' else colores_de_material(v) for k, v in f.items()}
    if isinstance(f, list):
        return [colores_de_material(v) for v in f]
    return compensar(f) if isinstance(f, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', f) else f


def completar(dado):
    """Ficha con todo lo que falta puesto. Si algo está mal, avisa todo junto."""
    mal = []
    f = _mezclar('', ESQUEMA, dado, mal)
    e, t = (f['ropa']['arriba']['estampado'], f['ropa']['arriba']['espalda']) if not mal else (None, None)
    if e and not (e['texto'] or e['icono'] or e['imagen']):
        mal.append('"ropa.arriba.estampado" necesita "texto", "icono" o "imagen".')
    if t and not (t['texto'] or t['icono'] or t['imagen'] or t['numero']):
        mal.append('"ropa.arriba.espalda" necesita "texto", "numero", "icono" o "imagen".')
    for n, q in (('estampado', e), ('espalda', t)):
        if q and q['texto'] and len(q['texto']) > 14:
            mal.append(f'"ropa.arriba.{n}.texto" puede tener hasta 14 letras: más largo no se lee en la ropa.')
    if t and t['numero'] and len(t['numero']) > 3:
        mal.append('"ropa.arriba.espalda.numero" puede tener hasta 3 cifras.')
    if not mal:
        a, r, p = f['accesorios'], f['ropa']['arriba'], f['pelo']
        if sum(bool(a[k]) for k in ('gorra', 'gorro', 'sombrero', 'velo')) > 1:
            mal.append('"accesorios": elige uno solo entre gorra, gorro, sombrero y velo.')
        if a['velo'] and a['audifonos'] == 'cable':
            mal.append('"accesorios.audifonos": con velo usa "vincha"; los de cable quedarían tapados.')
        if a['sombrero'] and a['audifonos'] == 'vincha':
            mal.append('"accesorios.audifonos": con sombrero usa "cable"; el arco de la vincha no entra.')
        if p['lados'] == 'degradado' and p['estilo'] not in DEGRADADO:
            mal.append(f'"pelo.lados": "degradado" no va con "{p["estilo"]}". Va con: ' + ', '.join(DEGRADADO) + '.')
        if e and e['lugar'] == 'centro' and r['tipo'] in ('camisa', 'camisa_corta', 'saco'):
            mal.append('"ropa.arriba.estampado.lugar": en la camisa y el saco el centro lleva botones. Usa "izquierda" o "derecha".')
        if r['corbata'] and r['tipo'] not in ('camisa', 'camisa_corta', 'saco'):
            mal.append('"ropa.arriba.corbata" va con "camisa", "camisa_corta" o "saco".')
    if not mal and len(f['piezas']) > 60:
        mal.append('"piezas" puede tener hasta 60.')
    if mal:
        raise FichaMal('\n'.join('- ' + m for m in mal))
    return f
