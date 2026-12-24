# -*- coding: utf-8 -*-
"""Ubicación de titulares para opnflash.com.

Dónde va cada titular (usuario, 24/12/2026: «la noticia va donde ocurre»), por orden:
  1. el lugar que nombra el titular (ciudad, estado o país; en el idioma original o en su traducción automática),
     solo cuando es claro: ver «Reglas» en buscar();
  2. si la misma noticia la cuentan varios medios (grupo «c» de algoritmos.py), el lugar que nombra la mayoría;
  3. si no hay lugar claro, el país donde tiene su sede el medio (tabla referencia/medios/sedes-medios.json,
     país en el nombre o dominio nacional);
  4. si el medio no tiene sede y el titular no nombra un lugar, el titular no lleva punto en el mapa.
El resumen del feed solo se lee para afinar (ciudad o estado dentro del país que ya nombra el titular): no se guarda ni se muestra.
Diccionario: lugares.json (Natural Earth, dominio público; lo crea lugares_crear.py).
Cada punto: [lon, lat, nombre, modo, país ISO-3, nombre en inglés si es distinto]; modo: 't' lo nombra el titular,
'c' lo nombra la mayoría de los medios que cuentan la misma noticia, 'm' país del medio ([lon, lat, nombre, 'm']).
Uso suelto, para reubicar un titulares.json ya capturado:  python3 lugar.py datos/titulares.json
"""
import json, os, re, sys, unicodedata, zlib
AQUI = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(AQUI, 'lugares.json'), encoding='utf-8'))
P, N, S, C, G = L['p'], L['n'], L['s'], L['c'], L['g']
try: SEDES = json.load(open(os.path.join(AQUI, '..', 'referencia', 'medios', 'sedes-medios.json'), encoding='utf-8'))['sedes']
except Exception: SEDES = {}
TLD = {'es': 'ESP', 'mx': 'MEX', 'ar': 'ARG', 'cl': 'CHL', 've': 'VEN', 'ec': 'ECU', 'uy': 'URY', 'py': 'PRY', 'bo': 'BOL', 'cr': 'CRI', 'pa': 'PAN', 'do': 'DOM', 'gt': 'GTM', 'hn': 'HND', 'sv': 'SLV', 'ni': 'NIC',
       'cu': 'CUB', 'br': 'BRA', 'ca': 'CAN', 'us': 'USA', 'gov': 'USA', 'fr': 'FRA', 'de': 'DEU', 'it': 'ITA', 'pt': 'PRT', 'uk': 'GBR', 'ie': 'IRL', 'nl': 'NLD', 'be': 'BEL', 'ch': 'CHE', 'at': 'AUT', 'se': 'SWE', 'no': 'NOR',
       'dk': 'DNK', 'fi': 'FIN', 'is': 'ISL', 'pl': 'POL', 'cz': 'CZE', 'sk': 'SVK', 'hu': 'HUN', 'ro': 'ROU', 'bg': 'BGR', 'gr': 'GRC', 'hr': 'HRV', 'si': 'SVN', 'rs': 'SRB', 'ba': 'BIH', 'al': 'ALB', 'md': 'MDA', 'ua': 'UKR',
       'ru': 'RUS', 'lt': 'LTU', 'lv': 'LVA', 'ee': 'EST', 'lu': 'LUX', 'ad': 'AND', 'tr': 'TUR', 'il': 'ISR', 'ir': 'IRN', 'ps': 'PSX', 'om': 'OMN', 'ly': 'LBY', 'ge': 'GEO', 'az': 'AZE', 'uz': 'UZB', 'kg': 'KGZ', 'tj': 'TJK',
       'mn': 'MNG', 'kr': 'KOR', 'jp': 'JPN', 'cn': 'CHN', 'tw': 'TWN', 'vn': 'VNM', 'lk': 'LKA', 'sg': 'SGP', 'in': 'IND', 'pk': 'PAK', 'au': 'AUS', 'nz': 'NZL', 'pg': 'PNG', 'fj': 'FJI', 'za': 'ZAF', 'cv': 'CPV', 'sn': 'SEN',
       'mg': 'MDG', 'tz': 'TZA', 'rw': 'RWA', 'na': 'NAM', 'zw': 'ZWE', 'ug': 'UGA', 'cd': 'COD', 'st': 'STP', 'ke': 'KEN', 'ng': 'NGA', 'gh': 'GHA', 'et': 'ETH', 'eg': 'EGY', 'ma': 'MAR', 'bb': 'BRB', 'pe': 'PER', 'co': 'COL',
       'kz': 'KAZ', 'am': 'ARM', 'by': 'BLR', 'mk': 'MKD', 'me': 'MNE', 'cy': 'CYP', 'mt': 'MLT', 'sm': 'SMR', 'li': 'LIE', 'jo': 'JOR', 'lb': 'LBN', 'sa': 'SAU', 'ae': 'ARE', 'qa': 'QAT', 'kw': 'KWT', 'bh': 'BHR', 'iq': 'IRQ',
       'sy': 'SYR', 'dz': 'DZA', 'tn': 'TUN', 'th': 'THA', 'my': 'MYS', 'id': 'IDN', 'ph': 'PHL', 'bd': 'BGD', 'np': 'NPL', 'kh': 'KHM', 'la': 'LAO', 'mm': 'MMR', 'bt': 'BTN', 'mv': 'MDV', 'af': 'AFG', 'tt': 'TTO', 'jm': 'JAM',
       'ht': 'HTI', 'gy': 'GUY', 'sr': 'SUR', 'bz': 'BLZ', 'bs': 'BHS'}
