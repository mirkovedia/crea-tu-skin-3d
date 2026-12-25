"""Cuerpo, manos, ropa, zapatillas y estampados. Cada pieza se modela en el espacio del hueso que la mueve."""
import math
import os
import numpy as np
import malla as g
from malla import PI, unit, suave, rgb, tono, tinte

TORSO = [(.55, -.16), (.9, -.14), (.96, -.02), (.97, .3), (.93, .8), (.9, 1.2), (.845, 1.45), (.72, 1.65), (.50, 1.79), (.37, 1.84)]
BRAZO, ANTEBRAZO = .92, .86                                                  # largos
RB = (.25, .20, .1365)                                                       # radios: hombro, codo, muñeca
MUSLO, PIERNA = .757, .749
MANO = 1.28                                                                  # escala de la mano


class Cuerpo:
    def __init__(s, cfg):
        s.cfg = cfg
        s.c = cfg['cuerpo']['complexion']
        s.k = 1 + (s.c - 1) * .6                                             # brazos y piernas cambian menos que el torso
        s.fz = .76 * (1 + (s.c - 1) * .5)
        s.tipo = cfg['ropa']['arriba']['tipo']
        s.larga = s.tipo in ('manga_larga', 'hoodie', 'camisa', 'saco')
        s.pies = cfg['ropa']['abajo']['tipo']
        s.falda_o_vestido = s.pies in ('falda', 'vestido')
        t = np.linspace(0, 1, 73)
        P = np.c_[np.array(TORSO), np.zeros(len(TORSO))]
        s.perfil = g.curva(P, t)[:, :2]
        s.perfil[:, 0] *= 1 + (s.c - 1) * suave(1.85, 1.2, s.perfil[:, 1])
        if s.tipo == 'hoodie':
            s.perfil[:, 0] += .035 * suave(-.12, .1, s.perfil[:, 1]) * suave(1.8, 1.4, s.perfil[:, 1])
        s.hombro = .8 * (1 + (s.c - 1) * .8)
        s.pie = .40 * (1 + (s.c - 1) * .7)

    # ---------- torso ----------
    def radio(s, y):
        return np.interp(y, s.perfil[8:, 1], s.perfil[8:, 0])

    def pecho(s, x0, y0, d):
        """Lugar para apoyar un dibujo en la polera."""
        def lugar(x, y):
            X, Y = x + x0, y + y0
            r = s.radio(Y)
            z = s.fz * np.sqrt(np.clip(r * r - X * X, 1e-6, None))
            dr = (s.radio(Y + .01) - s.radio(Y - .01)) / .02
            n = unit(np.stack([X, -r * dr, z / s.fz ** 2], 1))
            return np.stack([X, Y, z], 1) + n * d, n
        return lugar

    def torso(s):
        P = s.perfil.copy()
        y = P[:, 1]
        if s.pies != 'vestido':
            P[:, 0] -= .010 * np.exp(-((y - .035) / .012) ** 2) * (P[:, 0] > .85)              # costura
        if s.tipo == 'hoodie':
            P[:, 0] *= 1 - .055 * suave(.24, .16, y)                                           # puño de abajo
        m = g.torno(P, 84, 1, s.fz)
        v = m['v']
        th, y = np.arctan2(v[:, 0], v[:, 2] / s.fz), v[:, 1]
        k = .016 * np.sin(7 * th + 1.3) * np.exp(-np.maximum(y + .02, 0) / .34) + .010 * np.sin(4 * th - 2.1 * y + .5) * np.exp(-((y - .55) / .40) ** 2)
        k = k + .012 * np.exp(-((np.abs(np.abs(th) - PI / 2) - .42) / .16) ** 2) * np.exp(-((y - 1.05) / .28) ** 2) * np.cos(9 * (y - 1.05))
        if s.pies == 'vestido':                                                                # sin arrugas donde nace la falda
            k = k * suave(.55, .85, y)
        if s.tipo == 'hoodie':
            k = np.where(y < .17, .006 * np.cos(66 * th), k)
        m['v'] = v + unit(v * [1, 0, 1]) * (k * suave(-.15, -.06, y))[:, None]
        m['n'] = g.normales(m['v'], m['f'])
        return m

    def cuello_ropa(s):
        if s.tipo in ('camisa', 'camisa_corta', 'saco'):
            return s.cuello_camisa(.52, (.17, 1.51)) if s.tipo == 'saco' else s.cuello_camisa()
        if s.tipo != 'hoodie' or s.cfg['accesorios']['velo']:                                 # con velo, la capucha no va
            m = g.poner(g.anillo(.42, .05, 84, 14), g.rx(PI / 2), (0, 1.83, .015))
            a = np.arctan2(m['v'][:, 0], m['v'][:, 2])
            m['v'] = m['v'] + m['n'] * (.0035 * np.cos(60 * a))[:, None]
            return m

        def capucha(p):                                                                       # capucha caída sobre la espalda
            a = np.arctan2(p[:, 0], p[:, 2])
            at = suave(.2, -1, np.cos(a))
            r = np.hypot(p[:, 0], p[:, 2] / .92) - (.50 + .06 * at)
            aro = np.hypot(r, (p[:, 1] - 1.80 - .10 * at) / 1.15) - (.085 + .075 * at)
            q = (p - np.array([0, 1.52, -.66])) @ g.rx(-.22)
            bolsa = g.elipsoide(q, (.50, .44, .20))
            return g.unir(aro, bolsa, .16)
        return g.implicita(capucha, (-.85, 1.0, -1.05), (.85, 2.15, .72), .042)

    def detalles_hoodie(s):
        """Bolsillo canguro y cordones."""
        borde = np.array([(-.46, -.22), (.46, -.22), (.46, .02), (.27, .24), (-.27, .24), (-.46, .02)])
        f = g.polilinea(borde)
        m = g.relieve(lambda p: f(p) - .02, (-.52, -.28), (.52, .30), .022, .022, s.pecho(0, .52, .026), .016)
        z = lambda x, y: s.pecho(0, 0, .03)(np.array([x]), np.array([y]))[0][0]
        col = s.cfg['ropa']['arriba']
        e = col.get('estampado')
        fin = 1.42 if e and e['lugar'] == 'centro' else 1.24
        cord = [g.fino([z(.13 * k, 1.66), z(.16 * k, (1.66 + fin) / 2 + .03), z(.15 * k, fin)], .020, .9, 14, 8) for k in (1, -1)]
        return g.pintar(m, tono(col['color'], '#0e0b10', .10)), g.pintar(g.juntar(*cord), col.get('cordon') or '#fbf6ee')

    # ---------- camisa y saco ----------
    def cuello_camisa(s, r=.60, punta=(.27, 1.47), alto=1.905, dentro=.385, hasta=.15, sube=.052):
        """Cuello con dos puntas, doblado sobre los hombros."""
        out = []
        for k in (1, -1):
            a = np.linspace(PI, hasta, 34)
            f = suave(1.25, .15, a) if hasta < .5 else suave(1.7, hasta, a)
            arriba = np.stack([dentro * np.sin(a) * k, alto - .055 * f, dentro * .96 * np.cos(a) + .015], 1)
            y = np.interp(-r, -s.perfil[8:, 0], s.perfil[8:, 1])
            abajo = np.stack([r * np.sin(a) * k, np.full(34, y + .034), s.fz * r * np.cos(a)], 1)
            pico = s.pecho(0, 0, sube)(np.array([punta[0] * k]), np.array([punta[1]]))[0]
            f = f[:, None]
            abajo = abajo * (1 - f ** 1.6) + pico * f ** 1.6
            u = np.linspace(0, 1, 11)[None, :, None]
            P = arriba[:, None] * (1 - u) + abajo[:, None] * u
            sale = unit(np.stack([np.sin(a) * k, np.full(34, .75), np.cos(a)], 1))[:, None]
            out.append(g.lamina(P + sale * (.070 * np.sin(PI * u ** .8)), .034))
        return g.juntar(*out)

    def _sobre(s, f, caja, y0, d, grosor=.011, paso=.0105, x0=0.):
        """Lámina con la forma f(x, y), apoyada sobre el pecho."""
        return g.relieve(f, (-caja[0], -caja[1]), caja, paso, grosor, s.pecho(x0, y0, d), .010)

    def _boton(s, x, y, r, d):
        p, n = s.pecho(0, 0, d)(np.array([x]), np.array([y]))
        return g.poner(g.bola((r, r, r * .42), 16, 8), np.stack([[1., 0, 0], np.cross(n[0], [1., 0, 0]), n[0]], 1), p[0])

    def _linea(s, puntos, r, d):
        """Costura o borde: una línea fina sobre el pecho."""
        P = g.parejo([s.pecho(0, 0, d)(np.array([x]), np.array([y]))[0][0] for x, y in puntos], 30)
        return g.tubo(P, r, 6)

    def corbata(s, d, dentro=None):
        nudo = g.polilinea([(-.078, .62), (.078, .62), (.050, .50), (-.050, .50)])
        hoja = g.polilinea([(-.046, .51), (.046, .51), (.104, -.50), (0, -.63), (-.104, -.50)])
        f = lambda p: hoja(p) - .006
        return g.juntar(s._sobre(lambda p: nudo(p) - .014, (.12, .68), 1.10, d + .018, .018), s._sobre((lambda p: g.cortar(f(p), dentro(p))) if dentro else f, (.14, .68), 1.10, d, .012))

    def detalles_camisa(s):
        """Tapa de los botones, botones y bolsillo. Devuelve lo del color de la camisa y lo de color propio."""
        r = s.cfg['ropa']['arriba']
        claro = rgb(r['color']).mean() > .12
        hilo = tono(r['color'], '#0e0b10' if claro else '#fbf6ee', .30 if claro else .22)
        tapa = g.polilinea([(-.056, -.86), (.056, -.86), (.056, .78), (-.056, .78)])
        tela = [s._sobre(lambda p: tapa(p) - .006, (.08, .90), .90, .018)]
        out = [g.pintar(s._linea([(x, .08), (x, .9), (x, 1.62)], .0055, .026), hilo) for x in (-.058, .058)]
        if not r['estampado']:
            b = [(-.12, .13), (-.12, -.10), (0, -.15), (.12, -.10), (.12, .13)]
            tela.append(s._sobre(lambda p: g.polilinea(b)(p) - .012, (.16, .19), 1.13, .020, x0=.40))
            out.append(g.pintar(s._linea([(.40 - .125, 1.13 + .105), (.40, 1.13 + .105), (.40 + .125, 1.13 + .105)], .0055, .032), hilo))
        boton = r['botones'] or tono(r['color'], '#0e0b10' if claro else '#fbf6ee', .45 if claro else .8)
        out.append(g.pintar(g.juntar(*[s._boton(0, y, .032, .030) for y in (1.40, 1.12, .84, .56, .28)]), boton))
        if r['corbata']:
            out.append(g.pintar(s.corbata(.040), r['corbata']))
        return g.juntar(*tela), g.juntar(*out)

    def detalles_saco(s):
        """Solapas, camisa de abajo, corbata y botones."""
        r = s.cfg['ropa']['arriba']
        v = g.polilinea([(-.33, .58), (.33, .58), (.015, -.40), (-.015, -.40)])
        out = [g.pintar(s._sobre(v, (.38, .64), 1.18, .016), r['camisa'])]
        if r['corbata']:
            out.append(g.pintar(s.corbata(.032, lambda p: v(p - [0, .08])), r['corbata']))
        else:
            out.append(g.pintar(g.juntar(*[s._boton(0, y, .026, .028) for y in (1.42, 1.20, .98)]), tono(r['camisa'], '#0e0b10', .35)))
        sol = [s.cuello_camisa(.66, (.44, 1.50), 1.845, .455, .62, .070)]
        for k in (1, -1):
            f = g.polilinea([(.27 * k, .56), (.38 * k, .44), (.53 * k, .30), (.405 * k, .235), (.46 * k, .13), (.02 * k, -.47), (-.03 * k, -.40), (.235 * k, .42)])
            sol.append(s._sobre(lambda p: f(p) - .010, (.60, .62), 1.18, .044 if k > 0 else .038, .013))
            b = g.polilinea([(-.15, -.035), (.15, -.035), (.15, .035), (-.15, .035)])
            sol.append(s._sobre(lambda p: b(p) - .010, (.19, .08), .34, .022, .012, x0=.47 * k))
        oscura = rgb(r['color']).mean() < .06
        out.append(g.pintar(s._linea([(0, .74), (.02, .40), (.03, .05), (.05, -.10)], .013, .004), tono(r['color'], '#0e0b10', .7)))
        out.append(g.pintar(g.juntar(*[s._boton(.075, y, .040, .018) for y in (.60, .32)]), r['botones'] or tono(r['color'], '#fbf6ee' if oscura else '#0e0b10', .30)))
        return g.juntar(*sol), g.juntar(*out)

    def cuello(s):
        return g.poner(g.torno([(0, -.25), (.36, -.25), (.38, -.22), (.33, .22), (.31, .25), (0, .25)], 48), None, (0, 1.98, 0))

    # ---------- brazos: van derechos del hombro a la muñeca y se doblan en el codo ----------
    @staticmethod
    def peso_codo(y):
        """Cuánto sigue cada punto al antebrazo."""
        return suave(BRAZO - .17, BRAZO + .17, y)

    def manga(s):
        """Manga corta o larga, con su puño."""
        k = s.k
        if not s.larga:
            P, n = [(0, -.335), (.19, -.285), (.285, -.17), (.322, 0), (.350, .3), (.385, .66), (.37, .69), (.34, .68), (.3, .5)], 57
        else:
            P, n = [(0, -.335), (.19, -.285), (.285, -.17), (.320, 0), (.325, .3), (.290, .66), (.264, .92), (.252, 1.12), (.228, 1.42), (.205, 1.58), (.176, 1.62), (.180, 1.71), (.166, 1.74), (.140, 1.72)], 97
        P = g.curva(np.c_[np.array(P), np.zeros(len(P))], np.linspace(0, 1, n))[:, :2]
        P[:, 0] = np.maximum(P[:, 0], 0) * k
        m = g.torno(P, 48)
        v = m['v']
        th, y = np.arctan2(v[:, 0], v[:, 2]), v[:, 1]
        f = (.010 * np.sin(5 * th + .7) * suave(.05, .45, y) + .008 * np.sin(3 * th + 9 * y) * np.exp(-((y - .25) / .16) ** 2)) * suave(.9, .6, y)
        if s.larga:
            f = f + .009 * np.sin(4 * th + 7 * y) * np.exp(-((y - 1.02) / .22) ** 2) + .009 * np.sin(20 * y) * np.exp(-((y - 1.50) / .10) ** 2)
        m['v'] = v + unit(v * [1, 0, 1]) * f[:, None]
        m['n'] = g.normales(m['v'], m['f'])
        return m

    def brazo(s):
        r0, r1, r2 = RB[0] * s.k, RB[1] * s.k, RB[2]
        L = BRAZO + ANTEBRAZO
        a = np.linspace(0, PI / 2, 8)
        t = np.linspace(0, 1, 34)
        y = t * L
        r = np.interp(y, [0, BRAZO, L], [r0, r1, r2])
        r = np.convolve(np.pad(r, 4, 'edge'), np.ones(9) / 9, 'valid')
        P = [(r0 * math.sin(x), -r0 * math.cos(x)) for x in a[:-1]] + list(zip(np.r_[r0, r[1:-1], r2], y)) + [(r2 * math.cos(x), L + r2 * math.sin(x)) for x in a[1:]]
        P[0], P[-1] = (0, -r0), (0, L + r2)
        return g.torno(P, 32)

    def codo(s):
        """Bola que da volumen al codo cuando se dobla."""
        return g.bola((.264 * .93 if s.larga else RB[1] * .97) * s.k, 26, 18)

    @staticmethod
    def dedos(k):
        """Base, mitad y punta de cada dedo; el último es el pulgar."""
        out, largo = [], (.13, .165, .165, .13)
        for i in range(4):
            R = g.rot(.14, 0, -((i - 1.5) * .08))
            c, d, h = np.array([(i - 1.5) * .0885, .41, .012]), R @ np.array([0, 1., 0]), largo[i] / 2
            out.append((c - d * (h + .030), c + d * .012, c + d * h))
        d = g.rz(.75 * k) @ np.array([0, 1., 0])
        c = np.array([-.19 * k, .22, .04])
        return out + [(c - d * .105, c + d * .004, c + d * .068)]

    def mano(s, k):
        """Mano con dos huesos por dedo. Devuelve la malla y los pesos (palma, y dos por dedo)."""
        J = s.dedos(k)
        r = [.041] * 4 + [.050]

        def f(p):
            palma = g.caja(p - np.array([0, .2, 0]), (.158, .150, .076), .068)
            base = g.unir(palma, g.capsula(p, (0, 0, 0), (0, .10, 0), RB[2] / MANO, .112), .05)
            d = base
            for i, (a, b, c) in enumerate(J):
                q = np.minimum(g.capsula(p, a, b, r[i]), g.capsula(p, b, c, r[i]))
                d = np.minimum(d, g.unir(base, q, .040 if i == 4 else .028))
            return d
        m = g.implicita(f, (-.36, -.14, -.13), (.36, .60, .15), .0125, 3)
        v = m['v']
        col = np.tile(rgb(s.cfg['piel']), (len(v), 1))
        for a, b, t in J:
            col = tinte(col, tono(s.cfg['piel'], '#e0553f', .34), .5 * np.exp(-(np.linalg.norm(v - t - unit(t - a) * .03, axis=1) / .045) ** 2))
        W = np.zeros((len(v), 11))
        D = np.stack([np.minimum(g.capsula(v, a, b, 0), g.capsula(v, b, t, 0)) for a, b, t in J], 1)
        cual = D.argmin(1)
        for i, (a, b, t) in enumerate(J):
            d = unit(t - a)
            y = (v - a) @ d
            w = suave(r[i] + .035, r[i] + .006, D[:, i]) * (cual == i) * suave(-.012, .040, y)
            q = suave(-.030, .030, (v - b) @ d)
            W[:, 1 + 2 * i], W[:, 2 + 2 * i] = w * (1 - q), w * q
        W[:, 0] = 1 - W[:, 1:].sum(1)
        m['v'], m['c'] = v * MANO, col
        return m, W

    # ---------- piernas ----------
    def cadera(s, k):
        return np.array([s.pie * .95 * k, 1.92, 0])

    def tobillo(s, k):
        return np.array([s.pie * k, .42, 0])

    def rodilla(s, k):
        a, b = s.cadera(k), s.tobillo(k)
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        m = (MUSLO ** 2 - PIERNA ** 2 + L * L) / (2 * L)
        p = np.array([0, 0, 1.]) - d * d[2]
        return a + d * m + unit(p) * math.sqrt(max(0, MUSLO ** 2 - m * m))

    def _pierna(s, k):
        a, b, c = s.cadera(k), s.rodilla(k), s.tobillo(k)
        eje, w = unit(c - b), s.k
        corto = s.cfg['ropa']['abajo']['tipo'] == 'short'

        def f(p):
            d = np.minimum(g.capsula(p, a, b, .42 * w, .39 * w), g.capsula(p, b, c + eje * .4, .39 * w, .372 * w))
            d = g.cortar(d, (p - c) @ eje - .075, .07)
            d = g.unir(d, g.elipsoide(p - np.array([0, 1.94, 0]), (.775 * s.c, .40, .57 * w)), .16)
            d = d + .007 * np.sin(26 * p[:, 1] + 3 * np.sin(2.5 * np.arctan2(p[:, 0] - s.pie * k, p[:, 2]))) * np.exp(-((p[:, 1] - .50) / .13) ** 2)
            if corto:
                d = g.cortar(d - .018 * suave(1.35, 1.0, p[:, 1]), 1.02 - p[:, 1], .05)
            return g.cortar(d, -(k * p[:, 0]) + .010 - .09 * suave(1.45, 1.62, p[:, 1]), .035)
        return f

    def pesos_pierna(s, v, k):
        """Cuánto sigue cada punto a la cadera, al muslo y a la pierna."""
        y, ky = v[:, 1], s.rodilla(k)[1]
        u, q = suave(1.98, 1.55, y), suave(ky + .17, ky - .17, y)
        return np.stack([1 - u, u * (1 - q), u * q], 1)

    def pantalon(s, k):
        ab = 1.0 if s.cfg['ropa']['abajo']['tipo'] == 'short' else .30
        x = .95 * max(1, s.c)
        m = g.implicita(s._pierna(k), (-x if k < 0 else -.12, ab - .08, -.74), (.12 if k < 0 else x, 2.42, .74), .040, 3)
        y, n = m['v'][:, 1], m['n'].copy()
        n[:, 1] *= 1 - .8 * suave(.58, .80, y) * suave(1.78, 1.45, y)                             # la rodilla no marca una línea de luz
        return dict(m, n=unit(n))

    def pierna_piel(s, k):
        a, b, c = s.cadera(k), s.rodilla(k), s.tobillo(k)
        m = g.juntar(g.capsula_malla(a - [0, .25, 0], b, .300 * s.k, .235 * s.k, 30, 8), g.capsula_malla(b, c, .232 * s.k, .165 * s.k, 30, 8))
        return m

    def media(s, k):
        c = s.tobillo(k)
        return g.poner(g.torno([(.12, -.05), (.215, -.05), (.222, .12), (.228, .20), (.205, .215), (.15, .20)], 32), None, c)

    def falda(s):
        """Falda con vuelo, o la parte de abajo de un vestido, que nace de la cintura sin cortes."""
        fin = {'corta': 1.16, 'media': .78, 'larga': .37}[s.cfg['ropa']['abajo']['largo']]
        vuelo = s.cfg['ropa']['abajo']['vuelo']
        r = {'corta': 1.12, 'media': 1.17, 'larga': 1.20}[s.cfg['ropa']['abajo']['largo']] * vuelo
        ruedo = [(r - .10, fin + .05), (r - .02, fin - .03), (r, fin)]
        if s.pies == 'vestido':
            t = 2.02
            P = [(.86, 1.75)] + ruedo + [(1.00 + (r - 1.00) * .55, (fin + 1.62) / 2), (1.005, 1.72), (.985, t), (s.radio(.30) / s.c + .010, t + .30), (s.radio(.50) / s.c + .006, t + .50), (s.radio(.54) / s.c - .02, t + .54)]
        else:
            P = [(.80, 1.60)] + ruedo + ([(1.00 + .6 * (vuelo - 1), 1.45)] if s.cfg['ropa']['abajo']['largo'] == 'corta' else [((r + 1.03 + .6 * (vuelo - 1)) / 2, (fin + 1.45) / 2), (1.00 + .6 * (vuelo - 1), 1.45)]) + [(.90, 1.72), (.80, 1.92), (.60, 2.02)]
        ez = s.fz if s.pies == 'vestido' else .80
        P = g.curva(np.c_[np.array(P), np.zeros(len(P))], np.linspace(0, 1, 65))[:, :2]
        P[:, 0] *= s.c
        m = g.torno(P, 96, 1, ez)
        v = m['v']
        th = np.arctan2(v[:, 0], v[:, 2] / ez)
        m['v'] = v + unit(v * [1, 0, 1]) * (.040 * np.sin(18 * th) * suave(1.85, 1.25, v[:, 1]))[:, None]
        m['n'] = g.normales(m['v'], m['f'])
        if s.pies == 'vestido':                                                                # cinta de la cintura
            a = np.linspace(0, 2 * PI, 90)
            r = s.radio(.46) + .010
            m = g.juntar(m, g.tubo(np.stack([r * np.sin(a), np.full(90, t + .46), s.fz * r * np.cos(a)], 1), .024, 8, (0, 1, 0), .7))
        return m

    def franja(s, k, donde):
        """Líneas finas a los costados del pantalón o de la manga."""
        out = []
        if donde == 'pantalon':
            f = s._pierna(k)
            y = np.linspace(1.86, 1.07 if s.cfg['ropa']['abajo']['tipo'] == 'short' else .385, 48)
            for o in (-.2, .2):
                az = k * PI / 2 + o
                d = np.array([math.sin(az), 0, math.cos(az)])
                c = np.stack([np.interp(y, [.42, s.rodilla(k)[1], 1.92], [s.tobillo(k)[j], s.rodilla(k)[j], s.cadera(k)[j]]) for j in range(3)], 1)
                c[:, 1] = y
                lo, hi = np.zeros(48), np.full(48, 1.1)
                for _ in range(24):
                    m = (lo + hi) / 2
                    q = f(c + d * m[:, None]) < 0
                    lo, hi = np.where(q, m, lo), np.where(q, hi, m)
                out.append(g.tubo(c + d * (lo + .002)[:, None], .0125, 8, d))
        else:
            y = np.linspace(-.27, 1.55 if s.larga else .655, 60)
            P = s.manga()['v']
            for o in (-.21, .21):
                th = k * PI / 2 + o
                d = np.array([math.sin(th), 0, math.cos(th)])
                a = np.arctan2(P[:, 0], P[:, 2])
                cerca = np.abs(np.angle(np.exp(1j * (a - th)))) < .09
                q = P[cerca]
                r = np.hypot(q[:, 0], q[:, 2])
                rr = np.array([r[np.argsort(np.abs(q[:, 1] - h))[:8]].max() for h in y])
                rr = np.convolve(np.pad(rr, 2, 'edge'), np.ones(5) / 5, 'valid')
                c = d * rr[:, None]
                c[:, 1] = y
                out.append(g.tubo(c + d * .004, .0125, 8, d))
        return g.juntar(*out)

    # ---------- zapatillas: origen en el piso, bajo el tobillo ----------
    @staticmethod
    def _planta(x, z, w, l0, l1, r):
        hw = w * (1 - .10 * suave(.05, -.35, z))
        q = np.stack([np.abs(x) - hw + r, np.abs(z - (l0 + l1) / 2) - (l1 - l0) / 2 + r], 1)
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r

    def suela(s, n=72):
        f = lambda x, z: s._planta(x, z, .292, -.37, .70, .23)
        a = np.linspace(0, 2 * PI, 721)[:-1]
        d = np.stack([np.sin(a), np.cos(a)], 1)
        lo, hi = np.zeros(720), np.full(720, .9)
        for _ in range(28):
            m = (lo + hi) / 2
            q = f(d[:, 0] * m, .165 + d[:, 1] * m) < 0
            lo, hi = np.where(q, m, lo), np.where(q, hi, m)
        c = d * lo[:, None] + [0, .165]
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]
        u = np.linspace(0, l[-1], n + 1)[:-1]
        c = np.stack([np.interp(u, l, np.r_[c[:, k], c[0, k]]) for k in (0, 1)], 1)
        t = np.roll(c, -1, 0) - np.roll(c, 1, 0)
        o = unit(np.stack([-t[:, 1], t[:, 0]], 1))
        o *= np.sign((o * (c - [0, .165])).sum())
        q, r = np.linspace(0, PI / 2, 6), .045
        P = [(r - r * math.sin(x), r - r * math.cos(x)) for x in q] + [(0, .066), (.0095, .0815), (.0095, .0845), (0, .099)] + [(r - r * math.cos(x), .146 - r + r * math.sin(x)) for x in q[1:]]
        v = np.concatenate([np.stack([c[:, 0] - o[:, 0] * i, np.full(n, y), c[:, 1] - o[:, 1] * i], 1) for i, y in P] + [[[0, 0, .165], [0, .146, .165]]])
        m, k = len(P), np.arange(n)
        j, w = (k + 1) % n, (m - 1) * n
        F = np.vstack([g.rejilla(m - 1, n), np.stack([np.full(n, m * n), k, j], 1), np.stack([np.full(n, m * n + 1), w + j, w + k], 1)])
        p = v[F]
        z = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        mal = np.einsum('ij,ij->i', z, p.mean(1) - [0, .073, .165]) < 0
        F[mal] = F[mal][:, ::-1]
        return dict(v=v, n=g.normales(v, F), f=F)

    def _empeine(s, p):
        y, z = p[:, 1], p[:, 2]
        alto = .345 + .15 * suave(.42, .02, z) - .045 * suave(.30, .66, z)
        a = g.cortar(s._planta(p[:, 0], z, .258, -.335, .655, .225), y - alto, .16)
        return g.unir(g.cortar(a, .06 - y, .02), g.capsula(p, (0, .30, 0), (0, .46 if s.cfg['ropa']['abajo']['tipo'] != 'pantalon' else .60, -.01), .245), .10)

    def empeine(s):
        return g.implicita(s._empeine, (-.32, .03, -.40), (.32, .74, .72), .030, 3)

    def cordones(s):
        out = []
        for j in range(4):
            z = .215 + .082 * j
            x = np.linspace(-.115, .115, 14)
            zz = z + .012 * np.cos(x / .115 * PI / 2)
            lo, hi = np.full(14, .05), np.full(14, .62)
            for _ in range(22):
                m = (lo + hi) / 2
                q = s._empeine(np.stack([x, m, zz], 1)) < 0
                lo, hi = np.where(q, m, lo), np.where(q, hi, m)
            out.append(g.tubo(np.stack([x, lo + .010, zz], 1), .0185 * np.sqrt(np.clip(1 - (np.abs(x) / .118) ** 6, .05, 1)), 8, (0, 1, 0)))
        return g.juntar(*out)

    # ---------- estampado ----------
    def _imprime(s, e, ancho, alto_max, x0, y0):
        """Dibujo e apoyado sobre el pecho, con el centro en (x0, y0)."""
        f2, prop = dibujo(e)
        if f2 is None:
            return None
        ancho = min(ancho, alto_max * prop)
        alto, esc = ancho / prop, ancho / 2
        m = g.relieve(lambda p: f2(p / esc) * esc, (-ancho / 2 - .02, -alto / 2 - .02), (ancho / 2 + .02, alto / 2 + .02), max(.0062, ancho / 62), .010, s.pecho(x0, y0, .012), .008)
        return g.pintar(m, e['color'])

    def estampado(s):
        """Dibujo de adelante y, en la espalda, un dibujo o el nombre con su número."""
        out = []
        e, t = s.cfg['ropa']['arriba']['estampado'], s.cfg['ropa']['arriba']['espalda']
        if e:
            ancho = {'grande': .80, 'mediano': .56, 'chico': .30}[e['tamano']]
            x0, y0 = {'centro': (0, 1.02), 'izquierda': (.40, 1.20), 'derecha': (-.40, 1.20)}[e['lugar']]
            capucha = s.tipo == 'hoodie' and e['lugar'] == 'centro'                            # entre los cordones y el bolsillo
            out.append(s._imprime(e, ancho, .56 if capucha else ancho * 1.05, x0, 1.08 if capucha else y0))
        if t:
            ancho = {'grande': .95, 'mediano': .70, 'chico': .40}[t['tamano']]
            atras = []
            if t['numero']:
                atras.append(s._imprime(dict(texto=t['numero'], color=t['color']), .95, .62, 0, .84))
            if t['texto'] or t['icono'] or t['imagen']:
                atras.append(s._imprime(t, ancho, .20 if t['numero'] else ancho, 0, 1.32 if t['numero'] else 1.0))
            out += [g.poner(m, g.ry(PI)) for m in atras if m is not None]
        out = [m for m in out if m is not None]
        return g.juntar(*out) if out else None


