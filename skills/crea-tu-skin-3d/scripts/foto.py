"""Cámara de fotos sin tarjeta gráfica: dibuja las mallas con numpy, con luces y sombras parecidas a las del visor."""
import numpy as np
from PIL import Image
from malla import unit, rgb, suave, ry, contraluz

BRILLO = dict(piel=(.56, .5), pelo=(.46, .8), ojos=(.12, 1.), boca=(.6, .3), tela=(.95, .12), liso=(.45, .6), metal=(.25, 1.4), luz=(1., 0.))

EXPOSICION = 1.32
RELLENO = np.array([.95, .92, .92])


def fragmentos(xy, F, W, H, cara=0):
    """Qué píxeles toca cada triángulo: (píxel, triángulo, pesos). cara=1 o -1 deja solo los que miran a cámara."""
    xy = xy.astype(np.float32)
    a, b, c = xy[F[:, 0]], xy[F[:, 1]], xy[F[:, 2]]
    mn = np.ceil(np.minimum(np.minimum(a, b), c) - .5).astype(int)
    mx = np.floor(np.maximum(np.maximum(a, b), c) - .5).astype(int)
    mn = np.maximum(mn, 0).astype(np.int32)
    mx = np.minimum(mx, [W - 1, H - 1])
    e1, e2 = b - a, c - a
    area = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    lado = (mx - mn + 1)
    ok = (lado > 0).all(1) & (np.abs(area) > 1e-7)
    if cara:
        ok &= area * cara > 0
    tam = lado.max(1)
    pix, tri, pesos = [], [], []
    s, antes = 1, 0
    while antes < max(W, H):
        sel = np.where(ok & (tam > antes) & (tam <= s))[0]
        if len(sel):
            o = np.stack(np.meshgrid(np.arange(s, dtype=np.int32), np.arange(s, dtype=np.int32), indexing='xy'), -1).reshape(-1, 2)
            por = max(1, 3000000 // len(o))
            for i in range(0, len(sel), por):
                t = sel[i:i + por]
                q = mn[t][:, None] + o
                d = q.astype(np.float32) + np.float32(.5) - a[t][:, None]
                w1 = (d[..., 0] * e2[t][:, None, 1] - d[..., 1] * e2[t][:, None, 0]) / area[t][:, None]
                w2 = (e1[t][:, None, 0] * d[..., 1] - e1[t][:, None, 1] * d[..., 0]) / area[t][:, None]
                k = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6) & (q <= mx[t][:, None]).all(-1)
                pix.append((q[..., 1] * W + q[..., 0])[k])
                tri.append(np.broadcast_to(t[:, None], k.shape)[k])
                pesos.append(np.stack([1 - w1[k] - w2[k], w1[k], w2[k]], 1))
        antes, s = s, s * 2
    if not pix:
        return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
    return np.concatenate(pix), np.concatenate(tri), np.vstack(pesos)


def _primero(pix, z):
    """De todo lo que cae en cada píxel, lo más cercano."""
    if not len(pix):
        return np.zeros(0, int)
    lo, hi = z.min(), z.max()
    o = np.argsort(pix + (z - lo) / (hi - lo + 1e-9) * .999, kind='stable')
    p = pix[o]
    return o[np.r_[True, p[1:] != p[:-1]]]


def camara(ojo, mira, angulo, W, H):
    ojo, mira = np.asarray(ojo, float), np.asarray(mira, float)
    w = unit(ojo - mira)
    u = unit(np.cross([0, 1., 0], w))
    v = np.cross(w, u)
    f = H / 2 / np.tan(np.radians(angulo) / 2)

    def proyectar(p):
        q = p - ojo
        z = -(q @ w)
        return np.stack([W / 2 + f * (q @ u) / z, H / 2 - f * (q @ v) / z], 1), z
    return proyectar, ojo


def neutral(c):
    """Mapa de tonos neutro (el mismo que usa three.js)."""
    x = c.min(1)
    off = np.where(x < .08, x - 6.25 * x * x, .04)
    c = c - off[:, None]
    p = c.max(1)
    ini, des = .8 - .04, .15
    d = 1 - ini
    nuevo = 1 - d * d / (p + d - ini)
    g = 1 - 1 / (des * (p - nuevo) + 1)
    alto = p >= ini
    k = np.where(alto, nuevo / np.maximum(p, 1e-6), 1)
    out = c * k[:, None]
    return np.where(alto[:, None], out * (1 - g[:, None]) + nuevo[:, None] * g[:, None], out)


