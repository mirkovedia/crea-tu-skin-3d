"""Geometría básica: vectores, formas implícitas y mallas. Solo necesita numpy.

Una malla es un diccionario: v (puntos), n (normales), f (triángulos) y c (color lineal por punto).
Ejes: X a la izquierda del personaje, Y hacia arriba, Z hacia adelante. El personaje mide unas 6.4 unidades.
"""
import math
import numpy as np

PI = math.pi


# ---------- vectores y colores ----------
def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def suave(a, b, x):
    """0 en a, 1 en b, con entrada y salida suaves."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rgb(hexa):
    """'#rrggbb' -> rojo, verde y azul lineales."""
    h = hexa.lstrip('#')
    c = np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def a_hex(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    s = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    return '#%02x%02x%02x' % tuple(int(round(x * 255)) for x in s)


def tono(hexa, otro, k):
    """Mezcla dos colores: k=0 deja el primero, k=1 el segundo."""
    return a_hex(rgb(hexa) * (1 - k) + rgb(otro) * k)


def tinte(c, color, k):
    k = np.asarray(k, float)[:, None]
    return c * (1 - k) + rgb(color) * k


def rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot(x=0, y=0, z=0):
    return rx(x) @ ry(y) @ rz(z)


def azar(n):
    """Número fijo entre 0 y 1 para cada semilla: el mismo personaje sale igual siempre."""
    b = 24634.6345 * math.sin(91.7 * n + 47.3)
    return b - math.floor(b)


# ---------- formas implícitas: negativas adentro ----------
def capsula(p, a, b, ra, rb=None):
    a, b = np.asarray(a, float), np.asarray(b, float)
    e = b - a
    h = np.clip((p - a) @ e / max(e @ e, 1e-12), 0, 1)
    return np.linalg.norm(p - a - h[:, None] * e, axis=1) - (ra if rb is None else ra + (rb - ra) * h)


def elipsoide(p, r):
    r = np.asarray(r, float)
    k0 = np.linalg.norm(p / r, axis=1)
    k1 = np.linalg.norm(p / (r * r), axis=1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def caja(p, medio, radio):
    q = np.abs(p) - np.asarray(medio, float) + radio
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - radio


def unir(a, b, k=0.):
    """Unión; k redondea el encuentro."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25


def cortar(a, b, k=0.):
    """Lo común de a y b (para restar b, usar -b)."""
    return -unir(-a, -b, k)


def gradiente(f, v, e=1.5e-3):
    g = np.empty_like(v)
    for k in range(3):
        d = np.zeros(3)
        d[k] = e
        g[:, k] = (f(v + d) - f(v - d)) / (2 * e)
    return g


