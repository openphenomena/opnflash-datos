# -*- coding: utf-8 -*-
"""Zonas de conflicto de opnflash.com: Rusia–Ucrania y EE. UU.–Irán (fuentes aprobadas por el usuario el 29/11/2026);
desde el 05/12/2026 también Sudán, el Sahel (Mali, Burkina Faso y Níger), Myanmar y Yemen con el mar Rojo (pedido del usuario, mismas fuentes).

Guarda datos/zonas.json con cuatro capas, cada una con su fuente, su licencia y la hora de la consulta:
  fuego  NASA FIRMS (VIIRS, NOAA-20, últimos 7 días): focos de calor por encima de lo normal en Ucrania y la franja
         rusa de la frontera. «Normal» = media diaria de focos en el mismo cuadro de 0,25° y el mismo mes en 2019–2021
         (VIIRS S-NPP, antes de la invasión; referencia/zonas/fuego-base.json). Un foco cuenta si en su cuadro casi nunca
         hay fuego en esa época (menos de 0,15 esperados en la ventana, es decir, como mucho un foco en ese cuadro y ese mes en los tres años de referencia) o si el cuadro tiene muchos más de los esperados
         (probabilidad de Poisson menor de 1 entre 1.000). Es un indicio físico de combates o ataques, no una confirmación.
  ucdp   UCDP Candidate Events (Universidad de Uppsala, CC BY 4.0): hechos de violencia organizada con al menos un muerto,
         de los conflictos Rusia–Ucrania e Irán con EE. UU. e Israel, en los últimos 180 días, agrupados en cuadros de 0,5°; solo los ubicados con precisión (where_prec 1 a 3).
  aire   EASA, boletines de zonas de conflicto (CZIB) vigentes para esos dos conflictos. Zona = territorio de los países
         afectados (Natural Earth); Rusia, al oeste de 60° E, como dice el boletín.
  mar    MARAD (EE. UU., dominio público), avisos marítimos vigentes: mar Negro y de Azov; golfo Pérsico, Ormuz y golfo de
         Omán. Su web rechaza a los robots: si no responde, se usa la lista comprobada a mano (MAR_COMPROBADO) y se quitan
         los avisos caducados.
Una fuente que no responde conserva lo último bueno de datos/zonas.json (un solo intento por fuente, regla 16).
Uso:  python3 zonas.py [carpeta del repositorio]
"""
import csv, io, json, math, os, re, sys, datetime as dt, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..')
REF = os.path.join(RAIZ, 'referencia', 'zonas')
UA = {'User-Agent': 'opnflash.com (+https://www.opnflash.com/acerca.html)'}
UA_WEB = {'User-Agent': 'Mozilla/5.0 (compatible; opnflash.com; +https://www.opnflash.com/acerca.html)'}
AHORA = dt.datetime.now(dt.timezone.utc)
HOY = AHORA.date()
ISO = lambda d: d.strftime('%Y-%m-%dT%H:%M:%SZ')
GEO = json.load(open(os.path.join(REF, 'zonas-geo.json'), encoding='utf-8'))
CONF = {'ru-ua': 'Rusia–Ucrania', 'ee-ir': 'EE. UU. e Israel–Irán', 'sd': 'Sudán', 'sahel': 'Sahel (Mali, Burkina Faso y Níger)', 'mm': 'Myanmar', 'ye': 'Yemen y mar Rojo'}
CONF_EN = {'ru-ua': 'Russia–Ukraine', 'ee-ir': 'US and Israel–Iran', 'sd': 'Sudan', 'sahel': 'Sahel (Mali, Burkina Faso and Niger)', 'mm': 'Myanmar', 'ye': 'Yemen and Red Sea'}
# fuego: zona → países de Natural Earth donde se buscan focos (la caja de cada zona está en fuego-base.json)
ZF = [('ru-ua', ['UKR', 'RUS']), ('sd', ['SDN']), ('sahel', ['MLI', 'BFA', 'NER']), ('mm', ['MMR']), ('ye', ['YEM'])]
UCDP_PAIS = {'Sudan': 'sd', 'Mali': 'sahel', 'Burkina Faso': 'sahel', 'Niger': 'sahel', 'Myanmar (Burma)': 'mm', 'Yemen (North Yemen)': 'ye'}

def pedir(url, seg=60, cab=UA):
    with urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=seg) as r:
        return r.read()

# ---------------------------------------------------------------- fuego
FIRMS = ['https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_7d.csv']