def sombra(V, F, N, luz, puntos, normal, res=800):
    """Cuánta luz llega a cada punto (0 a 1), con borde suave."""
    d = unit(luz)
    u = unit(np.cross([0, 1., 0], d))
    v = np.cross(d, u)
    c = np.stack([V @ u, V @ v], 1)
    lo, hi = c.min(0) - .1, c.max(0) + .1
    esc = res / (hi - lo).max()
    W, H = np.ceil((hi - lo) * esc).astype(int) + 1
    px, tr, pe = fragmentos((c - lo) * esc, F, W, H, 1)
    z = -(V @ d)
    zz = (z[F[tr]] * pe).sum(1)
    k = _primero(px, zz)
    mapa = np.full(W * H, 1e9)
    mapa[px[k]] = zz[k]
    q = puntos + normal * .035
    s = (np.stack([q @ u, q @ v], 1) - lo) * esc
    prof = -(q @ d) - .02
    tot = np.zeros(len(q))
    M = [(np.sqrt((i + .5) / 20) * np.cos(i * 2.4), np.sqrt((i + .5) / 20) * np.sin(i * 2.4)) for i in range(20)]
    for a, b in M:
        i = np.clip((s[:, 0] + a * esc * .055).astype(int), 0, W - 1)
        j = np.clip((s[:, 1] + b * esc * .055).astype(int), 0, H - 1)
        tot += prof <= mapa[j * W + i]
    return tot / len(M)