def implicita(f, lo, hi, paso, pegar=3):
    """Malla de la superficie f=0 dentro de una caja (surface nets), pegada a la forma exacta."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    n = np.ceil((hi - lo) / paso).astype(int) + 1
    ejes = [lo[k] + paso * np.arange(n[k]) for k in range(3)]
    val = np.empty(n)
    for i in range(0, n[0], 12):
        g = np.stack(np.meshgrid(ejes[0][i:i + 12], ejes[1], ejes[2], indexing='ij'), -1)
        val[i:i + 12] = f(g.reshape(-1, 3)).reshape(g.shape[:3])
    v, caras = _redes(val)
    v = lo + v * paso
    for _ in range(pegar):
        g = gradiente(f, v)
        v = v - g * (f(v) / np.maximum((g * g).sum(1), .05))[:, None] * .9
    return dict(v=v, n=unit(gradiente(f, v)), f=caras)


def _redes(val):
    n = val.shape
    dentro = val < 0
    c = sum(dentro[i:n[0] - 1 + i, j:n[1] - 1 + j, k:n[2] - 1 + k].astype(np.int8)
            for i in (0, 1) for j in (0, 1) for k in (0, 1))
    activa = (c > 0) & (c < 8)
    ids = np.full(activa.shape, -1)
    ids[activa] = np.arange(activa.sum())
    celda = np.argwhere(activa)
    suma, m = np.zeros((len(celda), 3)), np.zeros(len(celda))
    for eje in range(3):
        u, w = [e for e in range(3) if e != eje]
        for a in (0, 1):
            for b in (0, 1):
                A = celda.copy()
                A[:, u] += a
                A[:, w] += b
                B = A.copy()
                B[:, eje] += 1
                va, vb = val[tuple(A.T)], val[tuple(B.T)]
                cruza = (va < 0) != (vb < 0)
                q = A.astype(float)
                q[:, eje] += np.where(cruza, va / np.where(va == vb, 1, va - vb), 0)
                suma[cruza] += q[cruza]
                m += cruza
    caras = []
    for eje in range(3):
        u, w = (eje + 1) % 3, (eje + 2) % 3
        s0, s1 = [slice(None)] * 3, [slice(None)] * 3
        s0[eje], s1[eje] = slice(0, n[eje] - 1), slice(1, n[eje])
        a, b = dentro[tuple(s0)], dentro[tuple(s1)]
        E = np.argwhere(a != b)
        E = E[(E[:, u] > 0) & (E[:, w] > 0) & (E[:, u] < n[u] - 1) & (E[:, w] < n[w] - 1)]

        def vecina(du, dw):
            q = E.copy()
            q[:, u] -= du
            q[:, w] -= dw
            return ids[tuple(q.T)]
        Q = np.stack([vecina(1, 1), vecina(0, 1), vecina(0, 0), vecina(1, 0)], 1)
        sale = a[tuple(E.T)]
        Q[~sale] = Q[~sale][:, ::-1]
        caras += [Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]
    return suma / m[:, None], np.vstack(caras)


# ---------- mallas hechas con curvas ----------
def normales(v, f):
    n = np.zeros_like(v)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    cr = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, f[:, k], cr)
    return unit(n)


def rejilla(filas, lados):
    """Triángulos de un tubo de (filas+1) anillos con 'lados' puntos cada uno."""
    i, j = np.meshgrid(np.arange(filas), np.arange(lados), indexing='ij')
    k = (j + 1) % lados
    a, b, c, d = i * lados + j, i * lados + k, (i + 1) * lados + k, (i + 1) * lados + j
    return np.vstack([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])


def curva(puntos, t):
    """Curva suave que pasa por todos los puntos; t entre 0 y 1."""
    P = np.asarray(puntos, float)
    L = len(P)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    x = np.clip(np.asarray(t, float), 0, 1) * (L - 1)
    i = np.minimum(x.astype(int), L - 2)
    w = (x - i)[:, None]
    p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
    return .5 * (2 * p1 + (p2 - p0) * w + (2 * p0 - 5 * p1 + 4 * p2 - p3) * w ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * w ** 3)


def parejo(puntos, n):
    """n+1 puntos a la misma distancia sobre la curva."""
    q = curva(puntos, np.linspace(0, 1, 160))
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    s = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(s, d, q[:, k]) for k in range(3)], 1)


def tubo(C, radio, lados=12, arriba=(.3, .1, 1), aplanar=1.):
    """Tubo cerrado sobre la curva C; radio puede ser un número o uno por punto."""
    C = np.asarray(C, float)
    n = len(C)
    r = np.broadcast_to(np.asarray(radio, float), (n,))
    T = unit(np.gradient(C, axis=0))
    S = unit(np.cross(T, np.broadcast_to(unit(np.asarray(arriba, float)), (n, 3))))
    U = np.cross(S, T)
    a = np.linspace(0, 2 * PI, lados, endpoint=False)
    d = S[:, None] * np.cos(a)[None, :, None] + U[:, None] * np.sin(a)[None, :, None] * aplanar
    v = (C[:, None] + d * r[:, None, None]).reshape(-1, 3)
    f = rejilla(n - 1, lados)
    k = np.arange(lados)
    j = (k + 1) % lados
    o = (n - 1) * lados
    f = np.vstack([f, np.stack([np.full(lados, n * lados), j, k], 1), np.stack([np.full(lados, n * lados + 1), o + k, o + j], 1)])
    v = np.vstack([v, C[:1], C[-1:]])
    return orientar(v, f)


def orientar(v, f):
    """Corrige el sentido de los triángulos para que las normales miren hacia afuera."""
    p = v[f]
    if np.einsum('ij,ij->i', np.cross(p[:, 0], p[:, 1]), p[:, 2]).sum() < 0:
        f = f[:, ::-1]
    return dict(v=v, n=normales(v, f), f=f)


def fino(puntos, radio, puntas=.35, filas=28, lados=12, aplanar=1.):
    """Trazo con puntas redondeadas: cejas, pestañas, labios, bigote."""
    C = parejo(puntos, filas)
    t = np.linspace(0, 1, filas + 1)
    w = puntas + (1 - puntas) * np.sin(t * PI) ** .6
    fin = np.sqrt(np.clip(1 - np.clip(np.abs(t - .5) * 2 - .92, 0, 1) ** 2 / .08 ** 2, .03, 1))
    return tubo(C, radio * w * fin, lados, aplanar=aplanar)


def torno(perfil, lados=48, ex=1., ez=1.):
    """Gira un perfil (radio, altura), de abajo hacia arriba."""
    P = np.asarray(perfil, float)
    a = np.linspace(0, 2 * PI, lados, endpoint=False)
    v = np.stack([P[:, 0, None] * np.sin(a) * ex, np.repeat(P[:, 1, None], lados, 1), P[:, 0, None] * np.cos(a) * ez], -1).reshape(-1, 3)
    f = rejilla(len(P) - 1, lados)
    p = v[f]
    f = f[np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-10]
    m = orientar(v, f)
    _, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True)     # el polo son muchos puntos juntos: comparten normal
    inv = inv.ravel()
    s = np.zeros((inv.max() + 1, 3))
    np.add.at(s, inv, m['n'])
    m['n'] = unit(s)[inv]
    return m


def bola(r, lados=28, filas=18):
    a = np.linspace(0, PI, filas + 1)
    r = np.broadcast_to(np.asarray(r, float), (3,))
    m = torno(np.stack([np.sin(a), -np.cos(a)], 1), lados)
    return dict(v=m['v'] * r, n=unit(m['v'] / r), f=m['f'])


def capsula_malla(a, b, ra, rb=None, lados=24, filas=8):
    """Cápsula entre dos puntos, con un radio en cada punta."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    rb = ra if rb is None else rb
    L = np.linalg.norm(b - a)
    q = np.linspace(0, PI / 2, filas)
    P = np.vstack([np.stack([np.sin(q) * ra, -np.cos(q) * ra], 1), np.stack([np.cos(q) * rb, L + np.sin(q) * rb], 1)])
    y = unit(b - a)
    x = unit(np.cross(y, [0, 0, 1.]) if abs(y[2]) < .9 else np.cross(y, [1., 0, 0]))
    return poner(torno(P, lados), np.stack([x, y, np.cross(x, y)], 1), a)


