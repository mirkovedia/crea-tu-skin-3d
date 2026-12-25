"""Huesos, poses y animaciones. Los nombres de los huesos siguen el estilo de Mixamo."""
import math
import numpy as np
import malla as g
from cuerpo import Cuerpo, BRAZO, ANTEBRAZO, MUSLO, PIERNA, MANO
from malla import PI, unit, suave, rot, rx, ry, rz

sin, cos = math.sin, math.cos
LADOS = {'Left': 1, 'Right': -1}
DEDOS = {'Left': ['Index', 'Middle', 'Ring', 'Pinky', 'Thumb'], 'Right': ['Pinky', 'Ring', 'Middle', 'Index', 'Thumb']}
CADERA_Y, CUELLO_Y, HOMBRO_Y = 2.02, 1.98, 1.43
PUNO = [(1.50, 1.62)] * 4


def marco(d, polo):
    """Ejes de un hueso: Y va a lo largo."""
    d = unit(d)
    x = np.cross(d, polo)
    x = unit(x) if np.linalg.norm(x) > 1e-6 else np.array([1., 0, 0])
    return np.stack([x, d, np.cross(x, d)], 1)


def marco_mano(dedos, palma):
    o = unit(dedos)
    n = unit(np.cross(o, palma))
    return np.stack([n, o, np.cross(n, o)], 1)


def doblar(a, b, polo, l1, l2):
    """Codo o rodilla: dónde queda la articulación para llegar de a hasta b."""
    a, v = np.asarray(a, float), np.asarray(b, float) - a
    L = np.linalg.norm(v)
    l = float(np.clip(L, abs(l1 - l2) + .001, l1 + l2 - .001))
    v = v / L
    m = (l1 * l1 - l2 * l2 + l * l) / (2 * l)
    o = np.asarray(polo, float) - v * (np.asarray(polo, float) @ v)
    return a + v * m + unit(o) * math.sqrt(max(0, l1 * l1 - m * m)), a + v * l