ICONOS = {
    'estrella': [[(math.sin(i * PI / 5) * r, math.cos(i * PI / 5) * r) for i in range(10) for r in [1 if i % 2 == 0 else .46]]],
    'rayo': [[(.15, 1), (-.62, -.12), (-.08, -.12), (-.25, -1), (.62, .22), (.06, .22), (.42, 1)]],
    'codigo': [[(-.42, .62), (-1, 0), (-.42, -.62), (-.27, -.45), (-.70, 0), (-.27, .45)], [(.42, .62), (1, 0), (.42, -.62), (.27, -.45), (.70, 0), (.27, .45)], [(.06, .72), (.24, .72), (-.06, -.72), (-.24, -.72)]],
    'diamante': [[(0, 1), (.78, 0), (0, -1), (-.78, 0)]],
}


def dibujo(e):
    """Texto, icono o imagen -> distancia 2D con ancho -1..1, y proporción ancho/alto."""
    from PIL import Image, ImageDraw, ImageFont
    from scipy import ndimage
    N = 900
    if e.get('imagen'):                                                                       # un PNG propio, a un color
        im = Image.open(os.path.expanduser(e['imagen'])).convert('RGBA')
        im.thumbnail((N, N))
        a = np.asarray(im).astype(float) / 255
        k = a[..., 3] > .5 if a[..., 3].min() < .5 else a[..., :3].mean(-1) < .5
    elif e.get('texto'):
        fuente = None
        for ruta in ('DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'LiberationSans-Bold.ttf', 'Arial Bold.ttf', 'arialbd.ttf'):
            try:
                fuente = ImageFont.truetype(ruta, 260)
                break
            except OSError:
                pass
        if fuente is None:
            try:
                fuente = ImageFont.load_default(260)
            except TypeError:                                                                 # Pillow viejo: solo trae una letra chica
                raise SystemExit('Para poner texto en la ropa hace falta Pillow 10.1 o más nuevo: pip install -U pillow --break-system-packages')
        im = Image.new('L', (260 * (len(e['texto']) + 2), 520), 0)
        ImageDraw.Draw(im).text((130, 90), e['texto'], fill=255, font=fuente)
        k = np.asarray(im) > 127
    elif e.get('icono') in ICONOS or e.get('icono') in ('corazon', 'circulo'):
        im = Image.new('L', (N, N), 0)
        d = ImageDraw.Draw(im)
        Q = lambda x, y: (N / 2 + x * N * .42, N / 2 - y * N * .42)
        if e['icono'] == 'circulo':
            d.ellipse([*Q(-1, 1), *Q(1, -1)], fill=255)
        elif e['icono'] == 'corazon':
            t = np.linspace(0, 2 * PI, 200)
            d.polygon([Q(np.sin(a) ** 3, (13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 16) for a in t], fill=255)
        else:
            for P in ICONOS[e['icono']]:
                d.polygon([Q(x, y) for x, y in P], fill=255)
        k = np.asarray(im) > 127
    else:
        return None, 1
    fy, fx = np.where(k)
    if not len(fy):
        return None, 1
    k = np.pad(k[fy.min():fy.max() + 1, fx.min():fx.max() + 1], 40)
    H, W = k.shape
    w, h = W - 80, H - 80
    dist = (ndimage.distance_transform_edt(~k) - ndimage.distance_transform_edt(k)) / (w / 2)

    def f(p):
        x, y = p[:, 0] * w / 2 + W / 2, H / 2 - p[:, 1] * w / 2
        return ndimage.map_coordinates(dist, [y, x], order=1, mode='nearest')
    return f, w / h