def anillo(R, r, lados=40, seccion=12, desde=0., hasta=2 * PI):
    """Aro en el plano XY."""
    cerrado = abs(hasta - desde - 2 * PI) < 1e-6
    a = np.linspace(desde, hasta, lados, endpoint=not cerrado)
    if not cerrado:
        return tubo(np.stack([np.cos(a) * R, np.sin(a) * R, 0 * a], 1), r, seccion, (0, 0, 1))
    b = np.linspace(0, 2 * PI, seccion, endpoint=False)
    A, B = np.meshgrid(a, b, indexing='ij')
    v = np.stack([(R + r * np.cos(B)) * np.cos(A), (R + r * np.cos(B)) * np.sin(A), r * np.sin(B)], -1).reshape(-1, 3)
    f = rejilla(lados - 1, seccion)
    k = np.arange(seccion)
    j = (k + 1) % seccion
    o = (lados - 1) * seccion
    f = np.vstack([f, np.stack([o + k, o + j, j], 1), np.stack([o + k, j, k], 1)])
    return orientar(v, f)


# ---------- juntar, mover y pintar ----------
def poner(m, R=None, c=(0, 0, 0)):
    m = dict(m)
    if R is not None:
        m['v'], m['n'] = m['v'] @ R.T, m['n'] @ R.T
    m['v'] = m['v'] + np.asarray(c, float)
    return m


