"""Cabeza, cara, pelo y accesorios de la cabeza. El origen es el centro de la cabeza, que mide cerca de 1 de radio."""
import math
import numpy as np
import malla as g
from malla import PI, unit, suave, rgb, tono, tinte, azar

FORMAS = {                      # ancho, alto, cuánto se afina hacia el mentón, qué tan cuadrada es abajo
    'redonda': (.92, 1.00, .12, 2.9), 'ovalada': (.875, 1.05, .20, 2.6), 'cuadrada': (.92, 1.02, .03, 3.8),
    'alargada': (.85, 1.10, .14, 2.9), 'corazon': (.92, 1.02, .30, 2.5)}


LARGOS = ('largo', 'melena', 'rizado_largo', 'rastas', 'cola', 'trenzas')
TAPAN = ('largo', 'melena', 'afro', 'rizado', 'rizado_largo', 'rastas')          # peinados que cubren las orejas


def hacia(az, polar):
    """Dirección desde el centro: az=0 es el frente; polar=0 es la coronilla."""
    az, polar = np.broadcast_arrays(np.asarray(az, float), np.asarray(polar, float))
    return np.stack([np.sin(polar) * np.sin(az), np.cos(polar), np.sin(polar) * np.cos(az)], -1)


def nacimiento(az, frente=0.):
    """Hasta dónde baja el pelo en cada dirección (ángulo desde la coronilla)."""
    b = (np.cos(az) + 1) / 2
    return np.radians(122 + (52 - frente - 122) * b ** .8 + 9 * np.abs(np.sin(az)))