PAIS = {p[4]: i for i, p in enumerate(P) if p[3] == 'p'}
ESTADO = {(p[2], p[4]): i for i, p in enumerate(P) if p[3] == 'e'}
CAPITAL = L['cap']
PTS = L.get('pts', {})
CJK = re.compile(r'[぀-ヿ一-鿿]')
def nz(s): return re.sub(r'\s+', ' ', re.sub(r"[^\w ]", ' ', ''.join(c for c in unicodedata.normalize('NFD', (s or '').lower()) if unicodedata.category(c) != 'Mn'))).strip()

AMB = L.get('amb', {})
GEORGIA_EEUU = next((i for i, p in enumerate(P) if p[3] == 'e' and p[4] == 'USA' and p[2] == 'Georgia'), None)

# --- Reglas para que un lugar cuente solo cuando es claro (24/12/2026) ---
# Fuerza de cada mención: una ciudad dice más que un estado, y un estado más que un país. Un gentilicio («Dutch court») es la más débil.
# Estados Unidos y las sedes de gobierno que se nombran como actor («la Casa Blanca», «el Kremlin») valen menos que un país nombrado:
# salen en titulares de noticias que ocurren en otra parte («EE. UU. ataca…»). Tras «en» / «in» vuelven a contar como lugar.
NIVEL = {'c': 3, 'e': 2, 'p': 1}
USA_I = PAIS.get('USA')
INSTITUCION = {nz(x) for x in ('Casa Blanca', 'White House', 'Pentágono', 'Pentagon', 'Capitolio', 'Capitol Hill', 'Kremlin', 'Wall Street', 'Downing Street', 'Westminster', 'Elíseo', 'Miraflores', 'Casa Rosada', 'Planalto')}
PREP = set('in en à au aux dans em no na nos nas im bei near inside outside off nel nella nei negli nello'.split())
ART = set('the la el los las le les lo der den dem het'.split())
# Estados y provincias de otro país que el del medio: solo los de estos países (nombres conocidos y sin doble sentido).
# Los de otros países coinciden con palabras corrientes y apellidos (Meta, Latina, Var, Down, Rocha, Guairá…).
ESTADOS_FUERA = {'USA', 'CAN', 'AUS', 'IND', 'CHN', 'BRA', 'MEX', 'RUS', 'UKR', 'DEU'}
# Ciudades que fuera de su país exigen que el titular nombre también el país: se llaman igual que barrios, pueblos o personas de otros sitios
RIESGO = {nz(x) for x in ('Santo Domingo', 'La Paz', 'Lima', 'San José', 'San Juan', 'San Salvador', 'San Francisco', 'Asunción', 'Santiago', 'Kingston', 'Wellington', 'Sydney', 'Sídney',
                          'Córdoba', 'Mérida', 'Rio', 'Río', 'Houston', 'Dallas', 'Milan', 'Milán', 'Lagos', 'Darwin', 'Perth', 'Durban', 'Medina', 'Brooklyn', 'Manhattan', 'Hollywood', 'Oxford', 'Harvard', 'Yale', 'Stanford', 'Princeton', 'Davos')}