def lamina(P, grosor):
    """Hoja cerrada, con grosor, a partir de una grilla de puntos (filas, columnas, 3)."""
    n = unit(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))) * grosor / 2
    aro = np.concatenate([P + n, (P - n)[:, ::-1]], 1)
    m, k = aro.shape[:2]
    j = np.arange(k // 2 - 1)
    tapa = lambda o: [np.stack([o + j, o + j + 1, o + k - 1 - j], 1), np.stack([o + j + 1, o + k - 2 - j, o + k - 1 - j], 1)]
    f = np.vstack([rejilla(m - 1, k)] + [q[:, ::-1] for q in tapa(0)] + tapa((m - 1) * k))
    v = aro.reshape(-1, 3)
    if np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0:                # que mire hacia afuera
        f = f[:, ::-1]
    return dict(v=v, n=normales(v, f), f=f)


def espejo(m):
    m = dict(m)
    m['v'], m['n'], m['f'] = m['v'] * [-1, 1, 1], m['n'] * [-1, 1, 1], m['f'][:, ::-1]
    return m


def pintar(m, color):
    m = dict(m)
    m['c'] = np.tile(rgb(color), (len(m['v']), 1))
    return m


def juntar(*ms):
    ms = [m for m in ms if m is not None and len(m['v'])]
    o = np.cumsum([0] + [len(m['v']) for m in ms])
    r = dict(v=np.vstack([m['v'] for m in ms]), n=np.vstack([m['n'] for m in ms]), f=np.vstack([m['f'] + a for m, a in zip(ms, o)]))
    if all('c' in m for m in ms):
        r['c'] = np.vstack([m['c'] for m in ms])
    return r


# ---------- dibujos en relieve ----------
def polilinea(P):
    """Distancia a un contorno cerrado (n,2): negativa adentro."""
    a, b = np.asarray(P, float), np.roll(np.asarray(P, float), -1, 0)

    def f(p):
        d, dentro = np.full(len(p), 1e9), np.zeros(len(p), bool)
        for u, v in zip(a, b):
            e, q = v - u, p - u
            h = np.clip((q @ e) / max(e @ e, 1e-12), 0, 1)
            d = np.minimum(d, np.linalg.norm(q - h[:, None] * e, axis=1))
            c = ((u[1] <= p[:, 1]) != (v[1] <= p[:, 1])) & (p[:, 0] < (v[0] - u[0]) * (p[:, 1] - u[1]) / (v[1] - u[1] + 1e-15) + u[0])
            dentro ^= c
        return np.where(dentro, -d, d)
    return f


def relieve(f2, lo, hi, paso, grosor, lugar, borde=.012):
    """Dibujo plano f2(x,y) convertido en una lámina de borde suave, apoyada sobre lugar(x,y) -> (punto, normal)."""
    m = implicita(lambda p: cortar(f2(p[:, :2]), np.abs(p[:, 2]) - grosor, borde), (*lo, -grosor - 2 * paso), (*hi, grosor + 2 * paso), paso, 2)
    x, y, z = m['v'].T
    p, n = lugar(x, y)
    e = 1e-3
    px, py = (lugar(x + e, y)[0] - p) / e, (lugar(x, y + e)[0] - p) / e
    k = unit(np.cross(px, py))
    a, b = unit(np.cross(py, k)), unit(np.cross(k, px))
    return dict(v=p + n * z[:, None], n=unit(a * m['n'][:, :1] + b * m['n'][:, 1:2] + n * m['n'][:, 2:3]), f=m['f'])




LUZ_FRENTE = np.array([1.06, .90, .84])                                      # cuánta luz recibe lo que está de frente
LUZ_CARA = np.array([1.24, 1.08, 1.05])                                      # y la piel, en promedio entre el lado con luz y el de sombra


def compensar(hexa, piel=False):
    """Color de material que, con las luces y el mapa de tonos del visor, se ve como el color pedido."""
    c = rgb(hexa)
    m = c.min()
    m2 = m + .04 if m >= .04 else math.sqrt(m / 6.25)
    return a_hex(np.minimum((c + m2 - m) / (LUZ_CARA if piel else LUZ_FRENTE), .97))


def contraluz(fondo):
    """Color de la luz de atrás, sacado del fondo."""
    b = rgb(fondo)
    return a_hex(.42 * b / max(b.max(), 1e-4) + .58)


# ---------- sombra suave de los rincones ----------
def rincones(v, n, nube, radio, celda=.05, rayos=22):
    """1 = al aire libre, 0 = metido en un rincón. 'nube' son los puntos de todo lo que hace sombra."""
    lo = nube.min(0) - radio - 2 * celda
    dim = np.ceil((nube.max(0) + radio + 2 * celda - lo) / celda).astype(int) + 2
    G = np.zeros(dim, np.float32)
    G[tuple(((nube - lo) / celda).astype(int).T)] = 1
    for e in range(3):
        G = np.minimum(1, G + .5 * (np.roll(G, 1, e) + np.roll(G, -1, e)))
    k = np.arange(rayos) + .5
    r = np.sqrt(k / rayos) * .94
    D = np.stack([r * np.cos(k * 2.399963), r * np.sin(k * 2.399963), np.sqrt(1 - r * r)], 1)
    a = np.where(np.abs(n[:, [2]]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    t = unit(np.cross(a, n))
    b = np.cross(n, t)
    giro = np.array([.0]) + 6.283 * np.modf(np.abs(np.sin(np.arange(len(v)) * 12.9898) * 43758.5453))[0]
    c, s = np.cos(giro)[:, None], np.sin(giro)[:, None]
    t, b = t * c + b * s, b * c - t * s
    p0, suma = (v + n * 1.5 * celda - lo) / celda, np.zeros(len(v))
    pasos = np.geomspace(max(1.1 * celda, radio * .12), radio * .92, 5)
    for d in D:
        w = (t * d[0] + b * d[1] + n * d[2]) / celda
        toque = np.zeros(len(v))
        for x in pasos:
            i = np.clip((p0 + w * x).astype(int), 0, dim - 1)
            toque = np.maximum(toque, G[i[:, 0], i[:, 1], i[:, 2]] * (1 - x / radio) ** .7)
        suma += toque
    return 1 - suma / rayos


def alisar(m, a, veces=3):
    """Promedia un valor con los puntos vecinos."""
    f = m['f']
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.vstack([e, e[:, ::-1]])
    c = np.maximum(np.bincount(e[:, 0], minlength=len(a)), 1)
    for _ in range(veces):
        a = .5 * a + .5 * np.bincount(e[:, 0], a[e[:, 1]], minlength=len(a)) / c
    return a