def bezier(P):
    """Curva de Bézier que imita una curva por cuatro puntos: así cada punto puede ser un hueso del cable."""
    Q = g.parejo(P, 40)
    u = np.linspace(0, 1, 41)
    b = np.stack([(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3], 1)
    r = Q - b[:, :1] * Q[0] - b[:, 3:] * Q[-1]
    X = np.linalg.lstsq(b[:, 1:3], r, rcond=None)[0]
    return Q[0], X[0], X[1], Q[-1]


class Pose:
    """Todo lo que define un instante."""
    def __init__(s, e):
        s.altura, s.vaiven, s.respira = CADERA_Y, 0., 0.
        s.torso = s.cabeza = (0, 0, 0)
        s.mira, s.boca, s.ancho_boca, s.ceja = (0, 0), 0., 1., 0.
        s.parpado = {'Left': 0., 'Right': 0.}
        s.brazo, s.dedos, s.pie = {}, {}, {}
        for n, k in LADOS.items():
            s.brazo[n] = e.brazo_quieto(k)
            s.dedos[n] = [(.18, .24)] * 4 + [(0, .12, 0, 0)]
            s.pie[n] = (np.array([e.cu.pie * k, 0, 0.]), (0, .14 * k, 0))

    def cerrar(s, k):
        for n in LADOS:
            s.parpado[n] = max(s.parpado[n], k)


class Esqueleto:
    def __init__(s, cfg, cabeza, cuerpo):
        s.cfg, s.ca, s.cu = cfg, cabeza, cuerpo
        s.cable = cfg['accesorios']['audifonos'] == 'cable'
        s.centro = np.array([0, 1.02 + .99 * (cabeza.alto - 1), 0])                              # centro de la cabeza sobre el cuello
        s.nombres, s.padre = [], {}
        for n, p in (('Root', None), ('Hips', 'Root'), ('Spine', 'Hips'), ('Torso', 'Spine'), ('Chest', 'Spine'), ('Neck', 'Chest'), ('Head', 'Neck')):
            s._hueso(n, p)
        for n in LADOS:
            for h, p in ((n + 'Eye', 'Head'), (n + 'Glint', n + 'Eye'), (n + 'Lid', 'Head'), (n + 'Brow', 'Head')):
                s._hueso(h, p)
        s._hueso('BocaAbierta', 'Head')
        s._hueso('BocaCerrada', 'Head')
        for n in LADOS:
            for h, p in ((n + 'Shoulder', 'Chest'), (n + 'Arm', n + 'Shoulder'), (n + 'ForeArm', n + 'Arm'), (n + 'Hand', n + 'ForeArm')):
                s._hueso(h, p)
            for f in DEDOS[n]:
                s._hueso(n + 'Hand' + f + '1', n + 'Hand')
                s._hueso(n + 'Hand' + f + '2', n + 'Hand' + f + '1')
        for n in LADOS:
            for h, p in ((n + 'UpLeg', 'Hips'), (n + 'Leg', n + 'UpLeg'), (n + 'Foot', n + 'Leg')):
                s._hueso(h, p)
        if s.cable:
            for h in ('CableL0', 'CableL1', 'CableL2', 'CableR0', 'CableR1', 'CableR2', 'CableS', 'CableM1', 'CableM2', 'CableM3', 'CableP1', 'CableP2', 'CableP3'):
                s._hueso(h, 'Root')
            s.union = np.array([.05, 1.52, s.cu.fz * s.cu.radio(1.52) + .05])
        s.indice = {n: i for i, n in enumerate(s.nombres)}
        s.o = cabeza.ojos()
        s.reposo = s.resolver(s._pose_reposo())

    def _hueso(s, n, p):
        s.nombres.append(n)
        s.padre[n] = p

    def brazo_quieto(s, k):
        ancho = 1.2 + (s.cu.hombro - .8) + (.06 if s.cu.tipo == 'hoodie' else 0)
        return dict(meta=np.array([k * ancho, 1.86, .1]), dedos=(.06 * k, -1, .12), palma=(-k, 0, .15), polo=(.35 * k, -.1, -1))

    def _pose_reposo(s):
        p = Pose(s)
        for n, k in LADOS.items():
            S = np.array([s.cu.hombro * k, CADERA_Y + HOMBRO_Y, 0])
            d = unit([.56 * k, -.83, .03])
            p.brazo[n] = dict(meta=S + d * (BRAZO + ANTEBRAZO - .002), dedos=d, palma=(-.83 * k, -.56, .10), polo=(.35 * k, -.1, -1))
            p.dedos[n] = [(0, 0)] * 4 + [(0, 0, 0, 0)]
            p.pie[n] = (np.array([s.cu.pie * k, 0, 0.]), (0, 0, 0))
        return p

    def resolver(s, p):
        """Pose -> posición, giro y escala de cada hueso en el mundo."""
        I, uno, nada = np.eye(3), np.ones(3), np.full(3, 1e-3)
        G = {'Root': (I, np.zeros(3), uno), 'Hips': (I, np.array([p.vaiven, p.altura - .08, 0]), uno)}
        R, t = rot(*p.torso), np.array([p.vaiven, p.altura, 0])
        en = lambda q: t + R @ np.asarray(q, float)
        G['Spine'] = (R, t, uno)
        G['Torso'] = (R, t, np.array([1 + p.respira, 1 + .6 * p.respira, 1 + p.respira]))
        G['Chest'], G['Neck'] = (R, en([0, .95, 0]), uno), (R, en([0, 1.80, 0]), uno)
        H, hp = R @ rot(*p.cabeza), en([0, CUELLO_Y, 0])
        G['Head'] = (H, hp, uno)
        ca = lambda q: hp + H @ (np.asarray(q, float) + s.centro)
        gx, gy = p.mira
        for n, k in LADOS.items():
            c = p.parpado[n]
            e = 1 + (.1 - 1) * c - (1 - c) * .16 * p.boca
            G[n + 'Eye'] = (H @ ry(.32 * k), ca(s.o[n]['centro'] + [.062 * gx, .045 * gy, -.012 * abs(gx)]), np.array([1, e, 1]))
            G[n + 'Glint'] = (*G[n + 'Eye'][:2], nada if c > .55 else uno)
            G[n + 'Lid'] = (H, ca([0, (e - 1) * .095, 0]), uno)
            G[n + 'Brow'] = (H, ca(s.ca.frente(.33 * k, .29, 0) + [0, .055 * p.ceja + .025 * max(0, gy) - .02 * c, 0]), uno)
        a = min(1, max((p.boca - .35) / .65, 1e-3))
        abierta = p.boca > .36
        G['BocaAbierta'] = (H, ca(s.ca.boca), np.array([(.7 + .3 * a) * p.ancho_boca, a, 1]) if abierta else nada)
        G['BocaCerrada'] = (H, ca(s.ca.frente(0, -.49 * s.ca.alto, 0)), nada if abierta else uno)
        for n, k in LADOS.items():
            A = p.brazo[n]
            S = en([s.cu.hombro * k, HOMBRO_Y, 0])
            E, W = doblar(S, A['meta'], A['polo'], BRAZO, ANTEBRAZO)
            M = marco_mano(A['dedos'], A['palma'])
            G[n + 'Shoulder'] = (R, en([.30 * k, 1.56, 0]), uno)
            G[n + 'Arm'], G[n + 'ForeArm'], G[n + 'Hand'] = (marco(E - S, A['polo']), S, uno), (marco(W - E, A['polo']), E, uno), (M, W, uno)
            for i, (f, J) in enumerate(zip(DEDOS[n], Cuerpo.dedos(k))):
                b, m, _ = [q * MANO for q in J]
                c = p.dedos[n][i]
                if i < 4:
                    R1, R2 = (rz(c[2]) if len(c) > 2 else I) @ rx(c[0]), rx(c[1])
                else:
                    R1, R2 = rz(k * c[0]) @ rx(c[1]) @ ry(k * c[2]), rz(k * c[3])
                G[n + 'Hand' + f + '1'] = (M @ R1, W + M @ b, uno)
                G[n + 'Hand' + f + '2'] = (M @ R1 @ R2, W + M @ b + M @ R1 @ (m - b), uno)
            f, r = p.pie[n]
            F = rot(*r)
            cad = np.array([s.cu.pie * .95 * k + p.vaiven, p.altura - .1, 0])
            K, T = doblar(cad, f + F @ np.array([0, .42, 0]), (0, 0, 1), MUSLO, PIERNA)
            G[n + 'UpLeg'], G[n + 'Leg'], G[n + 'Foot'] = (marco(K - cad, (0, 0, 1)), cad, uno), (marco(T - K, (0, 0, 1)), K, uno), (F, T, uno)
        if s.cable:
            S = en(s.union)
            for n, k in LADOS.items():
                e = ca(s.ca.salida_cable(k))
                alzado = float(suave(3.1, 4.2, G[n + 'Hand'][1][1]))                     # con el brazo arriba, el cable pasa por delante de la manga
                q = bezier([e, [(.98 - .10 * alzado) * e[0], e[1] - .42, e[2] + .16 + .42 * alzado], [.44 * k + S[0], S[1] + .36, S[2] - .02 + .10 * alzado], S])
                for i in range(3):
                    G['Cable' + n[0] + str(i)] = (I, q[i], uno)
            z = lambda x, y: s.cu.fz * math.sqrt(max(.01, s.cu.radio(max(y, 0.)) ** 2 - x * x))
            q = bezier([S, S + R @ np.array([.42, -.42, .04]), en([.63, .45, z(.63, .45) + .10]), en([.72, .02, z(.72, .02) + .07])])
            G['CableS'] = (I, S, uno)
            for i in (1, 2, 3):
                G['CableM' + str(i)] = (I, q[i], uno)
            G['CableP1'] = (I, q[3] + unit(q[3] - q[2]) * .12, uno)
            G['CableP2'] = (I, np.array([.755 * s.cu.k + p.vaiven, p.altura - .22, .50]), uno)
            G['CableP3'] = (I, np.array([.68 * s.cu.k + p.vaiven, p.altura - .40, .20]), uno)
        return G

    def relativo(s, G):
        """Giro medido desde la pose de reposo."""
        return {n: (G[n][0] @ s.reposo[n][0].T, G[n][1], G[n][2]) for n in s.nombres}

    def locales(s, G):
        A, out = s.relativo(G), {}
        for n in s.nombres:
            R, t, e = A[n]
            p = s.padre[n]
            out[n] = (R, t, e) if p is None else (A[p][0].T @ R, A[p][0].T @ (t - A[p][1]), e)
        return out

    def posar(s, v, n, J, W, G):
        """Mueve una malla con sus huesos."""
        A = s.relativo(G)
        R = np.stack([A[h][0] for h in s.nombres])
        T = np.stack([A[h][1] for h in s.nombres])
        E = np.stack([A[h][2] for h in s.nombres])
        esc = {h: E[i].copy() for i, h in enumerate(s.nombres)}
        for h in s.nombres:                                                                      # la escala del padre también cuenta
            if s.padre[h] and s.padre[h].endswith('Eye'):
                esc[h] = esc[h] * esc[s.padre[h]]
        E = np.stack([esc[h] for h in s.nombres])
        B = np.stack([s.reposo[h][1] for h in s.nombres])
        vv, nn = np.zeros_like(v), np.zeros_like(n)
        for i in range(J.shape[1]):
            j, w = J[:, i], W[:, i:i + 1]
            if w.max() <= 0:
                continue
            q = (v - B[j]) * E[j]
            vv += w * (np.einsum('nij,nj->ni', R[j], q) + T[j])
            nn += w * np.einsum('nij,nj->ni', R[j], n / np.maximum(E[j], .05))
        return vv, unit(nn)

    # ---------- animaciones: todas empiezan y terminan igual ----------
    def _pestaneo(s, t, momentos, T):
        k = 0.
        for x in momentos:
            d = (t - x + T / 2) % T - T / 2
            k = max(k, 1 - abs(d) / .10)
        return float(suave(0, .75, max(0, k)))

    def saludo(s, t, T):
        p, w, W, k = Pose(s), 2 * PI / T, 8 * PI * t / T, -1
        p.respira, p.boca, p.ceja, p.mira = .012 * sin(w * t), 1., 1., (.10, .05)
        p.torso, p.cabeza = (0, .02, .055 + .012 * sin(w * t)), (-.02 + .02 * sin(2 * w * t), .05 + .03 * sin(w * t), .12 + .025 * sin(w * t + .6))
        p.altura = CADERA_Y - .012 + .012 * cos(2 * w * t)
        x, y = 1.98, 4.62
        if s.ca.cubre == 'sombrero':                                                                     # la mano no choca con el ala
            x, y = (2.12, 4.45) if s.cfg['accesorios']['sombrero']['forma'] == 'bombin' else (2.10, 4.20)
        p.brazo['Right'] = dict(meta=np.array([k * (x + .16 * sin(W)), y, .5]), dedos=(k * (.12 + .42 * sin(W - .5)), 1, .05), palma=(0, 0, 1), polo=(.7 * k, -1, -.1))
        p.dedos['Right'] = [(-.05 + .05 * sin(W - 1), .02)] * 4 + [(.10, 0, 0, 0)]
        p.brazo['Left']['meta'] = p.brazo['Left']['meta'] + [.02 * sin(w * t), .01 * sin(2 * w * t), .03 * sin(w * t + .8)]
        p.cerrar(s._pestaneo(t, (1.9,), T))
        return p

    def relajado(s, t, T):
        p, w = Pose(s), 2 * PI / T
        p.respira, p.vaiven, p.altura = .012 * sin(2 * w * t), .035 * sin(w * t), CADERA_Y - .004
        p.torso, p.cabeza = (0, .05 * sin(w * t), -.018 * sin(w * t)), (.02 * sin(2 * w * t + 1), .20 * sin(w * t + .4), .05 * sin(w * t + 1.4))
        p.mira, p.ceja = (.55 * sin(w * t + .8), .1 * sin(2 * w * t)), .25 + .25 * sin(w * t)
        for n, k in LADOS.items():
            p.brazo[n]['meta'] = p.brazo[n]['meta'] + [.03 * sin(w * t), .012 * sin(2 * w * t), .04 * sin(w * t + k)]
            p.dedos[n] = [(.20 + .05 * sin(w * t + i * .5), .26) for i in range(4)] + [(0, .12, 0, 0)]
        p.cerrar(s._pestaneo(t, (1.4, 4.0, 4.35), T))
        return p

    def caminando(s, t, T):
        p, c = Pose(s), 4 * PI * t / T
        p.altura = CADERA_Y + .075 * abs(cos(c)) - .088
        p.torso, p.cabeza, p.ceja = (.07, .13 * sin(c), .03 * cos(c)), (-.04 + .02 * cos(2 * c), -.12 * sin(c), -.02 * cos(c)), .3
        for n, k in LADOS.items():
            a = c + (0 if k > 0 else PI)
            l, m, h = sin(a), max(0, cos(a)), sin(c + (PI if k > 0 else 0))
            p.pie[n] = (np.array([k * s.cu.pie, m * .30, l * .50]), (-.24 * l + m * .30, 0, 0))
            q = s.brazo_quieto(k)
            p.brazo[n] = dict(meta=np.array([q['meta'][0] - .07 * k, 1.90 + .14 * abs(h), .12 + .60 * h]), dedos=(.06 * k, -1, .12 + .32 * h), palma=(-k, 0, .15), polo=q['polo'])
            p.dedos[n] = [(.35, .45)] * 4 + [(0, .2, 0, 0)]
        p.cerrar(s._pestaneo(t, (1.1,), T))
        return p

    def baile(s, t, T):
        p, i = Pose(s), 16 * PI * t / T
        j = sin(i)
        up = max(0, j)
        p.altura, p.vaiven = CADERA_Y - .05 * up, .03 * sin(.5 * i)
        p.torso, p.cabeza = (.02 * j, .05 * sin(.25 * i), .035 * sin(.5 * i)), (.10 + .16 * up, .10 * sin(.25 * i), .09 * sin(.5 * i))
        p.ceja, p.boca = .4, .3
        p.cerrar(1.)
        x = 1.30 + (s.cu.hombro - .8)
        for n, k in LADOS.items():
            q = .5 + .5 * sin(i + (0 if k > 0 else PI))
            p.brazo[n] = dict(meta=np.array([k * (x + .05 * q), 2.42 + .16 * q, .42 + .10 * q]), dedos=(-.12 * k, .55 + .35 * q, .85), palma=(-k, -.15, .10), polo=(.6 * k, -.7, -.7))
            p.dedos[n] = [(1.15, 1.25)] * 4 + [(-.05, .45, .2, -.2)]
        p.pie['Left'] = (np.array([s.cu.pie, 0, 0.]), (-.24 * up, .14, 0))
        return p

    def pulgar(s, t, T):
        p, w = Pose(s), 2 * PI / T
        b = float(suave(0, 1, .5 + .5 * sin(2 * w * t)))
        p.respira, p.boca, p.ceja, p.mira = .012 * sin(w * t), 1., .9, (.15, .05)
        p.torso, p.cabeza, p.altura = (0, .10, .03), (-.02, .12, .13 + .02 * sin(w * t)), CADERA_Y - .012 * (1 - b)
        p.brazo['Right'] = dict(meta=np.array([-1.16 - (s.cu.hombro - .8), 2.92 + .05 * b, 1.28]), dedos=(.62, .10, .78), palma=(.78, 0, -.62), polo=(-.8, -1, -.3))
        p.dedos['Right'] = PUNO + [(.80, -.05, 0, -.06)]
        k = (t - 1.05) / .75
        p.parpado['Left'] = float(suave(0, .15, k) * suave(1, .85, k)) if 0 < k < 1 else 0.
        return p

    def explicando(s, t, T):
        p, w = Pose(s), 4 * PI / T
        habla = abs(sin(9 * w * t)) * (.55 + .45 * sin(2 * w * t + .7) ** 2)
        p.boca, p.ancho_boca = (.50 + .42 * habla if habla > .16 else 0.), .82 + .20 * sin(5 * w * t) ** 2
        p.torso, p.cabeza = (.03, .10 * sin(w * t), .030 * sin(w * t + .6)), (-.01 + .05 * sin(2 * w * t), .10 * sin(w * t + .3), .07 * sin(w * t))
        p.ceja, p.mira, p.vaiven = .45 + .25 * sin(w * t), (.05, .02), .03 * sin(w * t)
        for n, k in LADOS.items():
            q = sin(2 * w * t + (0 if k > 0 else 2.3))
            p.brazo[n] = dict(meta=np.array([k * (1.18 + .10 * q), 2.72 + .22 * q, 1.02 + .10 * cos(2 * w * t + k)]), dedos=(k * (.22 + .12 * q), .55 + .18 * q, .75), palma=(-k * .62, .62, -.35), polo=(.75 * k, -.8, -.5))
            p.dedos[n] = [(.14 + .10 * q + .03 * i, .22) for i in range(4)] + [(-.15, .10, 0, 0)]
        p.cerrar(s._pestaneo(t, (1.0, 3.1), T))
        return p

    def retrato(s, t, T):
        """Quieto y sonriendo, para la foto de perfil."""
        p = Pose(s)
        p.boca, p.ceja, p.mira = 1., .8, (.10, .04)
        p.cabeza, p.torso = (-.02, .08, .07), (0, .04, 0)
        return p

    def animaciones(s):
        return dict(Saludo=(s.saludo, 2.8), Relajado=(s.relajado, 6.), Baile=(s.baile, 5.2), Pulgar=(s.pulgar, 3.), Explicando=(s.explicando, 4.), Caminando=(s.caminando, 1.96))