# Un gentilicio solo ubica si acompaña a una institución del país («Dutch court», «gobierno italiano»); con personas o cosas
# («Indian tourist», «Russian strikes») la noticia suele ocurrir en otra parte: ahí solo sirve para confirmar una ciudad o un estado.
INSTIT = set('''court courts government govt police parliament president premier prime pm minister ministry authorities officials lawmakers mps senate congress election elections voters economy
central capital city town village province region island isle judge judges prosecutor prosecutors regulator regulators watchdog cabinet king queen opposition mayor coast
tribunal tribunales gobierno policia parlamento presidente presidenta ministro ministra ministerio autoridades congreso senado elecciones economia justicia fiscalia juez jueza corte capital ciudad isla
provincia region canciller cancilleria banco alcalde alcaldesa oposicion costa gouvernement justice governo policia tribunal regierung gericht polizei'''.split())
# «US» delante de estas palabras (o «de EE. UU.» detrás) describe a una persona o una medida, no el lugar de la noticia
USA_ATRIB = set('''ambassador embassy envoy dollar dollars tourist tourists citizen citizens national nationals visa visas sanctions tariff tariffs aid strike strikes airstrike airstrikes blockade threat threats
pressure troops forces base bases military navy army warship warships drone drones attack attacks variant unmanned deportation deportations deportees
embajador embajadora embajada dolar aranceles sanciones ataque ataques amenaza amenazas presion tropas bloqueo bases'''.split())
# Nombres de país que son también palabras o nombres de persona corrientes (Man, Granada, Mauricio, Island, Gana, Salvador…): solo cuentan si el medio es de ese país
SOLO_PROPIO = {'man', 'granada', 'grenade', 'mauricio', 'maurice', 'mauricia', 'dominique', 'dominika', 'montserrat', 'palau', 'jersey', 'norfolk', 'island', 'benim', 'indie', 'oma', 'gana', 'chili', 'salvador', 'salwador'}
SIGLAS = {'usa', 'uae', 'rdc', 'drc'}   # siglas que sí son un país
# «Jordan» y «Chad» son también nombres de persona muy frecuentes (Jordan Bardella, Michael Jordan): solo cuentan como país en contexto de país
PERSONA = {'jordan', 'chad'}
TRAS = PREP | set('to from of and with de du y con a para desde hacia entre'.split())
FAMOSOS = re.compile(r"\b(Sydney Sweeney|Paris Hilton|Paris Jackson|Brooklyn Beckham|Whitney Houston|Denzel Washington|Kerry Washington|George Washington|Dakota Johnson|Dakota Fanning|Indiana Jones|Hannah Montana|Joe Montana|"
                     r"Virginia Giuffre|Virginia Woolf|Carolina Herrera|Carolina Marín|Milan Kundera|Jack London|Santiago Abascal|Santiago Peña|Kobe Bryant|Lima Ribeiro|León XIV|Leo XIV|Emily (?:in|en|em) Paris)\b")
CLUBES = re.compile(r"\b(Texas Instruments|New York Times|Wall Street Journal|Washington Post|New York Post|Los Angeles Times|Boston Globe|Miami Herald|Real Madrid|Atlético de Madrid|Bayern Munich|Bayern München|Paris Saint-Germain|"
                    r"Inter Miami|Manchester (United|City)|Santiago Bernabéu|FC Barcelona|Barcelona SC|Inter de Milán|Inter Milan|AC Milan|Sporting de Lisboa|Arkansas Democrat-Gazette|USS [A-Z][a-z]+)\b")