def p_mayor(k, lam):
    """Probabilidad de ver k o más focos si lo normal son lam (Poisson)."""
    s, t = 0.0, math.exp(-lam)
    for i in range(k):
        s += t; t *= lam / (i + 1)
    return max(0.0, 1 - s)

def dentro(lo, la, geom):
    """Punto dentro de un polígono o multipolígono GeoJSON (regla del rayo; anillos interiores como huecos)."""
    pols = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    for pol in pols:
        n = 0
        for anillo in pol:
            c, j = False, len(anillo) - 1
            for i in range(len(anillo)):
                xi, yi = anillo[i]; xj, yj = anillo[j]
                if (yi > la) != (yj > la) and lo < (xj - xi) * (la - yi) / (yj - yi) + xi:
                    c = not c
                j = i
            n += c
        if n % 2:
            return True
    return False

def fuego():
    b = json.load(open(os.path.join(REF, 'fuego-base.json'), encoding='utf-8'))
    cajas, base = b.get('cajas') or {'ru-ua': b['caja']}, b['base']
    caja = cajas['ru-ua']
    pts, zona = {}, {}
    for u in FIRMS:
        for r in csv.DictReader(io.StringIO(pedir(u, 180).decode('utf-8', 'replace'))):
            if r.get('type') in ('1', '3'):   # volcanes y focos en el mar fuera, como en la línea base
                continue
            lo, la = float(r['longitude']), float(r['latitude'])
            for z, ps in ZF:
                cj = cajas.get(z)
                if cj and cj[0] <= lo < cj[2] and cj[1] <= la < cj[3] and any(dentro(lo, la, GEO['paises'][p]) for p in ps):
                    k = (r['latitude'], r['longitude'], r['acq_date'], r['acq_time'])
                    pts[k] = float(r['frp'] or 0); zona[k] = z
                    break
    if not pts:
        raise RuntimeError('FIRMS sin focos en la zona')
    dias = sorted({k[2] for k in pts})
    nd, mes = len(dias), dt.date.fromisoformat(dias[-1]).month
    cel = {}
    for (la, lo, d, t), f in pts.items():
        k = '%d,%d' % (int((float(lo) + 180) * 4), int((float(la) + 90) * 4))
        cel.setdefault(k, []).append((float(lo), float(la), d, t, f, zona[(la, lo, d, t)]))
    focos, celdas = [], []
    for k, L in cel.items():
        lam = base.get(k, [0] * 12)[mes - 1] * nd
        raro = lam < 0.15
        exceso = len(L) >= 3 and p_mayor(len(L), max(lam, 0.05)) < 1e-3
        if L[0][5] != 'ru-ua':
            # zonas añadidas el 05/12/2026: la quema agrícola varía mucho de un año a otro, así que el exceso tiene que ser al menos
            # el triple de lo normal; y un punto que arde casi a diario en el mismo sitio (minas, llamaradas de gas, fábricas) no cuenta
            exceso = exceso and len(L) >= 3 * lam
            sitio = {}
            for lo, la, d, t, f, z in L:
                sitio.setdefault((round(lo * 50), round(la * 50)), set()).add(d)
            if len(L) >= 5 and max(len(v) for v in sitio.values()) >= 4 and max(len(v) for v in sitio.values()) * 2 >= len({x[2] for x in L}) and \
               sum(1 for x in L if (round(x[0] * 50), round(x[1] * 50)) == max(sitio, key=lambda k: len(sitio[k]))) * 2 >= len(L):
                continue
        if not (raro or exceso):
            continue
        x, y = map(int, k.split(','))
        celdas.append([round(x / 4 - 180 + .125, 3), round(y / 4 - 90 + .125, 3), len(L), round(lam, 2), L[0][5]])
        for lo, la, d, t, f, z in L:
            focos.append([round(lo, 3), round(la, 3), '%sT%s:%s:00Z' % (d, t.zfill(4)[:2], t.zfill(4)[2:]), round(f, 1), z])
    focos.sort(key=lambda f: f[2], reverse=True)
    tope, cuenta, sel = 1200, {}, []   # como mucho 1.200 focos por zona, los más recientes
    for f in focos:
        cuenta[f[4]] = cuenta.get(f[4], 0) + 1
        if cuenta[f[4]] <= tope:
            sel.append(f)
    focos = sel
    return {'fuente': 'NASA FIRMS / LANCE · VIIRS (NOAA-20)', 'licencia': 'Datos de la NASA, de uso libre citando a NASA FIRMS',
            'enlace': 'https://firms.modaps.eosdis.nasa.gov/', 'desde': dias[0], 'hasta': dias[-1], 'focos_zona': len(pts),
            'metodo': 'Focos de calor de los últimos 7 días en cuadros de unos 25 km donde casi nunca hay fuego en esta época, '
                      'o con muchos más de lo normal, comparados con 2019–2021. Indicio físico de combates o ataques, no una confirmación. '
                      'Zonas: Ucrania y Rusia occidental, Sudán, Mali, Burkina Faso, Níger, Myanmar y Yemen. En el Sahel y Sudán la quema agrícola de la estación seca es habitual: '
                      'solo cuenta lo que supera lo normal de ese cuadro y ese mes.',
            'zonas_fuego': [z for z, _ in ZF], 'caja': caja, 'focos': focos, 'celdas': celdas, 'actualizado': ISO(AHORA)}

