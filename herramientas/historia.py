# -*- coding: utf-8 -*-
"""Cuenta real de titulares por periodo de 6 horas y por tema, para la línea de tiempo de opnflash.com (usuario, 24/12/2026).

Por qué: titulares.json solo lleva los últimos titulares de cada medio (3; como mucho de las últimas 72 horas). La línea de
tiempo contaba lo que había en esa captura y por eso parecía que casi todo se había publicado en las últimas horas y que una
semana antes no hubo noticias. Aquí se lleva la cuenta de TODOS los titulares que han pasado por las capturas (una por hora):
cada titular se cuenta una sola vez, en el periodo de 6 horas (UTC) de su hora de publicación.

Un titular ya está contado si ya se contó su dirección (aunque el medio le haya retocado el texto: directos, correcciones)
o si ya se contó el mismo texto del mismo medio (aunque cambie la dirección: es la regla 1 de algoritmos.py).

  datos/historia.json         lo que lee el sitio. «n» tiene una fila por periodo desde «ini» (segundos UNIX, cada «paso»):
                              [titulares sin tema claro, y después uno por cada tema de «temas», en ese orden]. Ocho días.
  datos/historia-vistos.json  memoria del robot para no contar dos veces: por periodo, una cadena con 11 letras por titular
                              contado (5 de la huella de su dirección, 5 de la huella de medio y texto, y 1 con su tema, por
                              si la traducción llega después y el tema cambia). Ocho días. Solo huellas: ni textos ni direcciones.

Lo llama algoritmos.py en cada captura. Si la memoria se pierde, la cuenta vuelve a empezar en esa captura (y avisa); para
rehacerla con las capturas guardadas en el historial del repositorio (hace falta el historial completo de git, no una copia
superficial):  python3 herramientas/historia.py reconstruir .
"""
import base64, collections, datetime as dt, hashlib, json, os, subprocess, sys

PASO = 6 * 3600          # el mismo tramo que dibuja el sitio (PASO en index.html)
DIAS = 8                 # la línea de tiempo enseña 7; uno más de margen
C36 = '0123456789abcdefghijklmnopqrstuvwxyz'
VERSION = 2

def _ts(s):
    return dt.datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc).timestamp()

def huella(s):
    return base64.urlsafe_b64encode(hashlib.sha1((s or '').encode('utf-8')).digest())[:5].decode('ascii')

def leer(D):
    """Memoria: V = {huella de la dirección: [inicio del periodo, tema, huella de medio y texto]} y K = {huella de medio y texto: huella de la dirección}."""
    V = {}; K = {}
    try: v = json.load(open(os.path.join(D, 'historia-vistos.json'), encoding='utf-8'))
    except Exception: return V, K
    if v.get('v') != VERSION or v.get('paso') != PASO: return V, K
    for b, s in (v.get('t') or {}).items():
        b = int(b)
        for k in range(0, len(s) - 10, 11):
            hu = s[k:k + 5]; hk = s[k + 5:k + 10]; V[hu] = [b, max(0, C36.find(s[k + 10])), hk]; K[hk] = hu
    return V, K