def buscar(texto, a3=None, paises=None, estricto=True):
    """Devuelve el índice del lugar que nombra el texto, o None.

    Reglas (estricto=True; es mejor no ubicar que ubicar mal):
      a. una ciudad de otro país que el del medio (`a3`) solo cuenta si es capital o tiene un millón de habitantes o más,
         o si el texto nombra también su país; las de RIESGO, solo con su país;
      b. un estado o provincia de otro país solo cuenta si es de ESTADOS_FUERA o si el texto nombra también su país;
      c. las siglas (GAO, VAR) no son ciudades ni estados; «Jordan» y «Chad» solo son países en contexto de país;
      d. entre varios lugares gana el que va tras «en» / «in»; si ninguno y el texto nombra el país del medio, ese;
         si no, el más concreto y, a igualdad, el primero; después se afina con una ciudad o estado del mismo país si el texto lo nombra;
      e. un gentilicio solo ubica junto a una institución («Dutch court»); Estados Unidos y las sedes de gobierno ceden ante otro lugar nombrado.
    Nombres repetidos en varios países (Valencia, Córdoba, Mérida, Santiago, Georgia…):
      1. si el texto nombra también un país (o `paises` trae los ya nombrados en el titular), gana el lugar de ese país;
      2. si no, gana el lugar del país del medio (`a3`);
      3. si no, solo se acepta el mayor cuando es al menos cinco veces más grande que el segundo;
      4. si sigue la duda, ese nombre no se usa.
    estricto=False es la búsqueda de siempre, sin las reglas a–d: se usa para deducir la sede de un medio a partir de su nombre.
    """
    if not texto: return None
    # Escrituras de la India y del sudeste asiático: al separar palabras se cortan en los signos vocálicos y los trozos coinciden con nombres de ciudades (titular nepalí sobre Irán ubicado en Coro). En esos alfabetos no se buscan lugares.
    texto = re.sub(r"[\u0900-\u0DFF\u0E00-\u0FFF\u1000-\u109F\u1780-\u17FF]+", ' ', texto)
    texto = CLUBES.sub(' ', texto) if estricto else re.sub(r"\b(Texas Instruments|New York Times|Wall Street Journal|Washington Post|New York Post|Los Angeles Times|Boston Globe|Miami Herald|Real Madrid|Atlético de Madrid|Bayern Munich|Paris Saint-Germain|Inter Miami|Manchester (United|City)|Santiago Bernabéu)\b", ' ', texto)
    if estricto:
        texto = FAMOSOS.sub(' ', texto)
        texto = re.sub(r"\b(?:[lLdD]|[aAdDnNsS]ell|[aAdDnNsS]ull|[aA]ll|[dD]all)[’'](?=[A-ZÀ-Ý])", ' ', texto)   # l’Ukraine, d’Israël, dell’Iran
        texto = re.sub(r"(?<=\w)[-–/](?=\w)", ' ', texto)   # «Ukraine-Russia ceasefire», «US-China», «Armenia–Russia»: dos nombres, no una palabra
        texto = re.sub(r"\bEE\.?\s?UU\.?|\bU\.S\.(A\.)?|\bUSA\b|\bEUA\b|\bUS\b(?!\$)", ' Estados Unidos ', texto)
    else:
        texto = re.sub(r"\bEE\.?\s?UU\.?|\bU\.S\.(A\.)?|\bUSA\b|\bUS\b(?!\$)", ' Estados Unidos ', texto)
    texto = re.sub(r"\bU\.K\.|\bUK\b", ' Reino Unido ', texto)
    texto = re.sub(r"[’']s\b", '', texto)
    letras = [c for c in texto if c.isalpha()]
    gritado = len(letras) > 8 and sum(1 for c in letras if c.isupper()) > 0.7 * len(letras)   # titular entero en mayúsculas
    M = []   # (posición, índice, clave, fuerza, tras «en»)
    if CJK.search(texto):
        for nom, i in C.items():
            k = texto.find(nom)
            if k >= 0: M.append((k, i, None, NIVEL[P[i][3]], False))
    pal = [(m.group(0), m.start()) for m in re.finditer(r"[^\W\d_]+(?:[.'’-][^\W\d_]+)*\.?", texto)]
    n = len(pal); i = 0
    def tras(i_):
        a = pal[i_ - 1][0].lower().rstrip('.') if i_ > 0 else ''
        b = pal[i_ - 2][0].lower().rstrip('.') if i_ > 1 else ''
        return a in PREP or (a in ART and b in PREP)
    while i < n:
        hecho = False
        for k in (4, 3, 2, 1):
            if i + k > n: continue
            trozo = ' '.join(w for w, _ in pal[i:i + k]); clave = nz(trozo)
            if not clave: continue
            w0 = pal[i][0]; j = None; f = None
            if clave in S: j = S[clave]
            elif w0[0].isupper() or not w0[0].isalpha():
                if clave in N:
                    j = N[clave]; p = P[j]
                    if k == 1 and p[3] == 'c' and p[5] < 100_000 and clave not in AMB: j = None   # ciudades pequeñas de una sola palabra: demasiado ambiguas
                    elif estricto and k == 1 and len(w0) <= 4 and w0.isupper() and not gritado and clave not in SIGLAS: j = None   # siglas: GAO no es Gao, VAR no es el Var, NGA no es Rusia
                    elif estricto and k == 1 and clave in SOLO_PROPIO and p[4] != a3: j = None
                    elif estricto and k == 1 and clave in PERSONA and p[4] != a3:
                        antes = pal[i - 1][0].lower() if i > 0 else ''; sig = pal[i + 1][0] if i + 1 < n else ''
                        if not (antes in TRAS or (i == 0 and sig[:1].islower())): j = None
            if j is None and k == 1 and clave in G and not (estricto and w0.lower() == 'germán'):   # gentilicio
                j = G[clave]; f = 0
                if estricto and (nz(pal[i + 1][0] if i + 1 < n else '') in INSTIT or nz(pal[i - 1][0] if i > 0 else '') in INSTIT): f = 1
            if j is not None:
                if f is None:
                    f = NIVEL[P[j][3]]
                    if estricto and (j == USA_I or clave in INSTITUCION): f = 0.5
                    if estricto and j == USA_I and (nz(pal[i + k][0] if i + k < n else '') in USA_ATRIB or (i > 1 and pal[i - 1][0].lower() == 'de' and nz(pal[i - 2][0]) in USA_ATRIB)): f = 0
                en = estricto and f >= 0.5 and tras(i)
                if en and f == 0.5: f = 1 if j == USA_I else 3
                M.append((pal[i][1], j, clave if clave in N and N[clave] == j else None, f, en)); hecho = True
            if hecho: i += k; break
        if not hecho: i += 1
    nombrados = set(paises or ()) | {P[j][4] for _, j, _, _, _ in M if P[j][3] == 'p'}
    cand = []
    for pos, j, clave, f, en in M:
        if clave in AMB:
            c_ = AMB[clave]
            de = [c for c in c_ if P[c][4] in nombrados] or ([c for c in c_ if P[c][4] == a3] if a3 else [])
            if de: j = max(de, key=lambda c: P[c][5])
            else:
                o = sorted(c_, key=lambda c: -P[c][5])
                if P[o[0]][5] >= 5 * max(1, P[o[1]][5]) and P[o[0]][3] == 'c': j = o[0]
                else: continue
        if P[j][4] == 'GEO' and P[j][3] == 'p' and a3 in ('USA', 'CAN') and GEORGIA_EEUU is not None: j = GEORGIA_EEUU; f = 2   # en un medio de EE. UU., «Georgia» es el estado
        p = P[j]
        if estricto and p[3] != 'p' and p[4] != a3 and p[4] not in nombrados:
            if p[3] == 'c' and (p[5] < 1_000_000 or clave in RIESGO): continue
            if p[3] == 'e' and p[4] not in ESTADOS_FUERA: continue
        if estricto and f == 0: continue   # gentilicio suelto: confirma (ya está en `nombrados`), no ubica
        cand.append((1 if en else 0, f, -pos, j))
    if not cand: return None
    if not estricto:
        m = max(cand, key=lambda c: (NIVEL[P[c[3]][3]], c[2], c[3]))
        return m[3]
    # Si el titular nombra el país del propio medio y ningún otro lugar va tras «en» / «in», la noticia se queda en casa
    # («Brazil buys Israel weapons…» en un medio de Brasil; «Sri Lanka approves contract with China’s Shenyang Mint»).
    casa = [c for c in cand if a3 and P[c[3]][4] == a3]
    if casa and not any(c[0] and P[c[3]][4] != a3 for c in cand): cand = casa
    m = max(cand)
    # afinar: una ciudad o un estado del mismo país que el texto también nombra
    mas = [c for c in cand if P[c[3]][4] == P[m[3]][4] and c[1] > m[1]]
    if mas: m = max(mas, key=lambda c: (c[1], c[2]))
    return m[3]