class Cabeza:
    def __init__(s, cfg):
        s.cfg = cfg
        s.ax, s.alto, s.fino, s.p = FORMAS[cfg['cara']['forma']]
        s.piel = cfg['piel']
        ac = cfg['accesorios']
        s.degradado = cfg['pelo']['lados'] == 'degradado'
        s.cubre = next((k for k in ('velo', 'gorro', 'gorra', 'sombrero') if ac[k]), None)
        s.boca = s.frente(0, -.42 * s.alto, 0)                       # centro de la boca abierta

    # ---------- forma ----------
    def _q(s, y):
        f = np.clip(-y, 0, .999)
        return np.sqrt((1 - f ** s.p) / (1 - f * f)) * (1 - s.fino * f * f)

    def H(s, d):
        """Dirección -> punto sobre la cabeza."""
        d = np.asarray(d, float)
        x, y, z = d[..., 0], d[..., 1], d[..., 2]
        q = s._q(y)
        return np.stack([s.ax * x * q, y * np.where(y < 0, .99 * s.alto, 1.04), z * np.where(z > 0, .88, .93) * q], -1)

    def f(s, p):
        """Negativo dentro de la cabeza."""
        y = p[:, 1] / np.where(p[:, 1] < 0, .99 * s.alto, 1.04)
        q = s._q(y)
        return (np.sqrt((p[:, 0] / (s.ax * q)) ** 2 + (p[:, 2] / (np.where(p[:, 2] > 0, .88, .93) * q)) ** 2 + y * y) - 1) * .9

    def frente(s, x, y, d=0.):
        """Punto de la cara visto de frente, separado d de la piel."""
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        yy = y / np.where(y < 0, .99 * s.alto, 1.04)
        q = s._q(yy)
        return np.stack([x, y, .88 * q * np.sqrt(np.clip(1 - yy * yy - (x / (s.ax * q)) ** 2, 0, None)) + d], -1)

    def sobre_cara(s, y0, d):
        """Lugar para apoyar dibujos sobre la cara."""
        def lugar(x, y):
            e = 2e-3
            a = s.frente(x + e, y + y0) - s.frente(x - e, y + y0)
            b = s.frente(x, y + y0 + e) - s.frente(x, y + y0 - e)
            n = unit(np.cross(a, b))
            return s.frente(x, y + y0) + n * d, n
        return lugar

    # ---------- piel ----------
    def cabeza(s):
        c = s.cfg
        nt, na = c['nariz']['tamano'], c['nariz']['ancho']
        oreja = c['orejas']
        centro = s.frente(0, -.24, -.02)

        def nariz(p):
            q = (p - centro) / nt
            e = q[:, 1]
            k = np.maximum(e / .33, 0)
            hx = .175 * na * (1 - .6 * suave(.05, .75, k))
            hz = .17 * (1 - .62 * suave(.1, .85, k))
            return (np.sqrt((q[:, 0] / hx) ** 2 + (e / np.where(e > 0, .33, .115)) ** 2 + (q[:, 2] / hz) ** 2) - 1) * .13 * nt

        R = g.rot(0, -.35, -.12)
        o1, o2 = np.array([s.ax + .025, -.14, -.02]), np.array([s.ax + .11, -.125, .045])

        def piel(p):
            d = g.unir(s.f(p), nariz(p), .048)
            if s.cubre == 'velo':
                return d
            q = p * [1, 1, 1]
            q[:, 0] = np.abs(q[:, 0])
            a = g.elipsoide((q - o1) @ R / oreja, (.105, .262, .188)) * oreja
            b = g.elipsoide((q - o2) @ R / oreja, (.070, .165, .108)) * oreja
            return g.unir(d, g.cortar(a, -b, .045), .035)

        m = g.implicita(piel, (-1.28, -1.16, -1.06), (1.28, 1.14, 1.24), .034)
        v = m['v']
        w = v * [1, 1, 1]
        w[:, 0] = np.abs(w[:, 0])
        G = lambda c0, r: np.exp(-(((w - c0) / r) ** 2).sum(1))
        col = np.tile(rgb(s.piel), (len(v), 1))
        rosa = tono(s.piel, '#e0553f', .34)
        col = tinte(col, rosa, .9 * c['cara']['mejillas'] * G((.50, -.26, .66), (.20, .15, .3)))
        col = tinte(col, rosa, .55 * G((0, -.30, 1.02), (.13, .09, .14)))
        col = tinte(col, tono(s.piel, '#5a2a18', .16), .25 * suave(-.60, -1.0, v[:, 1]))
        adentro = suave(.030, -.004, g.elipsoide((w - o2) @ R / oreja, (.070, .165, .108))) * (w[:, 0] > s.ax - .02)
        col = tinte(col, tono(s.piel, '#7a2f1c', .40), .95 * adentro)
        for i in range(int(round(34 * c['cara']['pecas']))):                      # pecas
            x, y = (.16 + .40 * azar(3 * i + 1)) * (1 if i % 2 else -1), -.10 - .24 * azar(3 * i + 2)
            col = tinte(col, tono(s.piel, '#7a3a1c', .55), .75 * np.exp(-((v - s.frente(x, y)) ** 2).sum(1) / (.017 + .010 * azar(3 * i)) ** 2))
        t = c['barba']['tipo']
        if t == 'sombra':
            pelo = s.color_barba() if rgb(s.color_barba()).mean() < .6 * rgb(s.piel).mean() else '#1c1210'          # una barba rapada siempre oscurece la piel
            col = tinte(col, tono(s.piel, pelo, .62), .52 * suave(.10, -.10, s._zona_barba(v)) * suave(-.12, .16, v[:, 2]))
        if c['pelo']['estilo'] == 'rapado' and s.cubre != 'velo':
            pol = np.arccos(np.clip(unit(v / [s.ax, 1, .9])[:, 1], -1, 1))
            col = tinte(col, tono(s.piel, c['pelo']['color'], .75), .5 * suave(.10, -.05, pol - nacimiento(np.arctan2(v[:, 0], v[:, 2]), c['pelo']['entradas'])))
        m['c'] = col
        lunares = [g.pintar(g.poner(g.bola((.020, .020, .012), 12, 8), None, s.frente(x, y, .001)), tono(s.piel, '#2a120a', .8)) for x, y in c['cara']['lunares']]
        return g.juntar(m, *lunares) if lunares else m

    # ---------- ojos, cejas y boca ----------
    def ojos(s):
        """Por lado: centro, ojo, brillos, pestaña y ceja."""
        o, cj = s.cfg['ojos'], s.cfg['cejas']
        t, sep = o['tamano'], o['separacion']
        oscuro = '#120d0b'
        out = {}
        for n, k in (('Left', 1), ('Right', -1)):
            x0 = .335 * sep
            centro = s.frente(x0 * k, -.02, .012)
            R = g.ry(.32 * k)
            ojo = g.pintar(g.bola((.1 * t, .11 * t, .05), 30, 20), oscuro)
            if o['color']:
                v = ojo['v'] / [.1 * t, .11 * t, .05]
                ojo['c'] = tinte(ojo['c'], o['color'], .95 * suave(.05, -.55, v[:, 1]) * suave(1.02, .80, np.hypot(v[:, 0], v[:, 1])))
            b = g.juntar(g.pintar(g.poner(g.bola(.026 * t, 14, 10), None, (.030 * t, .045 * t, .042)), '#fff6ea'),
                         g.pintar(g.poner(g.bola(.012 * t, 10, 8), None, (-.034 * t, -.046 * t, .041)), '#a89a92'))
            dx = (x0 - .335) * k
            P = lambda x, y, d: s.frente(x * k + dx, y, d)
            h = .5 * (t - 1)
            pest = [g.fino([P(.205 - .13 * h, .030, .03), P(.33, .086 + .11 * h, .035), P(.475 + .13 * h, .058, .022)], .024, .35, 22, 10)]
            for i in range(int(round(3 * o['pestanas']))):
                u = i / 2
                a = P(.43 + .13 * h - .045 * u, .072 + .018 * u + .10 * h, .030)
                pest.append(g.fino([a, a + np.array([.045 * k, .035 + .01 * u, .012]), a + np.array([(.095 - .02 * u) * k, .085 + .02 * u, .004])], .013, .25, 10, 8))
            forma = {'natural': [(.155, .262), (.33, .302), (.545, .262)], 'recta': [(.15, .272), (.34, .284), (.54, .272)],
                     'arqueada': [(.165, .272), (.40, .332), (.565, .262)], 'caida': [(.155, .302), (.34, .300), (.55, .232)]}[cj['forma']]
            ceja = g.fino([P(x, y + .10 * h, .012 - .004 * i) for i, (x, y) in enumerate(forma)], .040 * cj['grosor'], .42, 26, 12)
            out[n] = dict(centro=centro, R=R, ojo=ojo, brillo=b, pestana=g.pintar(g.juntar(*pest), '#17141c'), ceja=g.pintar(ceja, cj['color'] or tono(s.cfg['pelo']['color'], '#0e0b10', .55)))
        return out

    def labios(s):
        """Boca cerrada, con una sonrisa leve."""
        b, k = s.cfg['boca'], s.cfg['boca']['labios']
        base = b['color'] or tono(s.piel, '#b8434a', .36)
        y = (s.alto - 1) * -.42
        P = lambda x, yy, d: s.frente(x, yy + y, d)
        r = k ** 1.7                                                                          # el cambio se tiene que notar
        alza = .012 * (r - 1)
        arriba = g.fino([P(-.185, -.460, .002), P(-.062, -.470 + alza, .010 + .006 * r), P(0, -.480 + .6 * alza, .012 + .006 * r), P(.062, -.470 + alza, .010 + .006 * r), P(.195, -.453, .002)], .022 * r, .30, 26, 10, .62)
        abajo = g.fino([P(-.150, -.512, .002), P(0, -.534 - 1.4 * alza, .006 + .008 * r), P(.160, -.506, .002)], .030 * r, .32, 24, 12, .62)
        linea = g.fino([P(-.245, -.446, .008), P(-.095, -.497, .014 + .013 * r), P(.095, -.497, .014 + .013 * r), P(.258, -.432, .008)], .0125, .55, 26, 8)
        return g.juntar(g.pintar(arriba, tono(base, s.piel, .22)), g.pintar(abajo, tono(base, s.piel, .08)), g.pintar(linea, tono(base, '#3a1210', .70)))

    def boca_abierta(s):
        """Sonrisa abierta, medida desde su propio centro."""
        def cuad(a, b, c, n):
            t = np.linspace(0, 1, n)[:, None]
            return (1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c

        def bez(a, b, c, d, n):
            t = np.linspace(0, 1, n)[:, None]
            return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d
        A = lambda *q: np.array(q, float)
        boca = np.vstack([cuad(A(-.25, 0), A(0, -.045), A(.25, 0), 22)[:-1], bez(A(.25, 0), A(.22, -.27), A(-.22, -.27), A(-.25, 0), 34)[:-1]])
        diente = np.vstack([cuad(A(-.21, -.012), A(0, -.05), A(.21, -.012), 22)[:-1], cuad(A(.21, -.012), A(.17, -.085), A(0, -.1), 14)[:-1], cuad(A(0, -.1), A(-.17, -.085), A(-.21, -.012), 14)[:-1]])
        fb, fd = g.polilinea(boca), g.polilinea(diente)
        y0 = -.42 * s.alto
        lug = lambda d: (lambda x, y: tuple(q - (s.boca if i == 0 else 0) for i, q in enumerate(s.sobre_cara(y0, d)(x, y))))
        m = g.pintar(g.relieve(fb, (-.29, -.24), (.29, .04), .0095, .012, lug(.008)), '#4a1a1c')
        d = g.pintar(g.relieve(fd, (-.25, -.13), (.25, .02), .0085, .012, lug(.020)), '#fff4e6')
        lengua = lambda p: g.cortar(np.sqrt((p[:, 0] / .125) ** 2 + ((p[:, 1] + .205) / .062) ** 2) * .062 - .062, fb(p) + .012, .01)
        t = g.pintar(g.relieve(lengua, (-.2, -.25), (.2, -.1), .015, .008, lug(.017)), '#8f3a3a')
        return g.juntar(m, d, t)

    # ---------- barba ----------
    def color_barba(s):
        return s.cfg['barba']['color'] or tono(s.cfg['pelo']['color'], '#0e0b10', .25)

    def _zona_barba(s, p):
        """Zona de la barba completa: negativa donde hay barba. Se dibuja sobre la cara desenrollada (ángulo, altura)."""
        h = (s.alto - 1) * .42
        pat = .06 if s.cfg['pelo']['estilo'] in ('calvo', 'gorra') else .26                    # hasta dónde sube la patilla
        P = np.array([(0, -.34), (.30, -.335), (.60, -.30), (.84, -.17), (.98, .02), (1.05, pat), (1.27, pat + .01), (1.30, -.10), (1.35, -.36), (1.60, -.58), (1.62, -1.5), (0, -1.5)])
        P = np.vstack([P, P[::-1] * [-1, 1]])
        q = np.stack([np.arctan2(p[:, 0], p[:, 2]) * .92, p[:, 1] + h], 1)
        hueco = 1 - np.sqrt((p[:, 0] / .31) ** 2 + ((p[:, 1] + .50 + h) / .155) ** 2)          # alrededor de la boca queda libre
        return np.maximum(g.polilinea(P)(q), np.where(p[:, 2] > 0, hueco * .16, -1))

    def barba(s):
        t = s.cfg['barba']['tipo']
        if t in ('ninguna', 'sombra'):
            return None
        col, h, out = s.color_barba(), (s.alto - 1) * .42, []
        if t in ('completa', 'candado'):
            def zona(p):
                if t == 'completa':
                    return s._zona_barba(p)
                d = np.sqrt((p[:, 0] / .30) ** 2 + ((p[:, 1] + .74 + h) / .24) ** 2) - 1
                hueco = 1 - np.sqrt((p[:, 0] / .29) ** 2 + ((p[:, 1] + .50 + h) / .135) ** 2)
                return np.maximum(np.maximum(d * .24, hueco * .14), .1 - p[:, 2])

            def f(p):
                az = np.arctan2(p[:, 0], p[:, 2])
                surco = .010 * np.sin(24 * az + 2.2 * np.sin(5 * p[:, 1])) + .012 * np.sin(9 * p[:, 1] + 3 * az)
                return g.cortar(s.f(p) - (.070 + surco) * (1 - .62 * suave(-.20, .26, p[:, 1])), zona(p), .075)
            m = g.implicita(f, (-1.12, -1.22, -.40), (1.12, .48, 1.12), .030)
            out.append(m)
        if t in ('completa', 'candado', 'bigote'):
            for k in (1, -1):
                fin = (.31, -.55) if t == 'candado' else (.36, -.43)
                P = [s.frente(.012 * k, -.375 - h, .030), s.frente(.15 * k, -.385 - h, .045), s.frente(fin[0] * k, fin[1] - h, .022)]
                out.append(g.fino(P, .060, .30, 24, 12, .8))
        return g.pintar(g.juntar(*[dict(v=m['v'], n=m['n'], f=m['f']) for m in out]), col)

    # ---------- pelo ----------
    def borde(s, az, mas=0.):
        """Hasta dónde llega el pelo con largo. Con los lados degradados queda solo la parte de arriba."""
        b = nacimiento(az, s.cfg['pelo']['entradas'] + mas)
        return np.minimum(b, np.radians(56 + 4 * (1 - np.cos(az)))) if s.degradado else b

    def _color(s, i, base=None):
        """Cada mechón cambia un poco de tono; en pelo claro cambia menos."""
        c = rgb(base or s.cfg['pelo']['color'])
        k = float(np.clip(c.mean() * 6, 0, 1))
        return c * ((.75 + .75 * azar(i)) * (1 - k) + (.80 + .32 * azar(i)) * k)

    def mechon(s, C, U, ancho, i, lados=14, aplanar=.52, base=None):
        """Mechón de siete cantos suaves alrededor de la línea C; U apunta hacia afuera."""
        n = len(C)
        T = unit(np.gradient(C, axis=0))
        S = unit(np.cross(T, U))
        W = unit(np.cross(S, T))
        a = np.linspace(0, 2 * PI, lados, endpoint=False)
        k7 = 2 * PI / 7
        r = .80 * math.cos(k7 / 2) / np.cos(np.mod(a, k7) - k7 / 2) + .20
        w = np.maximum(np.broadcast_to(ancho, (n,)), .002)
        v = (C[:, None] + (S[:, None] * (r * np.cos(a))[None, :, None] + W[:, None] * (r * np.sin(a))[None, :, None] * aplanar) * w[:, None, None]).reshape(-1, 3)
        f = g.rejilla(n - 1, lados)
        k = np.arange(lados)
        f = np.vstack([f, np.stack([np.full(lados, n * lados), (k + 1) % lados, k], 1)])
        m = g.orientar(np.vstack([v, C[:1]]), f)
        m['c'] = np.tile(s._color(i + 5, base), (len(m['v']), 1))
        return m

    def _ancho(s, i, w):
        return w * np.maximum(0, 1 - i ** 2.3) ** .75 * (.72 + .28 * np.sin(np.minimum(1, 2.2 * i) * PI * .5))

    def corto(s, az, polar, largo, giro, ancho, volumen, punta, onda, sem, filas=16):
        """Mechón corto pegado a la cabeza."""
        j, o = azar(sem) * 2 * PI, s.cfg['orejas']
        i = np.linspace(0, 1, filas + 1)
        for _ in range(2):                                                                    # si va a caer sobre la oreja, termina justo encima
            d = hacia(az + giro * i * i + np.sin(5.2 * i + j) * onda * i, polar + largo * i)
            q = s.H(d)
            toca = (np.abs(q[:, 2] + .01) < .22 * o) & (q[:, 1] < -.13 + .27 * o) & (np.abs(q[:, 0]) > .5)
            if toca[0]:
                return None
            if not toca.any():
                break
            largo *= max(.3, i[toca.argmax()] - .03)
        h = .02 + np.sin(np.minimum(1, 1.25 * i) * PI * .62) * volumen + punta * i ** 3
        return s.mechon(s.H(d) + d * h[:, None], d, s._ancho(i, ancho), sem, 14 if s.cfg['pelo']['mechones'] == 'gruesos' else 12)

    def arco(s, d0, d1, ancho, volumen, sem, onda=.05, punta=.02, filas=20, base=None, inicio=.02, raiz=1.):
        """Mechón que va de una dirección a otra por encima de la cabeza."""
        d0, d1 = unit(d0), unit(d1)
        i = np.linspace(0, 1, filas + 1)
        w = math.acos(float(np.clip(d0 @ d1, -.9999, .9999)))
        d = (np.sin((1 - i) * w)[:, None] * d0 + np.sin(i * w)[:, None] * d1) / math.sin(w)
        lado = unit(np.cross(d0, d1))
        d = unit(d + lado * (onda * np.sin(4.5 * i + 6.28 * azar(sem)) * i)[:, None])
        h = inicio + np.sin(np.minimum(1, 1.2 * i) * PI * .66) * volumen + punta * i ** 3
        return s.mechon(s.H(d) + d * h[:, None], d, s._ancho(i, ancho) * (raiz + (1 - raiz) * suave(0, .22, i)), sem, base=base)

    def casquete(s, grosor=.05, hasta=1., oscuro=.62, nu=18, nv=72, mas=0., entero=False):
        """Capa lisa de pelo debajo de los mechones."""
        E, A = np.meshgrid(np.linspace(.02, 1, nu + 1), np.linspace(0, 2 * PI, nv, endpoint=False), indexing='ij')
        d = hacia(A, E * (nacimiento(A, s.cfg['pelo']['entradas']) if entero else s.borde(A, mas)) * hasta)
        return s._capa(d, grosor * (1 - E ** 6) + .004, [0, 1., 0], oscuro)

    def peinado(s, foco, grosor=.075, monte=0., canto=11):
        """Pelo tirante, con surcos que van de la frente hacia un punto: cola, moño o peinado hacia atrás."""
        F = unit(foco)
        x = unit(np.cross(F, [1., 0, 0]))
        y = np.cross(F, x)
        nv, nu = 34 * 8, 44
        fi = np.linspace(0, 2 * PI, nv, endpoint=False)
        lado = np.cos(fi)[:, None] * x + np.sin(fi)[:, None] * y

        def afuera(ga):                                                                     # positivo cuando ya pasó la línea del pelo
            d = np.cos(ga)[:, None] * F + np.sin(ga)[:, None] * lado
            return np.arccos(np.clip(d[:, 1], -1, 1)) - s.borde(np.arctan2(d[:, 0], d[:, 2]))
        lo, hi, listo = np.zeros(nv), np.full(nv, PI * .98), np.zeros(nv, bool)
        for ga in np.linspace(.1, PI * .98, 90):
            pasa = afuera(np.full(nv, ga)) > 0
            hi = np.where(pasa & ~listo, ga, hi)
            listo |= pasa
            lo = np.where(listo, lo, ga)
        for _ in range(18):
            m = (lo + hi) / 2
            pasa = afuera(m) > 0
            lo, hi = np.where(pasa, lo, m), np.where(pasa, m, hi)
        E = np.linspace(.02, 1, nu + 1)[:, None]
        ga = E * lo
        d = np.cos(ga)[..., None] * F + np.sin(ga)[..., None] * lado
        surco = np.abs(np.cos(17 * fi + .6 * np.sin(2 * fi))) ** .6
        fuerza = suave(.06, .45, ga)
        alto = grosor + .042 * surco * fuerza + monte * suave(.25, .9, d[..., 1]) * suave(-.75, .25, d[..., 2])
        return s._capa(d, alto * (1 - E ** canto) + .004, F, 1 - .45 * (1 - surco) * fuerza)

    def _capa(s, d, alto, polo, claro):
        """Cierra una capa de pelo alrededor de un polo."""
        nu, nv = d.shape[0] - 1, d.shape[1]
        v = (s.H(d) + d * alto[..., None]).reshape(-1, 3)
        k = np.arange(nv)
        f = np.vstack([g.rejilla(nu, nv), np.stack([np.full(nv, len(v)), (k + 1) % nv, k], 1)])
        v = np.vstack([v, s.H(np.asarray(polo, float)) + np.asarray(polo, float) * float(alto[0].mean())])
        n = g.normales(v, f)
        if (n * v).sum() < 0:
            f, n = f[:, ::-1], -n
        c = rgb(s.cfg['pelo']['color']) * np.append(np.broadcast_to(claro, d.shape[:2]).ravel(), 1. if np.ndim(claro) else claro)[:, None]
        return dict(v=v, n=n, f=f, c=c)

    def _mechones(s):
        """Cantidad, ancho, altura y puntas de los mechones."""
        return {'finos': (1.6, .62, .82, .35), 'normales': (1.25, .80, .92, .70), 'gruesos': (1., 1., 1., 1.)}[s.cfg['pelo']['mechones']]

    def receta_corta(s, atras=False, vol=1., flequillo='corto', onda=1.):
        """Pelo corto con textura. Con atras=True solo la parte de atrás y los lados."""
        L, J = [], math.radians
        cuantos, ancho, alza, punta = s._mechones()
        for d, (b, c) in enumerate(((6, 6), (20, 11), (34, 16), (49, 20), (66, 20), (84, 20), (102, 18))):
            c = round(c * cuantos)
            for e in range(c):
                f = 100 * d + 4 * e + 1000 * (s.cfg['pelo']['semilla'] - 1)
                az = (e + (d % 2) * .5 + (azar(f) - .5) * .5) / c * 2 * PI
                h, i = J(b + (azar(f + 1) - .5) * 8), float(s.borde(az))
                if h > i - J(6):
                    continue
                j = math.atan2(math.sin(az), math.cos(az))
                k = abs(j) < 1.05
                if (k and b > 40) or (atras and abs(j) < 1.5):
                    continue
                l = 1 < abs(j) < 2
                fin = J({'no': 47, 'corto': 62, 'largo': 66, 'lado': 60}[flequillo]) if k else i + J(3 if l else 7)
                n = 1 - b / 120
                L.append(s.corto(az, h, max(min(fin - h, J(44 if k else 40)), .12), (.24 if k else .12) * (2.4 if flequillo == 'lado' and k else 1) + (azar(f + 3) - .5) * .5 * punta, (.17 + .07 * azar(f + 6) - .03 * l) * ancho,
                                 (.1 + .2 * n + .08 * azar(f + 7) - .05 * l) * vol * alza, (azar(f + 8) - .35) * .16 * (.4 + n) * punta, (.1 + .16 * azar(f + 9)) * onda, f))
        if not atras and flequillo != 'no':
            for b, c in enumerate((round(15 * cuantos), round(13 * cuantos))):
                for d in range(c):
                    e = 700 + 100 * b + 4 * d + 1000 * (s.cfg['pelo']['semilla'] - 1)
                    f = d / (c - 1) * 2 - 1
                    po = J(30 + 9 * b + 6 * azar(e))
                    h = J({'corto': 70.5, 'largo': 79, 'lado': 70}[flequillo] + 7 * abs(f) + (azar(e + 1) - .5) * 8 - 3 * b)
                    L.append(s.corto(1.12 * f - .1 + (azar(e + 2) - .5) * .1, po, h - po, .16 * punta + (.45 if flequillo == 'lado' else 0) + (azar(e + 3) - .5) * .3 * punta, (.155 + .05 * azar(e + 6)) * ancho, (.13 + .03 * b) * vol * alza, (.02 + .05 * azar(e + 8)) * punta, (.07 + .1 * azar(e + 9)) * onda, e))
        if not atras:
            for b in range(7):
                L.append(s.corto(2.2 + .75 * b, J(8 + 3 * b), .42, (azar(b + 900) - .5) * 1.2, .09 * ancho, .26 * vol * alza, (.2 + .12 * azar(b + 910)) * punta ** 2, .3 * onda, 900 + b))
        return L

    def _caida(s, az, z0, hasta, onda, sem, sale=.10, filas=30, lado_raya=0., corre=0.):
        """Línea de un mechón largo: sale de la raya, rodea la cabeza y cuelga."""
        k = 1 if az > 0 else -1
        d0, d1 = unit([lado_raya + .03 * k, 1, z0]), hacia(az, math.radians(93))
        i = np.linspace(0, 1, 13)
        w = math.acos(float(np.clip(d0 @ d1, -.9999, .9999)))
        d = (np.sin((1 - i) * w)[:, None] * d0 + np.sin(i * w)[:, None] * d1) / math.sin(w)
        P = s.H(d) + d * (.03 + sale * np.sin(np.minimum(1, 1.5 * i) * PI / 2))[:, None]
        U = d
        fin = P[-1]
        y = np.linspace(0, 1, 14)[1:]
        caida = np.stack([fin[0] * (1 - .10 * y), fin[1] + (hasta - fin[1]) * y, fin[2] - corre * suave(0, .75, y)], 1)
        P, U = np.vstack([P, caida]), np.vstack([U, np.tile(unit(d1 * [1, 0, 1]), (13, 1))])
        q = g.parejo(P, filas)
        t = np.linspace(0, 1, filas + 1)
        U = unit(np.stack([np.interp(t, np.linspace(0, 1, len(U)), U[:, j]) for j in range(3)], 1))
        S = unit(np.cross(U, [0, 1., 0]))
        fase = 6.28 * azar(sem)
        a = onda * suave(.25, .8, t)
        q = q + S * (a * .085 * np.sin(16 * t + fase))[:, None] + U * (a * .050 * np.cos(16 * t + fase))[:, None]
        return q, U, t

    def pelo_largo(s, hasta, onda, raya=0., punta=0.):
        """Pelo suelto; hasta = altura donde termina."""
        L = []
        z0 = .56 if s.cfg['pelo']['flequillo'] != 'no' else .98                                      # sin flequillo, la raya llega a la frente
        for k in (1, -1):
            for capa, (n, sale, w) in enumerate(((15, .06, .20), (13, .13, .19))):
                for j in range(n):
                    u = (j + .5 * capa) / (n - 1 + .5 * capa)
                    az = math.radians(47 + 131 * u)
                    sem = 1500 + 400 * capa + 40 * j + (7 if k > 0 else 0)
                    y, cor = s._cuelga(az, hasta)
                    y += .10 * (azar(sem) - .5)
                    C, U, t = s._caida(k * az, z0 - (z0 + .69) * u, y, onda, sem, sale + .03 * azar(sem + 1), 30, raya, cor)
                    if punta:
                        C = C - U * (punta * suave(.72, 1, t))[:, None]
                    ancho = (w + .03 * azar(sem + 2)) * (.55 + .45 * suave(0, .25, t)) * np.maximum(0, 1 - np.clip((t - .72) / .28, 0, 1) ** 2.2) ** .7
                    L.append(s.mechon(C, U, ancho, sem, 12, .42))
        return L + [s._cortina(hasta, z0, raya)]

    def _cuelga(s, az, hasta):
        """Hasta qué altura cae y cuánto se va hacia atrás: adelante llega al hombro, atrás puede ser más largo."""
        libre = suave(math.radians(85), math.radians(125), az)
        y = max(hasta, -1.08)
        return y + (hasta - y) * libre, max(0, .50 * suave(1.2, 1.9, az) * (hasta < -1.05)) * float(suave(2.7, 2.0, az))

    def _cortina(s, hasta, z0, raya, sale=.02):
        """Fondo oscuro por detrás, para que no se vean huecos entre los mechones."""
        fi = np.radians(np.linspace(68, 292, 34))
        filas = []
        for a in fi:
            a2 = a if a <= PI else a - 2 * PI
            u = (abs(a2) - math.radians(47)) / math.radians(131)
            y, cor = s._cuelga(abs(a2), hasta)
            C, U, _ = s._caida(a2 if abs(a2) < PI - 1e-3 else PI - 1e-3, z0 - (z0 + .69) * u, y + .12, 0, 1, sale, 24, raya, cor)
            filas.append((C + U * .02, C - U * .05))
        aro = np.concatenate([np.stack([a for a, _ in filas]), np.stack([b for _, b in filas])[::-1]])       # (lados, filas, 3)
        v = aro.transpose(1, 0, 2).reshape(-1, 3)
        n = len(aro)
        f = g.rejilla(24, n)
        o, j = 24 * n, np.arange(len(fi) - 1)
        f = np.vstack([f, np.stack([o + j, o + n - 1 - j, o + j + 1], 1), np.stack([o + j + 1, o + n - 1 - j, o + n - 2 - j], 1)])
        m = g.orientar(v, f)
        m['c'] = np.tile(rgb(s.cfg['pelo']['color']) * .55, (len(v), 1))
        return m

    def rulos_largos(s, hasta, vol):
        """Tirabuzones que cuelgan desde los lados y atrás."""
        L = []
        for k in (1, -1):
            for capa, (n, sale) in enumerate(((12, .02), (11, .15))):
                for j in range(n):
                    az = math.radians(62 + 116 * (j + .5 * capa) / (n - 1 + .5 * capa))
                    sem = 2100 + 400 * capa + 40 * j + (7 if k > 0 else 0)
                    y, cor = s._cuelga(az, hasta)
                    y += .16 * (azar(sem) - .5)
                    d = hacia(k * az, np.radians([64, 80, 93]))
                    P = s.H(d) + d * (np.array([.06, .13, .16]) * vol + sale)[:, None]
                    b, q = P[-1], np.linspace(0, 1, 9)[1:]
                    P = np.vstack([P, np.stack([b[0] * (1 + .10 * vol * np.sin(PI * .8 * q)), b[1] + (y - b[1]) * q, b[2] - cor * suave(0, .75, q)], 1)])
                    largo = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
                    vueltas = largo / .235
                    C = curva_pareja(P, int(11 * vueltas))
                    t = np.linspace(0, 1, len(C))
                    T = unit(np.gradient(C, axis=0))
                    U = unit(np.cross(np.cross(T, unit(d[-1] * [1, 0, 1])), T))
                    S = np.cross(T, U)
                    a = 2 * PI * vueltas * t * k + 6.28 * azar(sem + 1)
                    r = (.105 + .02 * azar(sem + 2)) * (1 - .35 * suave(.75, 1, t))
                    m = g.tubo(C + (S * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * r[:, None], .060 * np.sqrt(np.clip(1 - np.abs(2 * t - 1) ** 12, .05, 1)), 7, (0, 1, 0))
                    m['c'] = np.tile(s._color(sem), (len(m['v']), 1))
                    L.append(m)
        return L + [s._cortina(hasta + .12, .56, 0., .06)]

    def rastas(s, hasta, raya, vol):
        """Muchos mechones redondos y parejos: rastas, trencitas largas o twists."""
        L = []
        z0 = .90
        for k in (1, -1):
            for capa, (n, sale) in enumerate(((17, .035), (16, .10), (14, .165))):
                for j in range(n):
                    u = (j + .5 * (capa % 2)) / (n - 1 + .5 * (capa % 2))
                    az = math.radians(50 + 128 * u)
                    sem = 2600 + 400 * capa + 20 * j + (7 if k > 0 else 0)
                    y, cor = s._cuelga(az, hasta)
                    C, U, t = s._caida(k * az, z0 - (z0 + .69) * u - .05 * capa, y + .22 * (azar(sem) - .5), 0, sem, sale * vol + .02 * azar(sem + 1), 56, raya, cor)
                    S = unit(np.cross(U, np.gradient(C, axis=0)))
                    C = C + S * (.030 * np.sin(5 * t + 6.28 * azar(sem + 2)) * suave(.3, .8, t))[:, None]
                    m = g.tubo(C, (.050 + .006 * azar(sem + 3)) * (1 + .10 * np.sin(2 * PI * 17 * t + 6 * azar(sem))) * np.sqrt(np.clip(1 - np.clip((t - .94) / .06, 0, 1) ** 2, .04, 1)), 8, (.3, .1, 1))
                    m['c'] = np.tile(s._color(sem), (len(m['v']), 1))
                    L.append(m)
        return L + [s._cortina(hasta + .10, z0, raya, .0)]

    def rizo(s, c, eje, r, vueltas, largo, grosor, sem):
        """Un rulo: resorte corto."""
        eje = unit(eje)
        x = unit(np.cross(eje, [0, 0, 1.] if abs(eje[2]) < .9 else [1., 0, 0]))
        y = np.cross(eje, x)
        t = np.linspace(0, 1, int(12 * vueltas) + 1)
        a = 2 * PI * vueltas * t + 6.28 * azar(sem)
        C = c + (x * np.cos(a)[:, None] + y * np.sin(a)[:, None]) * (r * (1 - .25 * t))[:, None] + eje * (largo * (t - .3))[:, None]
        m = g.tubo(C, grosor * np.sqrt(np.clip(1 - np.abs(2 * t - 1) ** 5, .05, 1)), 7, tuple(eje))
        m['c'] = np.tile(s._color(sem), (len(m['v']), 1))
        return m

    def rulos(s, alto, tam, n=430, caen=0.):
        L, gold = [], PI * (3 - math.sqrt(5))
        for i in range(n):
            y = 1 - 2 * (i + .5) / n
            d = np.array([math.sqrt(1 - y * y) * math.sin(i * gold), y, math.sqrt(1 - y * y) * math.cos(i * gold)])
            az, pol = math.atan2(d[0], d[2]), math.acos(y)
            lim = float(s.borde(az)) + math.radians(7 + 8 * caen)
            if pol > lim:
                continue
            sem = 3000 + i
            h = alto * (1 - .55 * suave(.75, 1, pol / lim)) * (.85 + .3 * azar(sem + 1))
            eje = unit(d * .75 + np.array([azar(sem + 2) - .5, -.55 - caen, azar(sem + 3) - .5]) * .9)
            L.append(s.rizo(s.H(d) + d * h, eje, tam * (.85 + .35 * azar(sem + 4)), 1.7 + .5 * caen, tam * (1.5 + 1.6 * caen), tam * .50, sem))
        def relleno(p):
            q = unit(p)
            pol = np.arccos(np.clip(q[:, 1], -1, 1))
            return g.cortar(s.f(p) - alto * .78, (pol - s.borde(np.arctan2(q[:, 0], q[:, 2])) + .10) * np.linalg.norm(p, axis=1), .08)
        nucleo = g.implicita(relleno, (-1.7, -1.0, -1.7), (1.7, 1.9, 1.6), .07)
        nucleo['c'] = np.tile(rgb(s.cfg['pelo']['color']) * .50, (len(nucleo['v']), 1))
        return L + [nucleo]

    def partido(s, foco):
        """Pelo partido al medio y llevado detrás de cada oreja: para las trenzas."""
        L = []
        for k in (1, -1):
            for capa in range(2):
                for j in range(17):
                    a = math.radians(56 - 166 * (j + .5 * capa) / 16.5)                          # de la frente a la nuca, por la raya
                    d0 = unit([.035 * k, math.cos(a), math.sin(a)])
                    d1 = np.array([foco[0] * k, foco[1], foco[2]]) + [0, .16 * math.sin(a), .10 * math.sin(a)]
                    L.append(s.arco(d0, d1, .17 + .03 * azar(j), .085 + .03 * capa, 1220 + 40 * capa + j + (20 if k > 0 else 0), .03, -.01, 18, None, .0, .8))
        return L

    def tirante(s, puntos, n, radio, onda, sem0, ancho=.15):
        """Manojo de mechones a lo largo de una curva: la cola de caballo."""
        L = []
        t = np.linspace(0, 1, 27)
        C = curva_pareja(puntos, 26)
        T = unit(np.gradient(C, axis=0))
        X = unit(np.cross(T, [1., 0, 0]))
        Y = np.cross(T, X)
        for i in range(n):
            a = 2 * PI * i / n + .4 * azar(sem0 + i)
            r = radio * np.sin(np.clip(t * 1.05 + .12, 0, 1) * PI) ** .7 * (.75 + .4 * azar(sem0 + i + 50))
            U = X * math.cos(a) + Y * math.sin(a)
            Q = C + U * r[:, None] + X * (onda * .10 * np.sin(11 * t + a) * suave(.2, .8, t))[:, None]
            L.append(s.mechon(Q, U, ancho * (.6 + .4 * suave(0, .3, t)) * np.maximum(0, 1 - np.clip((t - .65) / .35, 0, 1) ** 2) ** .8, sem0 + 7 * i, 12, .6))
        return L

    def al_ras(s):
        """Puntitos cortos con el borde degradado: cabeza rapada, o los lados de un corte degradado."""
        p = s.cfg['pelo']
        m = s.casquete(.022, 1., 1., 60, 190, entero=True)
        v = m['v']
        d = unit(v)
        az, pol = np.arctan2(d[:, 0], d[:, 2]), np.arccos(np.clip(d[:, 1], -1, 1))
        fin = nacimiento(az, p['entradas'])
        ruido = np.array([azar(i) for i in range(len(v))])
        v = v + d * ((ruido - .5) * .016 * suave(1.0, .9, pol / fin))[:, None]
        claro = .9 * suave(.86, 1.0, pol / fin)
        if s.degradado:
            claro = np.clip(1.12 * (pol - s.borde(az)) / np.maximum(fin - s.borde(az), .05) - .06, 0, 1) ** (1.9 if rgb(p['color']).mean() < rgb(s.piel).mean() else .6)
            claro = np.maximum(claro, suave(.13, .0, fin - pol))
        c = tinte(rgb(tono(p['color'], s.piel, .035)) * (.70 + .60 * ruido)[:, None], s.piel if s.degradado else tono(p['color'], s.piel, .62), np.minimum(claro, 1))
        return dict(m, v=v, n=g.normales(v, m['f']), c=c)

    def lados(s):
        """Los lados al ras de un corte degradado."""
        return s.al_ras() if s.degradado and s.cubre != 'velo' else None

    def _puntas(s, m):
        """Tiñe las puntas: mechas, californianas o un color distinto arriba."""
        p, v = s.cfg['pelo'], m['v']
        if not p['puntas']:
            return m
        if p['estilo'] in LARGOS:
            y = v[:, 1].min()
            k = suave(.42 * y - .10, .80 * y, v[:, 1])
        else:
            h = np.maximum(s.f(v), 0)
            k = suave(.30, .82, h / np.percentile(h, 98))
        return dict(m, c=tinte(m['c'], p['puntas'], .95 * k))

    def pelo(s):
        p = s.cfg['pelo']
        e, vol, onda = p['estilo'], p['volumen'], p['onda']
        fl = p['flequillo']
        if e == 'calvo' or s.cubre == 'velo':
            return None
        ligas = []
        if e == 'rapado':
            return s.al_ras()
        suelto = e in ('largo', 'melena') and fl == 'no'
        if e in ('cola', 'mono'):
            L = [s.peinado((0, .74, -.72) if e == 'cola' else (0, .93, -.36))]
        else:
            L = [s.casquete(.028 if e == 'trenzas' else .05, mas=9 if suelto else -5 if e == 'trenzas' else 4 if e == 'rastas' else 0)]
        if e == 'corto':
            L += s.receta_corta(False, vol, fl, .5 + 1.6 * onda)
        elif e == 'lado':
            x0 = .40
            cuantos, ancho, alza, punta = s._mechones()
            for capa in range(3):
                n = round((13, 12, 10)[capa] * cuantos)
                for j in range(n):
                    z = .84 - 1.58 * (j + .5 * (capa % 2)) / (n - 1)
                    sem = 1000 + 50 * capa + j
                    frente = float(suave(.10, .62, z))
                    d0 = unit([x0 - .20 * capa + .03 * azar(sem), .92 - .16 * max(0, z - .5) / .34, z * .98])
                    d1 = unit([-.98 + .14 * frente + .14 * capa * frente, (.02 + .24 * frente) + .16 * capa * (1 - .5 * frente) + (.62 if s.degradado else 0) * (1 - .5 * frente), z * .80 + .22 * frente])
                    L.append(s.arco(d0, d1, (.19 + .05 * azar(sem + 1)) * ancho, (.21 - .03 * capa) * vol * (.75 + .45 * frente), sem, .05 + .2 * onda, .03, 20))
            for j in range(10):
                z = .60 - 1.3 * j / 9
                L.append(s.arco(unit([x0 + .03, .90, z]), unit([.99, (.72 if s.degradado else .13) + .10 * azar(j), z * .82]), .17, .07 * vol, 1200 + j, .05, .01, 16))
            L += s.receta_corta(True, .75 * vol, fl, .5 + onda)
        elif e == 'atras':
            L = [s.peinado((0, .60, -.80) if s.degradado else (0, .10, -1), .075 * vol, .17 * vol, 9)]
            for capa in range(2):                                                             # mechones sueltos encima, ya lejos de la frente
                n = (9, 8)[capa]
                for j in range(n):
                    u = (j + .5 * capa) / (n - 1) * 2 - 1
                    az, sem = u * 1.25, 1300 + 40 * capa + j
                    d0 = hacia(az, float(s.borde(az)) * (.62 - .22 * capa))
                    L.append(s.arco(d0, unit([.60 * u, .22 - .30 * abs(u) + .06 * capa + (.34 if s.degradado else 0), -.95]), .17 + .04 * azar(sem), .10 * vol, sem, .05 + .25 * onda, .03, 22, None, .10 * vol + .07 * vol * (1 - abs(u)), .25))
            if not s.degradado:
                L += s.receta_corta(True, .7 * vol, fl, .5 + onda)
        elif e in ('rizado', 'afro'):
            L += s.rulos(.40 * vol if e == 'afro' else .15 * vol, .125 if e == 'afro' else .118, 620 if e == 'afro' else 470)
        elif e == 'rizado_largo':
            L += s.rulos(.15 * vol, .118, 470) + s.rulos_largos({'hombros': -1.15, 'pecho': -1.75, 'espalda': -2.30}[p['largo']], vol)
        elif e == 'rastas':
            L += s.rastas({'hombros': -1.10, 'pecho': -1.75, 'espalda': -2.35}[p['largo']], {'medio': 0., 'lado': .30}[p['raya']], vol)
        elif e in ('largo', 'melena'):
            fin = -.86 if e == 'melena' else {'hombros': -1.10, 'pecho': -1.75, 'espalda': -2.35}[p['largo']]
            L += s.pelo_largo(fin, onda, {'medio': 0., 'lado': .30}[p['raya']], .16 if e == 'melena' else .04)
            if fl != 'no':
                for d in range(15):
                    f = d / 14 * 2 - 1
                    J = math.radians
                    L.append(s.corto(.92 * f, J(24 + 6 * azar(d)), J({'corto': 70, 'largo': 78, 'lado': 70}[fl] + 5 * abs(f)) - J(26), .05 + (.5 if fl == 'lado' else 0), .17, .13, .01, .05, 1700 + d))
        elif e == 'cola':
            ligas.append(g.pintar(g.poner(g.anillo(.135, .062, 24, 10), g.rx(.72), (0, .84, -.86)), p['liga']))
            fin = {'hombros': -.75, 'pecho': -1.35, 'espalda': -1.95}[p['largo']]
            L += s.tirante([(0, .60, -.52), (0, .86, -.88), (0, 1.12, -1.16), (0, .66, -1.52), (0, -.20, -1.50), (0, fin, -1.32)], 13, .20 * vol, onda, 1400)
        elif e == 'mono':
            c, r = np.array([0, 1.30, -.42]), .40 * vol
            L.append(dict(g.poner(g.bola(r * .86, 24, 16), None, c), c=np.tile(rgb(p['color']) * .55, (len(g.bola(1, 24, 16)['v']), 1))))
            for i in range(9):                                                               # mechones que envuelven el moño
                t = np.linspace(0, 1, 25)
                a, b = 2 * PI * i / 9, (azar(60 + i) - .5) * .5
                th, ph = PI * (.10 + .80 * t), a + 2.3 * t + b
                U = np.stack([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)], 1)
                L.append(s.mechon(c + U * r, U, .17 * vol * np.sin(np.clip(t, .03, .97) * PI) ** .5, 1450 + i, 12, .5))
            ligas.append(g.pintar(g.poner(g.anillo(.20, .055, 28, 10), g.rx(PI / 2 - .25), (0, 1.03, -.36)), p['liga']))
            if fl != 'no':
                for d in range(9):
                    f = d / 8 * 2 - 1
                    L.append(s.corto(.75 * f, math.radians(38), math.radians(30 + 6 * abs(f)), .35 * f, .13, .06, .02, .05, 1750 + d))
        elif e == 'trenzas':
            L += s.partido((.93, -.34, -.24))
            fin = {'hombros': -1.55, 'pecho': -2.05, 'espalda': -2.35}[p['largo']]
            for k in (1, -1):
                Q = curva_pareja([(.90 * k, -.36, -.16), (.97 * k, -.72, .16), (.90 * k, -1.12, .60), (.74 * k, -1.60, .88), (.66 * k, fin, .93)], 15)
                T = unit(np.gradient(Q, axis=0))
                for i, (c, t) in enumerate(zip(Q, T)):                                      # gajos alternados
                    x = unit(np.cross(t, [0, 0, 1.]))
                    q = .5 - .5 * (-1) ** i
                    r = .150 * vol * (1 - .32 * i / 15)
                    R = np.stack([x, t, np.cross(x, t)], 1) @ g.rz((.62 if q else -.62))
                    b = g.poner(g.bola((r * 1.02, r * .72, r * .80), 18, 12), R, c + x * r * (.42 if q else -.42))
                    b['c'] = np.tile(s._color(1600 + i), (len(b['v']), 1))
                    L.append(b)
                ligas.append(g.pintar(g.poner(g.anillo(.075, .042, 20, 8), g.rx(PI / 2), Q[-1] - [0, .04, 0]), p['liga']))
                L += s.tirante([Q[-1], Q[-1] - [0, .12, 0], Q[-1] - [0, .34, -.01]], 6, .05, 0, 1650, .06)
        return g.juntar(s._puntas(g.juntar(*L)), *ligas)

    # ---------- accesorios ----------
    def lentes(s, impresion=False):
        """Armazón y vidrios. Para imprimir, el armazón va más grueso y apoyado en la cara."""
        a = s.cfg['accesorios']['lentes']
        if not a:
            return None, None
        col, forma, R = a['color'], a['forma'], .046 if impresion else .024

        def en(C):
            if not impresion:
                return np.asarray(C, float)
            d = unit(C)
            nariz = .15 * s.cfg['nariz']['tamano'] * np.exp(-(d[:, 0] / .10) ** 2)
            return s.H(d) + d * (.03 + nariz)[:, None]
        x0, w, h = .345, .235, {'redondos': .235, 'cuadrados': .185, 'ovalados': .180}[forma]
        t = np.linspace(0, 2 * PI, 41)
        q = 4.5 if forma == 'cuadrados' else 2.
        ex, ey = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / q) * w, np.sign(np.sin(t)) * np.abs(np.sin(t)) ** (2 / q) * h
        out, vid = [], []
        for k in (1, -1):
            z = lambda x: 1.005 - .26 * (np.abs(x) / .6) ** 2                                # curva del armazón
            X, Y = x0 * k + ex, -.03 + ey
            C = np.stack([X, Y, z(X)], 1)
            out.append(g.tubo(en(C), R, 10, (0, 0, 1)))
            c = np.array([x0 * k, -.03, z(x0)])
            v = np.vstack([c, C[:-1]])
            n = len(C) - 1
            j = np.arange(n)
            f = np.stack([np.zeros(n, int), 1 + j, 1 + (j + 1) % n], 1)
            vid.append(dict(v=v, n=np.tile(unit([.25 * k, 0, 1]), (len(v), 1)), f=f))
            if a['oscuros'] and impresion:                                                    # en la figura, el vidrio oscuro es una placa sobre el ojo
                out.append(g.relieve(lambda p: ((np.abs(p[:, 0] / w) ** q + np.abs(p[:, 1] / h) ** q) ** (1 / q) - 1) * h, (-w - .03, -h - .03), (w + .03, h + .03), .014, .028,
                                     (lambda lug: lambda x, y: lug(x + x0 * k, y))(s.sobre_cara(-.03, .038)), .02))
            px = (x0 + w) * k
            if s.cubre == 'velo' or s.cfg['pelo']['estilo'] in TAPAN:                         # algo tapa las orejas: la pata se mete adentro
                pata = [(px, .02, z(px)), ((.66 if s.cubre == 'velo' else .80) * k, .02, .60), ((.56 if s.cubre == 'velo' else .70) * k, .01, .34)]
            else:
                pata = [(px, .02, z(px)), (.98 * k, .02, .52), ((s.ax + .06) * k, -.01, .02), ((s.ax + .05) * k, -.09, -.14)]
            out.append(g.tubo(en(g.curva(np.array(pata), np.linspace(0, 1, 21))), R * .92, 10, (0, 1, 0)))
        puente = g.curva(np.array([(-(x0 - w), .02, 1.0), (0, .055, 1.035), (x0 - w, .02, 1.0)]), np.linspace(0, 1, 13))
        out.append(g.tubo(en(puente), R * .92, 10, (0, 1, 0)))
        return g.pintar(g.juntar(*out), col), g.pintar(g.juntar(*vid), '#131019' if a['oscuros'] else '#dfe9ff')

    vincha = .14                                                                              # separación del arco en la coronilla

    def _arco(s, seno):
        """Separación del arco según la altura: en las copas va pegado, arriba deja lugar al pelo."""
        lado, alto = .19, s.vincha
        if s.cubre:                                                                           # por encima de lo que lleve en la cabeza
            lado, alto = {'gorra': .20, 'gorro': .25, 'velo': .25}[s.cubre], max(.225, min(alto, .26))
        return lado + (alto - lado) * suave(.05, .75, seno)

    def debajo_de_vincha(s, m):
        """Aplasta el pelo bajo el arco y las copas de los audífonos."""
        v = m['v']
        d = unit(v)
        base = s.H(d)
        r = np.linalg.norm(v - base, axis=1) * np.sign(((v - base) * d).sum(1))
        arriba = r[(np.abs(v[:, 2]) < .2) & (v[:, 1] > .7)]
        alto = np.percentile(arriba, 97) if len(arriba) else .1
        s.vincha = max(.14, .10 + .62 * alto)
        tope = s._arco(d[:, 1]) - .055
        w = np.maximum(suave(.27, .07, np.abs(v[:, 2] - .01)) * suave(-.10, .10, v[:, 1]), suave(.40, .27, np.hypot(v[:, 1] + .10, v[:, 2] - .02)) * (np.abs(v[:, 0]) > .5))
        nuevo = np.where(r > .02, r * (1 - w) + (.02 + (r - .02) * np.minimum(1, tope / max(alto, .05))) * w, r)
        v = base + d * nuevo[:, None]
        return dict(m, v=v, n=g.normales(v, m['f']))

    def audifonos(s):
        t, col = s.cfg['accesorios']['audifonos'], s.cfg['accesorios']['color_audifonos']
        if t == 'cable':
            out = []
            for k in (1, -1):
                x = s.ax + .13
                out += [g.poner(g.bola((.083, .098, .098), 22, 14), None, (x * k, -.12, .10)),
                        g.capsula_malla(np.array([(x + .015) * k, -.17, .12]), np.array([(x + .025) * k, -.36, .143]), .04, .04, 16, 6)]
            return g.pintar(g.juntar(*out), col)
        if t == 'vincha':
            a, mas = np.linspace(-.10, PI + .10, 60), .06 if s.cubre == 'velo' else 0
            d = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
            out = [g.tubo(s.H(d) + d * s._arco(np.sin(a))[:, None] + [0, 0, .01], .052, 12, (0, 0, 1), .75)]
            for k in (1, -1):
                R = g.rz(PI / 2 * k)
                out += [g.poner(g.torno([(0, -.07), (.20, -.07), (.25, -.03), (.25, .05), (.20, .09), (0, .09)], 32), R, ((s.ax + .17 + mas) * k, -.10, .02))]
            m = g.pintar(g.juntar(*out), col)
            alm = [g.pintar(g.poner(g.anillo(.185, .062, 28, 10), g.ry(PI / 2), ((s.ax + .085 + mas) * k, -.10, .02)), tono(col, '#0e0b10', .55)) for k in (1, -1)]
            return g.juntar(m, *alm)
        return None

    def salida_cable(s, k):
        return np.array([(s.ax + .15) * k, -.40, .145])

    def gorra(s):
        """Gorra con visera; atras=True la da vuelta."""
        a = s.cfg['accesorios']['gorra']
        if s.cubre != 'gorra':
            return None
        col, R = a['color'], g.ry(PI) if a['atras'] else np.eye(3)
        inc = unit([0, 1, -.16])

        def copa(p):
            return g.cortar(s.f(p) - .165, -(p @ inc - .30), .09)
        m = g.pintar(g.implicita(copa, (-1.3, .0, -1.3), (1.3, 1.4, 1.3), .036), col)
        n = 26
        ang = np.linspace(-1.12, 1.12, n)
        arr, aba = [], []
        for r in np.linspace(0, 1, 9):
            x = np.sin(ang) * (1.02 + .05 * r)
            z = np.cos(ang) * 1.00 + r * .66 * np.cos(ang * 1.34) ** .75
            y = .335 + .10 * np.cos(ang) - .16 * r ** 1.5 - .20 * (np.sin(ang)) ** 2 * (.4 + .6 * r)
            arr.append(np.stack([x, y + .022, z], 1))
            aba.append(np.stack([x, y - .022, z], 1))
        aro = np.concatenate([np.stack(arr), np.stack(aba)[::-1]])
        v = aro.transpose(1, 0, 2).reshape(-1, 3)
        vis = g.pintar(g.orientar(v, g.rejilla(n - 1, 18)), a.get('visera') or tono(col, '#0e0b10', .22))
        vis = g.poner(vis, R)
        boton = g.pintar(g.poner(g.bola((.075, .045, .075), 18, 10), None, s.H(unit([0, 1, 0])) + [0, .175, 0]), a.get('visera') or tono(col, '#0e0b10', .22))
        return g.juntar(m, vis, boton)

    def sombrero(s):
        """Sombrero con ala: bombín, de ala ancha o vaquero."""
        a = s.cfg['accesorios']['sombrero']
        if s.cubre != 'sombrero':
            return None
        t, y = a['forma'], unit([0, 1, -.16])
        M = np.stack([[1., 0, 0], y, np.cross([1., 0, 0], y)], 1)                             # ejes del sombrero, un poco echado hacia atrás
        ax, base = 1.02 * s.ax / .92, .30

        def copa(p):
            q = p @ M
            h, r = np.maximum(q[:, 1] - base, 0), np.hypot(q[:, 0] / ax, (q[:, 2] + .02) / 1.0)
            if t == 'bombin':
                f = (np.sqrt(r ** 2 + (h / 1.02) ** 2) - 1) * .95
            else:
                f = ((r ** 3 + (h / 1.02) ** 3.6) ** (1 / 3.2) - 1) * .8
                f = g.cortar(f, -g.elipsoide(q - np.array([0, base + 1.10, .10]), (.20, .24, .85)), .16)      # hendidura de arriba
                if t == 'vaquero':
                    for k in (1, -1):
                        f = g.cortar(f, -g.elipsoide(q - np.array([.62 * k, base + .98, .72]), (.26, .34, .40)), .18)
            return g.cortar(f, base - .02 - q[:, 1], .03)
        out = [g.pintar(g.implicita(copa, (-1.25, .0, -1.4), (1.25, 1.65, 1.25), .036), a['color'])]
        R = {'bombin': 1.36, 'ala_ancha': 1.80, 'vaquero': 1.74}[t]
        r = np.linspace(.90, R - .03, 13)
        ala = g.torno([(x, -.028) for x in r] + [(R - .008, -.018), (R, 0), (R - .008, .018)] + [(x, .028) for x in r[::-1]], 96)
        x, h, z = ala['v'].T
        th, u = np.arctan2(x, z), np.clip((np.hypot(x, z) - .90) / (R - .90), 0, 1)
        sube = {'bombin': .13 * u ** 2.2, 'ala_ancha': -.10 * u ** 1.5, 'vaquero': .46 * u ** 1.8 * np.abs(np.sin(th)) ** 2.4 - .16 * u ** 1.5 * np.cos(th) ** 2}[t]
        v = np.stack([x * (ax if t != 'vaquero' else ax * .93), h + base + .02 + sube, z * (1.06 if t == 'vaquero' else 1) - .02], 1)
        out.append(g.pintar(g.poner(dict(v=v, n=g.normales(v, ala['f']), f=ala['f']), M), a['color']))
        w = np.linspace(0, 2 * PI, 90)
        cinta = np.stack([(ax + .012) * np.sin(w), np.full(90, base + .115), 1.012 * np.cos(w) - .02], 1) * [.985, 1, .985]
        out.append(g.pintar(g.poner(g.tubo(cinta, .075, 10, (0, 1, 0), .30), M), a['cinta'] or tono(a['color'], '#0e0b10', .55)))
        return g.juntar(*out)

    inclina = unit([0, 1, -.27])                                                              # el gorro va más alto adelante que atrás

    def gorro(s):
        """Gorro de lana con el borde doblado."""
        a = s.cfg['accesorios']['gorro']
        if s.cubre != 'gorro':
            return None

        def tela(p):
            alto = p @ s.inclina
            az = np.arctan2(p[:, 0], p[:, 2])
            liso = g.cortar(s.f(p) - .150 - .07 * suave(.7, 1.2, alto), -(alto - .25), .05)
            raya = .010 * np.cos(44 * az) * suave(1.05, .6, alto)
            doblez = g.cortar(s.f(p) - .205, np.abs(alto - .355) - .155, .07)
            return g.unir(liso - raya * .6, doblez - raya, .02)
        out = [g.pintar(g.implicita(tela, (-1.36, .0, -1.32), (1.36, 1.5, 1.28), .034), a['color'])]
        if a['pompon']:
            m = g.bola(.235, 40, 26)
            r = 1 + .10 * np.sin(9 * m['v'][:, 0] / .235 + 1) * np.sin(9 * m['v'][:, 1] / .235) * np.sin(9 * m['v'][:, 2] / .235 + 2)
            m['v'] = m['v'] * r[:, None]
            out.append(g.pintar(g.poner(dict(m, n=g.normales(m['v'], m['f'])), None, s.H(unit([0, 1, -.12])) + [0, .36, 0]), a['pompon']))
        return g.juntar(*out)

    def velo(s):
        """Velo o hiyab: cubre el pelo, las orejas y el cuello, y cae sobre los hombros."""
        a = s.cfg['accesorios']['velo']
        if not a:
            return None
        cy, ch = -.07 * s.alto, .80 * s.alto

        def tela(p):
            x, y, z = p.T
            cae = suave(-.50, -1.0, y)
            onda = (.026 * np.sin(10.5 * (y + .34 * x + .10 * np.abs(x)) + .6 * np.sin(3 * x)) + .010 * np.sin(21 * (y + .42 * x) + 1.3)) * cae * suave(-.75, .15, z)
            onda = onda + .020 * np.sin(8 * np.arctan2(x, z)) * suave(-.45, -1.2, y) * suave(.15, -.6, z)
            d = g.unir(s.f(p) - .135 - .03 * suave(.3, 1.0, y), g.capsula(p, (0, -.62, -.04), (0, -1.30, -.02), .69, .68), .22)
            d = g.unir(d, g.elipsoide(p - np.array([0, -1.55, .02]), (1.13, .53, .90)), .20) - onda
            d = g.cortar(d, -1.60 - .42 * suave(-.1, .75, z) * suave(.95, .1, np.abs(x + .10)) - y, .06)
            cara = (np.sqrt((x / (.70 * s.ax / .92)) ** 2 + (np.abs((y - cy) / ch)) ** 2.4) - 1) * .70
            return g.cortar(d, -np.maximum(cara, .12 - z), .07)
        m = g.implicita(tela, (-1.3, -2.2, -1.3), (1.3, 1.4, 1.25), .040)
        return g.pintar(m, a['color'])

    def debajo_de_gorra(s, m):
        """Aplasta el pelo que queda dentro de la gorra y el que chocaría con la visera."""
        v = m['v']
        if s.cubre == 'gorro':
            d, frente = v @ s.inclina - .20, np.zeros(len(v))
        else:
            d = v @ unit([0, 1, -.16]) - .26
            frente = np.zeros(len(v)) if s.cubre == 'sombrero' or s.cfg['accesorios']['gorra']['atras'] else suave(1.35, 1.0, np.abs(np.arctan2(v[:, 0], v[:, 2])))
        w = suave(-.02 - .26 * frente, .02 - .10 * frente, d)
        r = np.maximum(s.f(v), 0)
        tope = .055 + .10 * np.exp(-np.maximum(d, 0) * 9) * (1 - .8 * frente)
        k = 1 - w + w * np.minimum(1, tope / np.maximum(r, .055))
        x = np.maximum(-d, 0)                                                                 # al salir, el pelo se abre de a poco
        sale = (.15 if s.cubre == 'gorro' else .17) + 1.1 * x + 40 * np.maximum(x - .22, 0) ** 2
        k = np.minimum(k, np.where(frente > .3, 1, sale / np.maximum(r, .05)))
        base = s.H(unit(v))
        v = base + (v - base) * k[:, None]
        return dict(m, v=v, n=g.normales(v, m['f']))

    def aretes(s):
        a = s.cfg['accesorios']['aretes']
        if not a or s.cubre == 'velo':
            return None
        out = []
        for k in (1, -1):
            base = np.array([(s.ax + .085) * k, -.42 * (.5 + .5 * s.cfg['orejas']) , .02])
            out.append(g.poner(g.bola(.042, 16, 10), None, base) if a['tipo'] == 'punto' else g.poner(g.anillo(.105, .020, 28, 8), g.ry(PI / 2 - .35 * k), base - [0, .10, 0]))
        return g.pintar(g.juntar(*out), a['color'])


def curva_pareja(p, n):
    return g.parejo(p, n)