def foto(partes, W, H, ojo, mira, angulo=26, fondo='#35205a', piso=True, nitidez=2, luces=0., sin_fondo=False):
    """partes: lista de (v, n, f, c, ao, clase). luces: giro de las luces en radianes.
    Devuelve una imagen; con sin_fondo=True, también la versión con fondo transparente."""
    gira = ry(luces)
    W, H = W * nitidez, H * nitidez
    V = np.vstack([p[0] for p in partes])
    N = np.vstack([p[1] for p in partes])
    C = np.vstack([p[3] for p in partes])
    A = np.concatenate([p[4] for p in partes])
    o = np.cumsum([0] + [len(p[0]) for p in partes])
    F = np.vstack([p[2] + a for p, a in zip(partes, o)])
    clase = np.concatenate([np.full(len(p[2]), i) for i, p in enumerate(partes)])
    proy, ojo = camara(ojo, mira, angulo, W, H)
    xy, z = proy(V)
    px, tr, pe = fragmentos(xy, F, W, H, -1)
    w = pe / z[F[tr]]
    zz = 1 / w.sum(1)
    k = _primero(px, zz)
    px, tr, w = px[k], tr[k], w[k] * zz[k][:, None]
    I = F[tr]
    P = (V[I] * w[..., None]).sum(1)
    n = unit((N[I] * w[..., None]).sum(1))
    col = (C[I] * w[..., None]).sum(1)
    ao = np.clip((A[I] * w).sum(1), 0, 1)
    vista = unit(ojo - P)
    n = np.where(((n * vista).sum(1) < -.15)[:, None], -n, n)
    mat = np.array([BRILLO.get(p[5], BRILLO['liso']) for p in partes])[clase[tr]]
    piel = np.array([p[5] == 'piel' for p in partes])[clase[tr]]
    atras = contraluz(fondo)
    clave, contra = gira @ unit([-4.5, 9, 10]), gira @ unit([6, 6, -8])
    s = sombra(V, F, N, clave, P, n)
    nl = (n @ clave)
    dif = np.where(piel[:, None], np.clip((nl[:, None] + [.30, .17, .12]) / (1 + np.array([.30, .17, .12])) ** 2, 0, 1), np.maximum(nl, 0)[:, None])
    s2 = np.where(piel, .34 + .66 * s, .28 + .72 * s)[:, None]                         # la sombra no llega a negro
    luz = dif * s2 * rgb('#ffe2c0') * 2.7 + np.maximum(n @ contra, 0)[:, None] * rgb(atras) * 2.1
    h = (n[:, 1] * .5 + .5)[:, None]
    luz = luz + (rgb('#e6dcff') * h + rgb('#8a5160') * (1 - h)) * 1.5
    oc = np.where(piel[:, None], (.22 + .78 * ao)[:, None] ** [.80, .98, 1.06], ((.20 + .80 * ao) ** 1.05)[:, None])
    luz = luz + piel[:, None] * RELLENO                                                  # luz pareja en la piel: la cara no se va a oscuro del lado de la sombra
    c = col * oc * luz / np.pi
    tela = np.array([p[5] == 'tela' for p in partes])[clase[tr]]                      # pelusa: la tela oscura no se ve como un hueco negro
    pelusa = (.10 + .90 * (1 - np.clip((n * vista).sum(1), 0, 1)) ** 2.2) * tela * ao
    c = c + pelusa[:, None] * (luz / np.pi) * (.022 + .10 * col)

    def reflejo(L, color, fuerza, sh):
        m = unit(L + vista)
        a2 = mat[:, 0] ** 4
        nh, nv, l = np.clip((n * m).sum(1), 0, 1), np.clip((n * vista).sum(1), .02, 1), np.clip(n @ L, 0, 1)
        d = a2 / (np.pi * (nh * nh * (a2 - 1) + 1) ** 2)
        g = .5 / np.maximum(l * np.sqrt(nv * nv * (1 - a2) + a2) + nv * np.sqrt(l * l * (1 - a2) + a2), 1e-4)
        fr = .04 + .96 * (1 - np.clip((vista * m).sum(1), 0, 1)) ** 5
        return (np.minimum(d * g, 60) * fr * l * fuerza * mat[:, 1] * sh * ao * ao)[:, None] * rgb(color)
    c = c + reflejo(clave, '#ffe2c0', 2.7, s) + reflejo(contra, atras, 2.1, 1)
    r = 2 * (n * vista).sum(1)[:, None] * n - vista                                   # cajas de luz, para el brillo
    caja = suave(.80, .97, r @ (gira @ unit([-4, 5, 5]))) * 1.3 + suave(.85, .98, r @ (gira @ unit([5, 2, 3]))) * .4
    c = c + (caja * (1 - mat[:, 0]) ** 1.5 * .10 * mat[:, 1] * ao)[:, None]
    plana = np.array([p[5] == 'luz' for p in partes])[clase[tr]]
    c = np.where(plana[:, None], col, neutral(c * EXPOSICION))
    # fondo con un resplandor y sombra en el piso
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx / W - .5) / .72) ** 2 + ((yy / H - .45) / .62) ** 2).ravel()
    base = rgb(fondo)
    img = base * (1.22 - .72 * np.clip(d, 0, 1) ** 1.3)[:, None]
    if piso:
        img = _piso(img, W, H, ojo, mira, angulo, V, F, N, clave, fondo)
    img[px] = c
    pantalla = lambda x: np.where(np.clip(x, 0, 1) <= .0031308, np.clip(x, 0, 1) * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - .055)
    im = Image.fromarray((pantalla(img).reshape(H, W, 3) * 255 + .5).astype(np.uint8))
    im = im.resize((W // nitidez, H // nitidez), Image.LANCZOS) if nitidez > 1 else im
    if not sin_fondo:
        return im
    q = np.zeros((H * W, 4))
    q[px, :3], q[px, 3] = pantalla(c), 1
    q = q.reshape(H // nitidez, nitidez, W // nitidez, nitidez, 4).mean((1, 3))
    q[..., :3] /= np.maximum(q[..., 3:], 1e-6)
    return im, Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')


def _piso(img, W, H, ojo, mira, angulo, V, F, N, clave, fondo):
    """Tarima redonda con la sombra del personaje."""
    ojo, mira = np.asarray(ojo, float), np.asarray(mira, float)
    w = unit(ojo - mira)
    u = unit(np.cross([0, 1., 0], w))
    v = np.cross(w, u)
    f = H / 2 / np.tan(np.radians(angulo) / 2)
    yy, xx = np.mgrid[0:H, 0:W]
    d = u * ((xx.ravel() + .5 - W / 2) / f)[:, None] - v * ((yy.ravel() + .5 - H / 2) / f)[:, None] - w
    t = -ojo[1] / np.minimum(d[:, 1], -1e-6)
    p = ojo + d * t[:, None]
    r = np.hypot(p[:, 0], p[:, 2])
    k = np.where((d[:, 1] < 0) & (r < 2.6))[0]
    if not len(k):
        return img
    q = p[k]
    q[:, 1] = 0
    s = sombra(V, F, N, clave, q, np.tile([0, 1., 0], (len(q), 1)))
    contacto = np.minimum(1, np.minimum(np.hypot(q[:, 0] - .4, (q[:, 2] - .16) / 1.6), np.hypot(q[:, 0] + .4, (q[:, 2] - .16) / 1.6)) / .55)
    luz = (.45 + .55 * s) * (.55 + .45 * contacto)
    col = np.clip(rgb(fondo) * 1.9 + .02, 0, 1) * luz[:, None]
    borde = (1 - suave(2.45, 2.55, r[k]))[:, None]
    img[k] = img[k] * (1 - borde) + col * borde
    return img