def punto(i, modo, clave=''):
    """Una ciudad va en su sitio. Un país o un estado no es un punto: el titular se reparte dentro de él (siempre en el mismo sitio para el mismo titular).
    Devuelve [lon, lat, nombre, modo, país ISO-3] y, si es distinto del español, el nombre en inglés."""
    p = P[i]; q = PTS.get(str(i)); fin = [p[4]] + ([p[6]] if len(p) > 6 else [])
    if p[3] != 'c' and q:
        x, y = q[zlib.crc32(clave.encode('utf-8')) % len(q)]
        return [x, y, p[2], modo] + fin
    return [p[0], p[1], p[2], modo] + fin

def mismo(g, clave, modo='c'):
    """El mismo lugar para otro titular (la misma noticia contada por otro medio): si es un país o un estado, en otro punto dentro de él."""
    a3 = g[4] if len(g) > 4 else None
    i = PAIS.get(a3)
    if i is not None and P[i][2] == g[2]: return punto(i, modo, clave)
    i = ESTADO.get((g[2], a3))
    if i is not None and PTS.get(str(i)): return punto(i, modo, clave)
    return [g[0], g[1], g[2], modo] + list(g[4:])

def por_sede(h, clave):
    """Titular sin lugar propio: se reparte por el país donde tiene su sede el medio."""
    i = PAIS.get(h[3]) if len(h) > 3 else None
    return punto(i, 'm', clave)[:4] if i is not None else [h[0], h[1], h[2], 'm']