def contar(V, K, titulares, ahora):
    """Suma a la memoria los titulares que no estaban; si uno ya estaba y ahora tiene otro tema, se queda con el de ahora.
    titulares: (dirección, medio y texto, hora de publicación en segundos UNIX, tema). Devuelve (nuevos, temas corregidos)."""
    nuevos = cambios = 0
    for u, clave, t, tm in titulares:
        if t > ahora + 1800 or t < ahora - DIAS * 86400: continue      # con la fecha mal puesta (futuro) o fuera de los ocho días
        hu = huella(u); hk = huella(clave); x = V.get(hu)
        if x is None and hk in K: x = V.get(K[hk])
        if x is None: V[hu] = [int(t // PASO) * PASO, tm, hk]; K[hk] = hu; nuevos += 1
        elif x[1] != tm: x[1] = tm; cambios += 1
    return nuevos, cambios

def podar(V, K, ahora):
    """Quita de la memoria lo que ya quedó fuera de los ocho días. Devuelve el inicio del primer periodo que se conserva."""
    lim = (int(ahora) // PASO - DIAS * 86400 // PASO) * PASO
    for hu in [hu for hu, x in V.items() if x[0] < lim]:
        if K.get(V[hu][2]) == hu: del K[V[hu][2]]
        del V[hu]
    return lim

def _escribir(ruta, obj, **kw):
    """Primero a un archivo aparte y después se cambia de golpe: si la ejecución se corta, no queda un archivo a medias."""
    tmp = ruta + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(obj, f, separators=(',', ':'), **kw)
    os.replace(tmp, ruta)

def guardar(D, V, K, ahora, generado, temas):
    lim = podar(V, K, ahora)
    por = collections.defaultdict(list)
    for hu, (b, tm, hk) in V.items(): por[b].append(hu + hk + C36[tm if 0 <= tm < 36 else 0])
    # sin ordenar: lo nuevo va al final de cada periodo y el archivo cambia poco de una captura a otra
    _escribir(os.path.join(D, 'historia-vistos.json'),
              {'nota': 'Memoria del robot para la cuenta de historia.json: huellas de los titulares ya contados, por periodo. No se usa en el sitio.',
               'v': VERSION, 'paso': PASO, 't': {str(b): ''.join(L) for b, L in sorted(por.items())}})
    fin = int(ahora) // PASO * PASO; nt = len(temas) + 1
    filas = []
    for b in range(lim, fin + PASO, PASO):
        f = [0] * nt
        for x in por.get(b, ()):
            k = C36.find(x[10]); f[k if 0 <= k < nt else 0] += 1
        filas.append(f)
    _escribir(os.path.join(D, 'historia.json'),
              {'generado': generado,
               'nota': 'Titulares de medios recogidos por OPN Flash en cada periodo de 6 horas (UTC), contados una sola vez por su hora de publicación. '
                       'Cada fila: sin tema claro y, después, uno por tema. Cuenta automática, sin valoración.',
               'paso': PASO, 'ini': lim, 'temas': temas, 'n': filas}, ensure_ascii=False)
    return lim, filas

def actualizar(D, generado, titulares, temas):
    """Una captura. titulares: (dirección, medio y texto, hora de publicación en segundos UNIX, tema)."""
    ahora = _ts(generado); V, K = leer(D); antes = len(V)
    nuevos, cambios = contar(V, K, titulares, ahora)
    lim, filas = guardar(D, V, K, ahora, generado, temas)
    print('historia: %d titulares nuevos (%d ya contados, %d con el tema corregido) · %d en %d días · últimas 24 h %d' % (
        nuevos, len(titulares) - nuevos, cambios, len(V), DIAS, sum(sum(f) for f in filas[-4:])))
    if not antes: print('AVISO historia: no había memoria (historia-vistos.json); la cuenta empieza en esta captura')

def reconstruir(raiz):
    """Rehace la memoria y la cuenta con las capturas de los últimos días guardadas en el historial de git, una por una y en orden,
    igual que si el robot las hubiera contado en su momento."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import temas as T, algoritmos as A
    def ver(h, f):
        try: return json.loads(subprocess.check_output(['git', '-C', raiz, 'show', '%s:datos/%s' % (h, f)], stderr=subprocess.DEVNULL))
        except Exception: return None
    L = subprocess.check_output(['git', '-C', raiz, 'log', '--since=%d days ago' % (DIAS + 1), '--format=%H', '--', 'datos/titulares.json']).decode().split()[::-1]
    V = {}; K = {}; d = None; n = 0
    for h in L:
        x = ver(h, 'titulares.json')
        if not x or not x.get('titulares'): continue
        d = x; M = d['medios']; tit = d['titulares']
        for k, f in (('e', 'titulares-es.json'), ('n', 'titulares-en.json')):
            if any(k in a for a in tit): continue
            p = ver(h, f)
            if p and p.get('generado') == d.get('generado'):
                for a, y in zip(tit, p.get(k, [])):
                    if y: a[k] = y
        fil = []
        for a in tit:
            m = M[a['m']]; q = a.get('q', '')
            fil.append((a['u'], '\n'.join(A.clave(m, a)), A.fecha(a),
                        T.tema(a['t'], m.get('i'), None if 'n' in q else a.get('n'), None if 'e' in q else a.get('e'), bool(m.get('cf')))))
        ahora = _ts(d['generado']); contar(V, K, fil, ahora); podar(V, K, ahora); n += 1
    if d is None: print('No hay capturas en el historial'); return
    lim, filas = guardar(os.path.join(raiz, 'datos'), V, K, _ts(d['generado']), d['generado'], T.TEMAS)
    print('historia reconstruida con %d capturas hasta %s: %d titulares en %d días' % (n, d['generado'], len(V), DIAS))
    for i, f in enumerate(filas): print(' ', dt.datetime.fromtimestamp(lim + i * PASO, dt.timezone.utc).strftime('%d/%m %H:%M'), '%5d' % sum(f), f)

if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'reconstruir': reconstruir(sys.argv[2])
    else: print(__doc__)