# ---------------------------------------------------------------- UCDP
def ucdp(prev):
    pag = pedir('https://ucdp.uu.se/downloads/', 60, UA_WEB).decode('utf-8', 'replace')
    vs = sorted({(int(a), int(b)) for a, b in re.findall(r'GEDEvent_v(\d+)_0_(\d+)\.csv', pag)})
    if not vs:
        raise RuntimeError('UCDP: no se encontró la versión mensual')
    aa, mm = vs[-1]
    ver = '%d.0.%d' % (aa, mm)
    if prev and prev.get('version') == ver and prev.get('precision') == 3 and prev.get('conjunto') == 2:
        return prev
    filas, usadas = [], []
    for i in range(6):
        a, m = aa, mm - i
        while m < 1:
            a, m = a - 1, m + 12
        try:
            t = pedir('https://ucdp.uu.se/downloads/candidateged/GEDEvent_v%d_0_%d.csv' % (a, m), 120, UA_WEB).decode('utf-8', 'replace')
        except Exception as e:
            print('AVISO: UCDP %d.0.%d no disponible: %s' % (a, m, e)); continue
        usadas.append('%d.0.%d' % (a, m)); filas += list(csv.DictReader(io.StringIO(t)))
    vistos, ev = set(), []
    for r in filas:
        if r['id'] in vistos:
            continue
        vistos.add(r['id'])
        lados = r['side_a'] + ' | ' + r['side_b']
        if r['conflict_name'] == 'Russia - Ukraine' or ('Russia' in lados and 'Ukraine' in lados):
            c = 'ru-ua'
        elif 'Iran' in lados and ('United States' in lados or 'Israel' in lados):
            c = 'ee-ir'
        elif r.get('country') in UCDP_PAIS:
            c = UCDP_PAIS[r['country']]
        else:
            continue
        if r.get('where_prec') not in ('1', '2', '3'):   # solo hechos ubicados con precisión (punto, menos de 25 km o municipio)
            continue
        try:
            ev.append((float(r['longitude']), float(r['latitude']), r['date_start'][:10], r['date_end'][:10], int(r['best'] or 0), c))
        except ValueError:
            continue
    if not ev:
        raise RuntimeError('UCDP sin hechos de los conflictos')
    hasta = max(e[3] for e in ev)
    desde = (dt.date.fromisoformat(hasta) - dt.timedelta(days=180)).isoformat()
    cel = {}
    for lo, la, d0, d1, best, c in ev:
        if d1 < desde:
            continue
        k = (math.floor(lo * 2) / 2 + .25, math.floor(la * 2) / 2 + .25, c)
        x = cel.setdefault(k, [0, 0, ''])
        x[0] += 1; x[1] += best; x[2] = max(x[2], d1)
    celdas = [[k[0], k[1], v[0], v[1], v[2], k[2]] for k, v in cel.items()]
    celdas.sort(key=lambda c: c[2], reverse=True)
    return {'fuente': 'UCDP Candidate Events Dataset · Universidad de Uppsala', 'licencia': 'CC BY 4.0',
            'cita': 'Hegre, Croicu, Eck y Högbladh (2020), «Introducing the UCDP Candidate Events Dataset», Research & Politics',
            'enlace': 'https://ucdp.uu.se/downloads/', 'version': ver, 'precision': 3, 'conjunto': 2, 'versiones': usadas, 'desde': desde, 'hasta': hasta,
            'metodo': 'Hechos de violencia organizada con al menos un muerto, de los conflictos Rusia–Ucrania e Irán con EE. UU. e Israel, y en Sudán, Mali, Burkina Faso, Níger, Myanmar y Yemen, '
                      'en los últimos 180 días de los datos, agrupados en cuadros de unos 50 km. Solo los ubicados con precisión (punto exacto, menos de 25 km o municipio): las cifras globales sin lugar no se dibujan. Los datos llegan con hasta un mes de retraso.',
            'celdas': celdas, 'actualizado': ISO(AHORA)}

