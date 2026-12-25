"""Escribe los archivos: modelo GLB, figura STL para imprimir y visor HTML."""
import base64
import json
import os
import struct
import numpy as np
from malla import unit, rgb, _redes, contraluz, compensar
from foto import fragmentos

MATERIALES = {                     # rugosidad, metal, capa brillante
    'piel': (.56, 0, 0), 'pelo': (.46, 0, 0), 'pelo_mate': (.9, 0, 0), 'ojos': (.14, 0, 1), 'brillo': (.4, 0, 0), 'cejas': (.6, 0, 0), 'boca': (.62, 0, 0),
    'arriba': (.88, 0, 0), 'abajo': (.88, 0, 0), 'tela': (.85, 0, 0), 'liso': (.42, 0, .4), 'metal': (.28, .7, 0), 'zapatilla': (.55, 0, 0), 'suela': (.55, 0, 0), 'estampado': (.55, 0, 0), 'vidrio': (.05, 0, 1)}


class GLB:
    def __init__(s, nombre):
        s.j = dict(asset=dict(version='2.0', generator='Crea tu skin 3D'), scene=0, scenes=[dict(name=nombre, nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], skins=[], animations=[],
                   extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'])
        s.b = bytearray()

    def datos(s, a, tipo, uso=None, norm=False, limites=False):
        a = np.ascontiguousarray(a)
        comp = {'float32': 5126, 'uint32': 5125, 'uint16': 5123, 'int16': 5122, 'uint8': 5121, 'int8': 5120}[a.dtype.name]
        n = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[tipo]
        crudo, v = a, dict(buffer=0)
        paso = a.itemsize * n
        if uso == 34962 and paso % 4:                                          # los vértices van alineados a 4 bytes
            w = (-paso % 4) // a.itemsize
            crudo = np.ascontiguousarray(np.hstack([a.reshape(-1, n), np.zeros((len(a), w), a.dtype)]))
            v['byteStride'] = paso + w * a.itemsize
        while len(s.b) % 4:
            s.b.append(0)
        v.update(byteOffset=len(s.b), byteLength=crudo.nbytes)
        if uso:
            v['target'] = uso
        s.b += crudo.tobytes()
        s.j['bufferViews'].append(v)
        d = dict(bufferView=len(s.j['bufferViews']) - 1, componentType=comp, count=a.size // n, type=tipo)
        if norm:
            d['normalized'] = True
        if limites:
            q = a.reshape(-1, n)
            d['min'], d['max'] = [x.item() for x in q.min(0)], [x.item() for x in q.max(0)]
        s.j['accessors'].append(d)
        return len(s.j['accessors']) - 1

    def material(s, clase, color=None):
        r, m, capa = MATERIALES[clase]
        d = dict(name=clase, pbrMetallicRoughness=dict(baseColorFactor=[*([1, 1, 1] if color is None else [float(x) for x in rgb(color)]), .13 if clase == 'vidrio' else 1], roughnessFactor=r, metallicFactor=m))
        if clase == 'brillo':
            d['emissiveFactor'] = [float(x) * .9 for x in rgb('#fff6ea')]
        if clase == 'vidrio':
            d['alphaMode'] = 'BLEND'
            d['doubleSided'] = True
        if clase in ('arriba', 'abajo', 'tela'):                               # pelusa de la tela: que lo oscuro no se vea como un hueco
            q = [float(x) for x in np.clip(.045 + .20 * rgb(color or '#5a5670'), 0, 1)]
            d['extensions'] = {'KHR_materials_sheen': dict(sheenColorFactor=q, sheenRoughnessFactor=.5)}
            if 'KHR_materials_sheen' not in s.j['extensionsUsed']:
                s.j['extensionsUsed'].append('KHR_materials_sheen')
        if capa:
            d['extensions'] = {'KHR_materials_clearcoat': dict(clearcoatFactor=capa, clearcoatRoughnessFactor=.05)}
            if 'KHR_materials_clearcoat' not in s.j['extensionsUsed']:
                s.j['extensionsUsed'].append('KHR_materials_clearcoat')
        s.j['materials'].append(d)
        return len(s.j['materials']) - 1

    def guardar(s, ruta):
        while len(s.b) % 4:
            s.b.append(0)
        s.j['buffers'] = [dict(byteLength=len(s.b))]
        s.j = {k: v for k, v in s.j.items() if v != []}
        j = json.dumps(s.j, separators=(',', ':'), ensure_ascii=False).encode()
        j += b' ' * (-len(j) % 4)
        with open(ruta, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(j) + len(s.b)) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(s.b), b'BIN\0') + bytes(s.b))


def color_final(p):
    """Color por punto con la sombra de los rincones ya mezclada."""
    a = p['ao']
    if p['mat'] == 'piel':
        q = .22 + .78 * a
        k = np.stack([q ** .80, q ** .98, q ** 1.06], 1)
    else:
        k = np.repeat(((.20 + .80 * a) ** 1.05)[:, None], 3, 1)
    return np.clip(np.hstack([p['c'] * k, a[:, None]]), 0, 1)


def glb(ruta, nombre, piezas, esq, alto_m, cuadros=20):
    """Modelo con esqueleto y animaciones."""
    from scipy.spatial.transform import Rotation
    todo = np.vstack([p['v'] for p in piezas])
    esc = alto_m / (todo[:, 1].max() - 0)
    s = GLB(nombre)
    N, idx = s.j['nodes'], esq.indice
    B = {n: esq.reposo[n][1] * esc for n in esq.nombres}
    for n in esq.nombres:
        p = esq.padre[n]
        N.append(dict(name=n, translation=[float(x) for x in B[n] - (B[p] if p else 0)]))
    for n in esq.nombres:
        if esq.padre[n]:
            N[idx[esq.padre[n]]].setdefault('children', []).append(idx[n])
    N[idx['BocaAbierta']]['scale'] = [.001] * 3
    # las posiciones se guardan en 16 bits: cada malla comparte una caja, que se deshace en las matrices del esqueleto
    lo, hi = todo.min(0) * esc, todo.max(0) * esc
    c0, r0 = (lo + hi) / 2, float((hi - lo).max() / 2 * 1.0001)
    ib = np.tile(np.eye(4), (len(esq.nombres), 1, 1))
    for i, n in enumerate(esq.nombres):
        ib[i, :3, :3] *= r0
        ib[i, :3, 3] = c0 - B[n]
    s.j['skins'].append(dict(name='esqueleto', joints=list(range(len(esq.nombres))), skeleton=0, inverseBindMatrices=s.datos(ib.transpose(0, 2, 1).reshape(-1, 16).astype(np.float32), 'MAT4')))
    raices, mats, grupos = [0], {}, {}
    for p in piezas:
        grupos.setdefault(p['malla'], {}).setdefault((p['mat'], p.get('tinte')), []).append(p)
    for malla, por in grupos.items():
        prims = []
        for (mat, tinte), ps in por.items():
            if (mat, tinte) not in mats:
                mats[mat, tinte] = s.material(mat, tinte)
            o = np.cumsum([0] + [len(p['v']) for p in ps])
            F = np.vstack([p['f'] + a for p, a in zip(ps, o)])
            v = np.vstack([p['v'] for p in ps]) * esc
            W = np.vstack([p['W'] for p in ps])
            q = np.round(W * 255).astype(int)
            q[np.arange(len(q)), q.argmax(1)] += 255 - q.sum(1)
            at = dict(POSITION=s.datos(np.round((v - c0) / r0 * 32767).astype(np.int16), 'VEC3', 34962, True, True),
                      NORMAL=s.datos(np.round(unit(np.vstack([p['n'] for p in ps])) * 127).astype(np.int8), 'VEC3', 34962, True),
                      COLOR_0=s.datos(np.round(np.vstack([color_final(p) for p in ps]) * 65535).astype(np.uint16), 'VEC4', 34962, True),
                      JOINTS_0=s.datos(np.where(q > 0, np.vstack([p['J'] for p in ps]), 0).astype(np.uint8), 'VEC4', 34962), WEIGHTS_0=s.datos(q.astype(np.uint8), 'VEC4', 34962, True))
            prims.append(dict(attributes=at, indices=s.datos(F.ravel().astype(np.uint16 if len(v) < 65535 else np.uint32), 'SCALAR', 34963), material=mats[mat, tinte]))
        s.j['meshes'].append(dict(name=malla, primitives=prims))
        N.append(dict(name=malla, mesh=len(s.j['meshes']) - 1, skin=0))
        raices.append(len(N) - 1)
    s.j['scenes'][0]['nodes'] = raices
    for nom, (f, T) in esq.animaciones().items():
        n = int(round(T * cuadros))
        L = [esq.locales(esq.resolver(f(T * i / n, T))) for i in range(n + 1)]
        ta = s.datos((np.arange(n + 1) * T / n).astype(np.float32), 'SCALAR', limites=True)
        ch, sa = [], []

        def pista(h, que, a, tipo):
            sa.append(dict(input=ta, output=s.datos(a.astype(np.float32), tipo), interpolation='LINEAR'))
            ch.append(dict(sampler=len(sa) - 1, target=dict(node=idx[h], path=que)))
        for h in esq.nombres:
            p = esq.padre[h]
            q = Rotation.from_matrix(np.array([l[h][0] for l in L])).as_quat()
            for i in range(1, len(q)):
                if q[i] @ q[i - 1] < 0:
                    q[i] = -q[i]
            t, k = np.array([l[h][1] for l in L]) * esc, np.array([l[h][2] for l in L])
            if np.abs(q[:, :3]).max() > 1e-5:
                pista(h, 'rotation', q, 'VEC4')
            if np.abs(t - (B[h] - (B[p] if p else 0))).max() > 1e-6:
                pista(h, 'translation', t, 'VEC3')
            if np.abs(k - 1).max() > 1e-5 or h in ('BocaAbierta', 'BocaCerrada'):
                pista(h, 'scale', k, 'VEC3')
        s.j['animations'].append(dict(name=nom, channels=ch, samplers=sa))
    s.guardar(ruta)


def cerrar(v, f):
    """Tapa los agujeros de una malla (mangas, cuello, puntas de pelo) para que el sólido quede lleno."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]).astype(np.int64)
    n = len(v)
    clave = e[:, 0] * n + e[:, 1]
    b = e[~np.isin(clave, e[:, 1] * n + e[:, 0])]
    if not len(b):
        return v, f
    _, g = connected_components(coo_matrix((np.ones(len(b)), (b[:, 0], b[:, 1])), (n, n)), directed=False)
    cual, k = np.unique(g[b[:, 0]], return_inverse=True)
    cuantos = np.bincount(k)
    c = np.stack([np.bincount(k, v[b[:, 0], j]) / cuantos for j in range(3)], 1)
    return np.vstack([v, c]), np.vstack([f, np.stack([b[:, 1], b[:, 0], n + k], 1)])


def _sin_puntas(S):
    """Rellena los toques en diagonal, que dejan bordes imposibles de imprimir."""
    for _ in range(12):
        B = S > .5
        cambio = False
        for u, w in ((0, 1), (0, 2), (1, 2)):
            s = lambda a, b: tuple(slice(a, -1 if a == 0 else None) if e == u else slice(b, -1 if b == 0 else None) if e == w else slice(None) for e in range(3))
            a, b, c, d = B[s(0, 0)], B[s(1, 0)], B[s(0, 1)], B[s(1, 1)]
            x, y = a & d & ~b & ~c, b & c & ~a & ~d
            if x.any() or y.any():
                cambio = True
                S[s(1, 0)] = np.where(x, np.maximum(S[s(1, 0)], .55), S[s(1, 0)])
                S[s(0, 0)] = np.where(y, np.maximum(S[s(0, 0)], .55), S[s(0, 0)])
                B = S > .5
        if not cambio:
            break
    return S


def _llenar(V, F, eje, lo, dim, celda):
    """Qué parte de cada cubito queda dentro, midiendo a lo largo de un eje."""
    u, w = [e for e in range(3) if e != eje]
    corr = np.array([.317, .183])                                             # evita caer justo sobre una arista
    xy = (V[:, [u, w]] - lo[[u, w]]) / celda + corr
    W, H, D = dim[u], dim[w], dim[eje]
    px, tr, pe = fragmentos(xy, F, W, H)
    z = np.clip(((V[:, eje][F[tr]] * pe).sum(1) - lo[eje]) / celda, 0, D - .001)
    a, b, c = (V[F[:, i]] for i in range(3))
    s = np.sign(np.cross(b - a, c - a)[:, eje])[tr]
    k = z.astype(int)
    r = z - k
    E = np.zeros(W * H * (D + 1), np.float32)
    np.add.at(E, px * (D + 1) + k, (-s * (1 - r)).astype(np.float32))         # entra por abajo (+1) y sale por arriba (-1)
    np.add.at(E, px * (D + 1) + k + 1, (-s * r).astype(np.float32))
    S = np.clip(np.cumsum(E.reshape(H, W, D + 1), 2)[..., :D], 0, 1)          # [w, u, eje]
    return np.moveaxis(S, (1, 0, 2), (u, w, eje)), {u: corr[0], w: corr[1]}


def stl(ruta, partes, alto_mm=120, celda_mm=.4, base=True):
    """Une todo en un solo sólido cerrado, con base, listo para imprimir."""
    from scipy import ndimage
    partes = [cerrar(v, f) for v, f in partes]
    V = np.vstack([p[0] for p in partes])
    o = np.cumsum([0] + [len(p[0]) for p in partes])
    F = np.vstack([p[1] + a for p, a in zip(partes, o)])
    esc = alto_mm / (V[:, 1].max() + (.18 if base else 0))
    V = V * esc
    alza, R0, z0 = (.18 * esc, 1.28 * esc, .16 * esc) if base else (0, 0, 0)
    lo, hi = np.minimum(V.min(0), [-R0, -alza, z0 - R0]) - 5 * celda_mm, np.maximum(V.max(0), [R0, 0, z0 + R0]) + 5 * celda_mm
    dim = np.ceil((hi - lo) / celda_mm).astype(int)
    S = 0
    for eje in range(3):
        s, c = _llenar(V, F, eje, lo, dim, celda_mm)
        S = S + ndimage.shift(s, [c.get(e, 0) * -1 for e in range(3)], order=1, mode='constant') / 3
    c = [lo[e] + (np.arange(dim[e]) + .5) * celda_mm for e in range(3)]
    if base:                                                                  # disco con el canto redondeado
        r = np.hypot(c[0][:, None], c[2][None] - z0)
        for i in np.where((c[1] > -alza) & (c[1] < .05 * esc))[0]:
            R = R0 - max(0, c[1][i] + alza * .35) * .6
            S[:, i] = np.maximum(S[:, i], np.clip((R - r) / celda_mm + .5, 0, 1))
    S = ndimage.gaussian_filter(S, .75)
    et, n = ndimage.label(S > .5)                                             # se queda con el cuerpo principal
    if n > 1:
        cual = np.bincount(et.ravel())[1:].argmax() + 1
        S = np.where((et == cual) | (S <= .5), S, .45)
    S = _sin_puntas(S)
    v, f = _redes(.5 - S)
    v = (v + .5) * celda_mm + lo
    v = np.stack([v[:, 0], -v[:, 2], v[:, 1] + alza], 1)                      # Z hacia arriba, apoyado en la cama
    v[:, 2] -= v[:, 2].min()
    d = np.zeros(len(f), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    t = v[f].astype(np.float32)
    d['v'], d['n'] = t, unit(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    with open(ruta, 'wb') as s:
        s.write(b'Crea tu skin 3D'.ljust(80, b' ') + struct.pack('<I', len(f)) + d.tobytes())
    return v.max(0) - v.min(0), len(f)


def visor(ruta, cfg, modelo):
    """Página con el modelo adentro: se abre en cualquier navegador con internet."""
    aqui = os.path.dirname(os.path.abspath(__file__))
    t = open(os.path.join(aqui, '..', 'assets', 'visor.html'), encoding='utf-8').read()
    d = base64.b64encode(open(modelo, 'rb').read()).decode()
    limpio = lambda x: str(x).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    a = cfg['ropa']['arriba']
    info = dict(fondo=cfg['fondo'], contra=contraluz(cfg['fondo']), colores=[[x, compensar(x)] for x in list(dict.fromkeys([a['color'], '#25222f', '#f3eee6', '#c4243b', '#2a58c9', '#15805a', '#f2b01e']))[:7]])
    t = t.replace('__NOMBRE__', limpio(cfg['nombre'])).replace('__CREDITO__', f'<p>{limpio(cfg["credito"])}</p>' if cfg['credito'] else '').replace('__FONDO__', cfg['fondo']).replace('"__INFO__"', json.dumps(info).replace('<', '\\u003c')).replace('__MODELO__', d)
    open(ruta, 'w', encoding='utf-8').write(t)
