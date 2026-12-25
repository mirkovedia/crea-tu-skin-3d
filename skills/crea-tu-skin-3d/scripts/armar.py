"""Junta las piezas del personaje: posición, huesos que las mueven y sombra de los rincones."""
import numpy as np
import malla as g
from malla import rgb, suave
from ficha import colores_de_material
from cabeza import Cabeza
from cuerpo import Cuerpo
from esqueleto import Esqueleto, LADOS, DEDOS

CLASE = {'piel': 'piel', 'pelo': 'pelo', 'ojos': 'ojos', 'brillo': 'luz', 'cejas': 'tela', 'boca': 'boca', 'arriba': 'tela', 'abajo': 'tela', 'tela': 'tela', 'liso': 'liso', 'metal': 'metal',
         'zapatilla': 'liso', 'suela': 'liso', 'estampado': 'tela', 'vidrio': 'liso'}


class Personaje:
    def __init__(s, cfg):
        s.cfg = cfg = colores_de_material(cfg)
        s.ca, s.cu = Cabeza(cfg), Cuerpo(cfg)
        s.esq = Esqueleto(cfg, s.ca, s.cu)
        s.piezas, s.solo_impresion = [], []
        s._cabeza()
        s._cuerpo()
        s._extras()
        s._sombra()

    # ---------- agregar ----------
    def _poner(s, malla, mat, m, W, grupo=None, tinte=None, imprime=True, color=None, oscuro=1.):
        """W: nombre de un hueso, o lista de (hueso, pesos)."""
        if m is None:
            return
        n = len(m['v'])
        w = np.zeros((n, len(s.esq.nombres)))
        for b, a in ([(W, 1.)] if isinstance(W, str) else W):
            w[:, s.esq.indice[b]] += a
        J = np.argsort(-w, 1)[:, :4]
        q = np.take_along_axis(w, J, 1)
        q[q < .004] = 0
        q /= q.sum(1, keepdims=True)
        c = m.get('c')
        if tinte is not None:                                                  # el color va en el material, así se puede cambiar después
            c = np.full((n, 3), oscuro)
        elif color is not None:
            c = np.tile(rgb(color), (n, 1))
        s.piezas.append(dict(malla=malla, mat=mat, v=np.asarray(m['v'], float), n=np.asarray(m['n'], float), f=np.asarray(m['f']), c=np.asarray(c, float), ao=np.ones(n), J=J, W=q, grupo=grupo, tinte=tinte, imprime=imprime))

    def _fino(s, capa, mat, m, infla=.020, **k):
        """Detalle de la ropa: delgado en pantalla y más grueso en la figura, para que la impresora lo marque."""
        s._poner(capa, mat, m, 'Torso', 'torso', imprime=False, **k)
        if m is not None:
            s._poner(capa, mat, dict(m, v=m['v'] + m['n'] * infla), 'Torso', **k)
            s.solo_impresion.append(s.piezas.pop())

    def _en(s, m, hueso):
        """Del espacio de un hueso a la pose de reposo."""
        R, t, _ = s.esq.reposo[hueso]
        return g.poner(m, R, t)

    # ---------- cabeza ----------
    def _cabeza(s):
        ca, cfg = s.ca, s.cfg
        H = s.esq.reposo['Head'][1] + s.esq.centro
        en = lambda m: None if m is None else g.poner(m, None, H)
        s._poner('cabeza', 'piel', en(ca.cabeza()), 'Head', 'cabeza')
        p = ca.pelo()
        if p is not None:
            if ca.cubre in ('gorra', 'gorro', 'sombrero'):
                p = ca.debajo_de_gorra(p)
            if cfg['accesorios']['audifonos'] == 'vincha':
                p = ca.debajo_de_vincha(p)
            baja = suave(-.80, -1.45, p['v'][:, 1]) * .75                      # el pelo largo acompaña un poco al cuerpo
            s._poner('pelo', 'piel' if cfg['pelo']['estilo'] == 'rapado' else 'pelo', en(p), [('Head', 1 - baja), ('Chest', baja)], 'cabeza')
        s._poner('pelo', 'piel', en(ca.lados()), 'Head', 'cabeza')
        s._poner('barba', 'pelo', en(ca.barba()), 'Head', 'cabeza')
        for n, o in s.esq.o.items():
            s._poner('ojos', 'ojos', s._en(o['ojo'], n + 'Eye'), n + 'Eye')
            s._poner('ojos', 'brillo', s._en(o['brillo'], n + 'Eye'), n + 'Glint')
            s._poner('ojos', 'cejas', en(o['pestana']), n + 'Lid')
            s._poner('cejas', 'cejas', en(o['ceja']), n + 'Brow')
        s._poner('boca', 'boca', s._en(ca.boca_abierta(), 'BocaAbierta'), 'BocaAbierta')
        s._poner('boca', 'boca', en(ca.labios()), 'BocaCerrada')
        arm, vid = ca.lentes()
        s._poner('lentes', 'liso', en(arm), 'Head', 'accesorio', imprime=False)
        if arm is not None:
            s._poner('lentes', 'liso', en(ca.lentes(True)[0]), 'Head')
            s.solo_impresion.append(s.piezas.pop())
        s._poner('lentes', 'liso' if vid is not None and cfg['accesorios']['lentes']['oscuros'] else 'vidrio', en(vid), 'Head', imprime=False)
        s._poner('audifonos', 'liso', en(ca.audifonos()), 'Head', 'accesorio')
        s._poner('gorra', 'tela', en(ca.gorra()), 'Head', 'cabeza')
        s._poner('gorra', 'tela', en(ca.gorro()), 'Head', 'cabeza')
        s._poner('gorra', 'tela', en(ca.sombrero()), 'Head', 'cabeza')
        v = ca.velo()
        if v is not None:                                                      # arriba sigue a la cabeza; sobre los hombros, al cuerpo
            baja = suave(-.80, -1.40, v['v'][:, 1])
            s._poner('velo', 'tela', en(v), [('Head', 1 - baja), ('Torso', baja)], 'cabeza')
        s._poner('aretes', 'metal', en(ca.aretes()), 'Head', imprime=False)

    # ---------- cuerpo y ropa ----------
    def _cuerpo(s):
        cu, r = s.cu, s.cfg['ropa']
        T = s.esq.reposo['Torso'][1]
        en = lambda m: None if m is None else g.poner(m, None, T)
        cA, cB, cZ = r['arriba']['color'], r['abajo']['color'], r['zapatillas']
        piel, larga = s.cfg['piel'], cu.larga
        s._poner('arriba', 'arriba', en(cu.torso()), 'Torso', 'torso', tinte=cA)
        if cu.tipo == 'saco':                                                  # el cuello que asoma es el de la camisa
            s._fino('camisa', 'tela', en(cu.cuello_ropa()), color=r['arriba']['camisa'])
        elif cu.tipo in ('camisa', 'camisa_corta'):
            s._fino('arriba', 'arriba', en(cu.cuello_ropa()), tinte=cA)
        else:
            s._poner('arriba', 'arriba', en(cu.cuello_ropa()), 'Torso', 'torso', tinte=cA)
        s._poner('cuello', 'piel', en(cu.cuello()), 'Spine', 'torso', color=piel)
        if cu.tipo == 'hoodie':
            bol, cor = cu.detalles_hoodie()
            s._poner('arriba', 'arriba', en(bol), 'Torso', 'torso', tinte=cA, oscuro=.88)
            s._poner('cordones_hoodie', 'liso', en(cor), 'Torso', 'torso')
        if cu.tipo in ('camisa', 'camisa_corta', 'saco'):
            tela, otros = cu.detalles_saco() if cu.tipo == 'saco' else cu.detalles_camisa()
            s._fino('arriba', 'arriba', en(tela), tinte=cA, oscuro=.80 if cu.tipo == 'saco' else .90)
            s._fino('detalles', 'tela', en(otros), .026)
        s._fino('estampado', 'estampado', en(cu.estampado()), .024)
        corto = r['abajo']['tipo']
        for n, k in LADOS.items():
            def codo(m):
                w = cu.peso_codo(m['v'][:, 1])
                return [(n + 'Arm', 1 - w), (n + 'ForeArm', w)]
            if cu.tipo != 'musculosa':
                m = cu.manga()
                s._poner('arriba', 'arriba', s._en(m, n + 'Arm'), codo(m), 'brazo' + n, tinte=cA)
            m = cu.brazo()
            s._poner('brazos', 'piel', s._en(m, n + 'Arm'), codo(m), 'brazo' + n, color=piel)
            m = s._en(cu.codo(), n + 'ForeArm')
            if larga:
                s._poner('arriba', 'arriba', m, n + 'ForeArm', tinte=cA)
            else:
                s._poner('brazos', 'piel', m, n + 'ForeArm', color=piel)
            if r['arriba']['franjas'] and cu.tipo != 'musculosa':
                m = cu.franja(k, 'manga')
                s._poner('franjas', 'liso', s._en(m, n + 'Arm'), codo(m), color=r['arriba']['franjas'])
            m, W = cu.mano(k)
            s._poner('manos', 'piel', s._en(m, n + 'Hand'), [(n + 'Hand', W[:, 0])] + [(n + 'Hand' + f + str(q + 1), W[:, 1 + 2 * j + q]) for j, f in enumerate(DEDOS[n]) for q in (0, 1)], 'mano' + n)

            def pierna(m):
                w = cu.pesos_pierna(m['v'], k)
                return [('Hips', w[:, 0]), (n + 'UpLeg', w[:, 1]), (n + 'Leg', w[:, 2])]
            if not cu.falda_o_vestido:
                p = cu.pantalon(k)
                s._poner('abajo', 'abajo', p, pierna(p), 'pierna', tinte=cB)
                if r['abajo']['franjas']:
                    q = cu.franja(k, 'pantalon')
                    s._poner('franjas', 'liso', q, pierna(q), color=r['abajo']['franjas'])
            if corto != 'pantalon':
                p = cu.pierna_piel(k)
                s._poner('piernas', 'piel', p, pierna(p), 'pierna', color=piel)
                s._poner('medias', 'tela', cu.media(k), n + 'Foot', 'pierna', color=cZ['medias'])
            o = np.array([cu.pie * k, 0, 0])
            s._poner('zapatillas', 'zapatilla', g.poner(cu.empeine(), None, o), n + 'Foot', 'pierna', color=cZ['color'])
            s._poner('zapatillas', 'suela', g.poner(cu.suela(), None, o), n + 'Foot', 'pierna', color=cZ['suela'])
            s._poner('zapatillas', 'suela', g.poner(cu.cordones(), None, o), n + 'Foot', color=cZ['cordones'] or cZ['suela'])
        if cu.falda_o_vestido:
            mat, col = ('arriba', cA) if corto == 'vestido' else ('abajo', cB)
            f = cu.falda()
            q = suave(1.85, 1.15, f['v'][:, 1]) * .50
            l = suave(-.70, .70, f['v'][:, 0])
            t = suave(1.80, 2.20, f['v'][:, 1]) if corto == 'vestido' else 0 * q                # la cintura del vestido sigue al torso
            s._poner(mat, mat, f, [('Torso', t), ('Hips', (1 - q) * (1 - t)), ('LeftUpLeg', q * l * (1 - t)), ('RightUpLeg', q * (1 - l) * (1 - t))], 'pierna', tinte=col)
            c = g.implicita(lambda p: g.elipsoide(p - np.array([0, 1.80, 0]), (.60 * cu.c, .32, .46 * cu.k)), (-.9, 1.4, -.7), (.9, 2.2, .7), .06)
            s._poner(mat, mat, c, 'Hips', 'pierna', tinte=col)

    # ---------- cables y piezas propias ----------
    def _extras(s):
        a = s.cfg['accesorios']
        if s.esq.cable:
            col = a['color_audifonos']
            for b, r in ((('CableL0', 'CableL1', 'CableL2', 'CableS'), .024), (('CableR0', 'CableR1', 'CableR2', 'CableS'), .024), (('CableS', 'CableM1', 'CableM2', 'CableM3'), .027), (('CableM3', 'CableP1', 'CableP2', 'CableP3'), .027)):
                q = np.array([s.esq.reposo[h][1] for h in b])
                u = np.linspace(0, 1, 41)
                w = np.stack([(1 - u) ** 3, 3 * (1 - u) ** 2 * u, 3 * (1 - u) * u * u, u ** 3], 1)
                m = g.tubo(w @ q, r, 9)
                t = np.repeat(w, 9, 0) if len(m['v']) == 41 * 9 else np.vstack([np.repeat(w, 9, 0), w[:1], w[-1:]])[:len(m['v'])]
                s._poner('audifonos', 'liso', m, [(h, t[:, i]) for i, h in enumerate(b)], color=col, imprime=False)
            s._poner('audifonos', 'liso', g.poner(g.bola((.045, .11, .045), 18, 12), None, s.esq.reposo['Torso'][1] + s.esq.union), 'Torso', color=col, imprime=False)
        for p in s.cfg['piezas']:
            x, y, z = p['tamano']
            m = {'bola': lambda: g.bola((x, y, z), 28, 18), 'caja': lambda: g.implicita(lambda q: g.caja(q, (x, y, z), min(x, y, z) * .35), (-x * 1.15 - .02, -y * 1.15 - .02, -z * 1.15 - .02), (x * 1.15 + .02, y * 1.15 + .02, z * 1.15 + .02), max(x, y, z) / 14),
                 'cilindro': lambda: g.torno([(0, -y), (x * .92, -y), (x, -y * .92), (x, y * .92), (x * .92, y), (0, y)], 36, 1, z / x), 'capsula': lambda: g.capsula_malla((0, -y, 0), (0, y, 0), x, z, 24, 8), 'anillo': lambda: g.anillo(x, z, 40, 12)}[p['forma']]()
            m = g.poner(g.pintar(m, p['color']), g.rot(*np.radians(p['giro'])), p['posicion'])
            h, base = {'cabeza': ('Head', s.esq.centro), 'torso': ('Torso', None), 'mano_derecha': ('RightHand', None), 'mano_izquierda': ('LeftHand', None)}[p['lugar']]
            if h == 'Head':
                m = g.poner(m, None, s.esq.reposo['Head'][1] + base)
            else:
                m = s._en(m, h)
            s._poner('piezas', 'liso', m, h, 'cabeza' if h == 'Head' else 'torso' if h == 'Torso' else 'mano' + h[:-4])

    # ---------- sombra ----------
    def _sombra(s):
        """Oscurece los rincones, por grupos que se mueven juntos."""
        G = {}
        for p in s.piezas:
            if p['grupo']:
                G.setdefault(p['grupo'], []).append(p)

        def nube(*k):
            P = [q for a in k for q in G.get(a, [])]
            return np.vstack([np.vstack([q['v'], q['v'][q['f']].mean(1)]) for q in P])
        plan = {'cabeza': (('cabeza', 'torso'), .40), 'accesorio': (('cabeza', 'accesorio'), .25), 'torso': (('torso', 'cabeza', 'pierna'), .52), 'pierna': (('pierna', 'torso'), .52)}
        for n in LADOS:
            plan['brazo' + n] = (('brazo' + n,), .28)
            plan['mano' + n] = (('mano' + n,), .16)
        for k, (con, r) in plan.items():
            if k not in G:
                continue
            N = nube(*con)
            for p in G[k]:
                fino = p['mat'] in ('pelo', 'estampado')
                a = g.rincones(p['v'], p['n'], N, r * (.6 if fino else 1), min(.05, r / 5))
                a = np.clip(a * 1.12, 0, 1)
                a = g.alisar(p, a, 2 if fino else 4)
                for t in LADOS:
                    if k == 'brazo' + t:                                       # del codo para abajo, sin sombra: así codo y muñeca no marcan línea
                        R, t0, _ = s.esq.reposo[t + 'Arm']
                        y = ((p['v'] - t0) @ R)[:, 1]
                        libre = suave(.45, .80, y) if s.cu.larga else suave(.72, .90, y)
                        a = a + (1 - a) * (libre if p['mat'] == 'piel' or s.cu.larga else 0)
                    if k == 'mano' + t:
                        R, t0, _ = s.esq.reposo[t + 'Hand']
                        a = a + (1 - a) * suave(.26, .10, ((p['v'] - t0) @ R)[:, 1])
                p['ao'] = np.clip(a, .55 if k == 'pierna' and p['mat'] == 'piel' else 0, 1)

    # ---------- para la foto y la impresora ----------
    def posado(s, gesto, t=0., piezas=None):
        """Todas las piezas en un instante de una animación."""
        f, T = (s.esq.retrato, 1.) if gesto == 'Retrato' else s.esq.animaciones()[gesto]
        G = s.esq.resolver(f(t * T, T))
        out = []
        for p in piezas or s.piezas:
            v, n = s.esq.posar(p['v'], p['n'], p['J'], p['W'], G)
            out.append((p, v, n))
        return out

    def para_foto(s, gesto, t=0.):
        L = []
        for p, v, n in s.posado(gesto, t):
            if p['mat'] == 'vidrio':
                continue
            c = p['c'] * (rgb(p['tinte']) if p['tinte'] else 1)
            L.append((v, n, p['f'], c, p['ao'], CLASE[p['mat']]))
        return L