# ---------------------------------------------------------------- EASA
EASA = 'https://www.easa.europa.eu/en/domains/air-operations/czibs'
CZIB = [  # título del boletín en la web de EASA → nombre en español, en inglés, países (Natural Earth) y conflicto
    ('Airspace of Ukraine', 'Espacio aéreo de Ucrania', 'Airspace of Ukraine', ['UKR'], 'ru-ua'),
    ('Airspace of the Russian Federation', 'Espacio aéreo de Rusia al oeste de 60° E', 'Airspace of Russia west of 60° E', ['RUS'], 'ru-ua'),
    ('Airspace of Iran', 'Espacio aéreo de Irán', 'Airspace of Iran', ['IRN'], 'ee-ir'),
    ('Airspace of Iraq', 'Espacio aéreo de Irak', 'Airspace of Iraq', ['IRQ'], 'ee-ir'),
    ('Airspace of the Persian Gulf and Gulf of Oman', 'Espacio aéreo del golfo Pérsico y el golfo de Omán (Baréin, Kuwait, Catar, Emiratos y Omán)', 'Airspace of the Persian Gulf and Gulf of Oman (Bahrain, Kuwait, Qatar, UAE and Oman)', ['BHR', 'KWT', 'QAT', 'ARE', 'OMN'], 'ee-ir'),
    ('Airspace of Saudi Arabia', 'Espacio aéreo de Arabia Saudí', 'Airspace of Saudi Arabia', ['SAU'], 'ee-ir'),
    ('Airspace of Jordan', 'Espacio aéreo de Jordania', 'Airspace of Jordan', ['JOR'], 'ee-ir'),
    ('Airspace of Sudan', 'Espacio aéreo de Sudán', 'Airspace of Sudan', ['SDN'], 'sd'),
    ('Airspace of Mali', 'Espacio aéreo de Mali', 'Airspace of Mali', ['MLI'], 'sahel'),
    ('Airspace of Yemen', 'Espacio aéreo de Yemen (región de información de vuelo de Saná)', 'Airspace of Yemen (Sanaa flight information region)', ['YEM'], 'ye'),
]