def ubicar(titulo, resumen=None, a3=None, estricto=True):
    """[lon, lat, nombre, 't', país…] si el titular nombra un lugar claro; None si no. a3: país del medio.
    El resumen solo afina: si el titular nombra un país y el resumen una ciudad o un estado de ese país, se usa esa ciudad o estado.
    estricto=False: para textos que no son titulares (la dirección de un centro de datos en capas.py), sin las reglas de titulares."""
    i = buscar(titulo, a3, None, estricto)
    if i is None: return None
    if P[i][3] == 'p' and resumen:
        j = buscar(resumen, a3, [P[i][4]], estricto)
        if j is not None and P[j][3] != 'p' and P[j][4] == P[i][4]: return punto(j, 't', titulo)
    return punto(i, 't', titulo)

def sede(medio):
    """Sede del medio: [lon, lat, nombre] o None. medio = {'n': nombre, 's': dominio, 'r': región}."""
    def de(txt):
        i = buscar(txt, estricto=False)
        if i is None: i = N.get(nz(txt))
        if i is None: return None
        if P[i][3] == 'p' and P[i][4] in CAPITAL: i = CAPITAL[P[i][4]]
        return P[i][:3] + [P[i][4]]
    n = medio['n']
    if n in SEDES: return de(SEDES[n]) if SEDES[n] else None
    m = re.search(r'\s[—–]\s(.+)$', n)
    if m: return de(m.group(1))
    if medio.get('r') == 'general': return None
    t = (medio.get('s') or '').split('.')[-1]
    if t in TLD and TLD[t] in CAPITAL: return P[CAPITAL[TLD[t]]][:3] + [TLD[t]]
    return de(n)

if __name__ == '__main__':
    f = sys.argv[1]; d = json.load(open(f, encoding='utf-8'))
    for m in d['medios']:
        h = sede(m)
        if h: m['h'] = h
        else: m.pop('h', None)
    for a in d['titulares']:
        h_ = d['medios'][a['m']].get('h')
        g = ubicar(a['t'], None, h_[3] if h_ and len(h_) > 3 else None) or (por_sede(h_, a['t']) if h_ else None)
        if g: a['g'] = g
        else: a.pop('g', None)
    json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    T = d['titulares']; print('titulares', len(T), 'por el lugar del titular', sum(1 for a in T if a.get('g', [0, 0, 0, ''])[3] == 't'), 'por el país del medio', sum(1 for a in T if a.get('g', [0, 0, 0, ''])[3] == 'm'), 'sin punto', sum(1 for a in T if 'g' not in a), 'medios con sede', sum(1 for m in d['medios'] if 'h' in m))