def unir(geoms):
    pol = []
    for g in geoms:
        pol += [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
    return {'type': 'MultiPolygon', 'coordinates': pol}

def aire():
    s = pedir(EASA, 60, UA_WEB).decode('utf-8', 'replace')
    zonas = []
    for tr in re.findall(r'<tr>(.*?)</tr>', s, re.S):
        t = re.search(r'cz-title">(.*?)<', tr)
        if not t:
            continue
        tit = t.group(1).strip()
        q = next((c for c in CZIB if tit == c[0] or tit.startswith(c[0] + ' ')), None)
        st = re.search(r'cz-status-(\w+)', tr)
        hasta = re.search(r'conflict-zone-until">\s*(\d\d)/(\d\d)/(\d{4})', tr)
        if not q or not st or st.group(1) != 'Active' or not hasta:
            continue
        h = dt.date(int(hasta.group(3)), int(hasta.group(2)), int(hasta.group(1)))
        if h < HOY:
            continue
        num = re.search(r'czib_number">(.*?)<', tr); a = re.search(r'href="(/en/domains/air-operations/czibs/[^"]+)"', tr)
        zonas.append({'id': 'cz-' + q[3][0].lower(), 'nombre': q[1], 'nombre_en': q[2], 'boletin': (num.group(1).strip() if num else ''),
                      'hasta': h.isoformat(), 'url': 'https://www.easa.europa.eu' + a.group(1) if a else EASA,
                      'conflicto': q[4], 'geom': unir([GEO['paises'][p] for p in q[3]])})
    if not zonas:
        raise RuntimeError('EASA sin boletines vigentes reconocidos')
    return {'fuente': 'EASA · boletines de zonas de conflicto (CZIB)', 'licencia': 'Información pública de la Agencia de la Unión Europea para la Seguridad Aérea, citando la fuente',
            'enlace': EASA, 'metodo': 'Boletines vigentes que recomiendan no volar o extremar las precauciones. La zona se dibuja con el territorio de los países afectados (aproximado).',
            'zonas': zonas, 'actualizado': ISO(AHORA)}

# ---------------------------------------------------------------- MARAD
MARAD = 'https://www.maritime.dot.gov/msci-advisories'
MAR_COMPROBADO = '2026-12-05'   # lista comprobada a mano en la web de MARAD
MAR = [  # (palabra del título, nombre en español, en inglés, mares de Natural Earth, conflicto, aviso, desde, hasta, ruta)
    ('Black Sea', 'Mar Negro y mar de Azov · operaciones de combate', 'Black Sea and Sea of Azov · military combat operations', ['Black Sea', 'Sea of Azov'], 'ru-ua',
     '2026-012', '2026-09-23', '2027-03-22', '/msci/2026-012-black-sea-and-sea-azov-military-combat-operations'),
    ('Persian Gulf', 'Golfo Pérsico, estrecho de Ormuz y golfo de Omán · ataques iraníes a buques mercantes', 'Persian Gulf, Strait of Hormuz and Gulf of Oman · Iranian attacks on commercial vessels', ['Persian Gulf', 'Gulf of Oman'], 'ee-ir',
     '2026-011', '2026-09-09', '2027-03-08', '/msci/2026-011-persian-gulf-strait-hormuz-and-gulf-oman-iranian-attacks-commercial-vessels'),
    ('Red Sea', 'Mar Rojo, estrecho de Bab el-Mandeb y golfo de Adén · ataques hutíes a buques mercantes (el aviso cubre también el mar Arábigo y la cuenca somalí)',
     'Red Sea, Bab el-Mandeb Strait and Gulf of Aden · Houthi attacks on commercial vessels (the advisory also covers the Arabian Sea and Somali Basin)', ['Red Sea', 'Bab el Mandeb', 'Gulf of Aden'], 'ye',
     '2026-013', '2026-09-23', '2027-03-22', '/msci/2026-013-red-sea-bab-el-mandeb-strait-gulf-aden-arabian-sea-and-somali-basin-houthi-attacks'),
]

def mar():
    lista, comprobado = [list(m) for m in MAR], MAR_COMPROBADO
    try:
        s = pedir(MARAD, 40, UA_WEB).decode('utf-8', 'replace')
        act = s.split('Cancelled Advisories')[0]
        nuevos = []
        for m in lista:
            g = re.search(r'href="(/msci/(\d{4}-\d{3})-[^"]*%s[^"]*)"' % re.escape(m[0].lower().replace(' ', '-')), act)
            if g:
                m[5], m[8] = g.group(2), g.group(1)
                fechas = re.findall(r'(\d\d)/(\d\d)/(\d{4})', act[act.find(g.group(1)):][:600])
                if len(fechas) >= 2:
                    m[6] = '%s-%s-%s' % (fechas[0][2], fechas[0][0], fechas[0][1]); m[7] = '%s-%s-%s' % (fechas[1][2], fechas[1][0], fechas[1][1])
                nuevos.append(m)
        lista, comprobado = nuevos, HOY.isoformat()
    except Exception as e:
        print('AVISO: MARAD no responde (%s); se usa la lista comprobada el %s' % (e, MAR_COMPROBADO))
    zonas = [{'id': 'mr-' + m[5], 'nombre': m[1], 'nombre_en': m[2], 'aviso': 'U.S. Maritime Advisory ' + m[5], 'desde': m[6], 'hasta': m[7],
              'url': 'https://www.maritime.dot.gov' + m[8], 'conflicto': m[4], 'geom': unir([GEO['mares'][x] for x in m[3]])}
             for m in lista if m[7] >= HOY.isoformat()]
    return {'fuente': 'MARAD · Administración Marítima de EE. UU.', 'licencia': 'Dominio público (Gobierno de EE. UU.)',
            'enlace': MARAD, 'comprobado': comprobado,
            'metodo': 'Avisos de seguridad marítima vigentes para buques de EE. UU. La zona se dibuja con los mares que nombra el aviso (Natural Earth).',
            'zonas': zonas, 'actualizado': ISO(AHORA)}

def main():
    ruta = os.path.join(RAIZ, 'datos', 'zonas.json')
    try:
        prev = json.load(open(ruta, encoding='utf-8'))
    except Exception:
        prev = {}
    sal = {'generado': ISO(AHORA), 'conflictos': CONF, 'conflictos_en': CONF_EN, 'geo_fuente': GEO.get('fuente', '')}
    for k, f in (('fuego', fuego), ('ucdp', lambda: ucdp(prev.get('ucdp'))), ('aire', aire), ('mar', mar)):
        try:
            sal[k] = f()
            n = len(sal[k].get('celdas') or sal[k].get('zonas') or [])
            print('%s: %d' % (k, n))
        except Exception as e:
            print('AVISO: %s: %s' % (k, e))
            if prev.get(k):
                sal[k] = prev[k]
    json.dump(sal, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('zonas.json: %d KB' % (os.path.getsize(ruta) // 1024))

if __name__ == '__main__':
    main()
