# -*- coding: utf-8 -*-
"""Tema de cada titular de opnflash.com, por palabras clave (sin valoración editorial).

Son las mismas reglas que tenía el sitio en index.html (TEMAS, RX_CONF, RX_POL, esIA). Desde el 24/12/2026 las aplica
el robot, una sola vez por titular, y el sitio usa el resultado: cada titular lleva «tm» (posición en TEMAS, desde 1;
sin «tm» = sin tema claro, «Otros») y titulares.json lleva la lista «temas». Así el tema es el mismo en español y en
inglés, y la cuenta de la línea de tiempo (historia.py → historia.json) coincide con las cajas de titulares.
Si se cambia una regla aquí, cambiarla también en index.html (allí queda como respaldo), y al revés.

Orden en que se miran: 1) «Conflictos armados» solo para las fuentes exclusivas de conflictos (cf); 2) «IA», si el titular
nombra la IA o a sus empresas y productos (las siglas IA y AI, solo en mayúsculas); 3) los demás, por orden de REGLAS.
El texto que se mira: el titular original; si el medio no escribe en inglés ni en español, también su traducción
automática (inglés; si no la hay, español), salvo que esté marcada como dudosa.
"""
import re, unicodedata

TEMAS = ['Conflictos armados', 'Guerra y ámbito militar', 'Política', 'IA', 'Economía', 'Deportes', 'Ciencia y tecnología', 'Salud', 'Clima y medio ambiente', 'Sucesos y justicia', 'Cultura y espectáculos']

def norm(s):
    """Minúsculas y sin acentos, como norm() del sitio."""
    return ''.join(c for c in unicodedata.normalize('NFD', (s or '').lower()) if not '\u0300' <= c <= '\u036f')

# Como en JavaScript sin el modificador «u»: \\b y \\w solo entienden letras sin acento, cifras y «_» (re.ASCII)
RX_IA_S = re.compile('\\b(IA|AI|GenAI|LLMs?|GPT)\\b|\\bA\\.I\\.', re.ASCII)   # sobre el titular tal cual: siglas en mayúsculas
RX_IA = re.compile('\\b(inteligencia artificial|artificial intelligence|intelligence artificielle|intelligenza artificiale|kunstliche intelligenz|generative ai|ia generativa|chatgpt|openai|anthropic|deepmind|deepseek|nvidia|xai|grok|chatbots?|machine learning|aprendizaje automatico|deep learning|deepfakes?|superinteligencia|superintelligence|modelos? de lenguaje|language models?|redes neuronales|red neuronal|neural networks?|hugging face|midjourney|agentic|sam altman|claude (?:ai|code|opus|sonnet|haiku)|gemini (?:ai|pro|ultra|flash|nano))\\b', re.ASCII)     # sobre el titular en minúsculas y sin acentos
REGLAS = [
    ('Guerra y ámbito militar', re.compile('\\b(guerra|guerras|ataque aereo|ataques aereos|ataque militar|ataque con (?:misiles|drones)|bombarde\\w*|misil\\w*|ejercito|militares|tropas|invasion|invade\\w*|ofensiva militar|alto el fuego|tregua|rehenes|otan|hamas|hezbol\\w*|gaza|ucrania\\w*|atentado\\w*|terroris\\w*|golpe de estado|guerrilla\\w*|milicia\\w*|artilleria|conflicto armado|war|wars|airstrikes?|air strikes?|missiles?|military|troops|invasion|ceasefire|hostages?|nato|shelling|army|coup|militia\\w*|ukraine|guerre|armee|otages?|krieg)\\b', re.ASCII)),
    ('Política', re.compile('\\b(president\\w*|gobierno\\w*|eleccion\\w*|electoral\\w*|congreso|senado|parlamento\\w*|ministr\\w*|canciller\\w*|diplomac\\w*|diplomat\\w*|sancion\\w*|cumbre|onu|tratado\\w*|arancel\\w*|frontera\\w*|oposicion|casa blanca|kremlin|pentagono|geopolit\\w*|embajad\\w*|referendum|primer ministro|jefe de estado|government\\w*|election\\w*|parliament\\w*|minister\\w*|sanctions?|summit|treaty|tariffs?|senate|congress|white house|prime minister|embassy|gouvernement|election\\w*|regierung|wahl\\w*|governo|eleic\\w*)\\b', re.ASCII)),
    ('Economía', re.compile('\\b(econom\\w*|inflacion|mercado\\w*|bolsa|dolar|peso|euro|banco\\w*|empresa\\w*|precio\\w*|petroleo|crudo|oro|inversion\\w*|comercio|exportac\\w*|deuda|fmi|pib|empleo|salario\\w*|impuesto\\w*|bitcoin|cripto\\w*|acciones|market\\w*|stocks?|shares|economy|inflation|bank\\w*|prices?|oil|gold|trade|debt|earnings|ipo|fed|investors?|startup\\w*|funding)\\b', re.ASCII)),
    ('Deportes', re.compile('\\b(futbol|gol|goles|partido|liga|copa|mundial|campeon\\w*|torneo|seleccion|tenis|nba|nfl|mlb|beisbol|baloncesto|formula 1|f1|olimpic\\w*|boxeo|ciclismo|rugby|entrenador|fichaje|football|soccer|league|championship|tournament|coach|playoffs?|match|vs|touchdown|cricket|golf)\\b', re.ASCII)),
    ('Ciencia y tecnología', re.compile('\\b(ciencia|cientific\\w*|investigador\\w*|estudio|nasa|espacio|espacial|satelite\\w*|cohete|inteligencia artificial|ia|ai|tecnolog\\w*|software|chip\\w*|semiconductor\\w*|robot\\w*|ciber\\w*|hackeo|hack\\w*|openai|anthropic|google|apple|microsoft|nvidia|science|scientists?|research\\w*|space|rocket|technology|tech|cyber\\w*|quantum|cuantic\\w*)\\b', re.ASCII)),
    ('Salud', re.compile('\\b(salud|hospital\\w*|medic\\w*|vacuna\\w*|virus|brote|epidemia|pandemia|cancer|enfermedad\\w*|oms|farmac\\w*|sanitari\\w*|health|vaccine\\w*|outbreak|disease|doctors?|patients?|drug)\\b', re.ASCII)),
    ('Clima y medio ambiente', re.compile('\\b(clima\\w*|huracan\\w*|tormenta\\w*|inundac\\w*|sequia|incendio\\w*|terremoto\\w*|sismo\\w*|volcan\\w*|lluvia\\w*|ola de calor|medio ambiente|ambiental\\w*|deforestac\\w*|emision\\w*|cop\\d+|climate|hurricane|storm|flood\\w*|wildfire\\w*|earthquake|drought|emissions)\\b', re.ASCII)),
    ('Sucesos y justicia', re.compile('\\b(policia|detenid\\w*|arrest\\w*|asesin\\w*|homicid\\w*|crimen|narco\\w*|cartel|juicio|tribunal\\w*|juez|jueza|fiscal\\w*|condena\\w*|sentencia|carcel|prision|secuestr\\w*|robo|accidente|muert\\w*|police|murder\\w*|court|judge|trial|jail|prison|sentenced|killed|shooting|crash|fbi|ice)\\b', re.ASCII)),
    ('Cultura y espectáculos', re.compile('\\b(cine|pelicula\\w*|serie|musica|concierto|cantante|actor|actriz|festival|libro\\w*|novela|arte|museo|premio\\w*|oscar|grammy|moda|famos\\w*|estreno|film|movie|music|singer|album|celebrity|fashion|netflix)\\b', re.ASCII)),
]
IA = TEMAS.index('IA') + 1

def tema_txt(txt):
    """El tema de un texto, por las reglas de palabras (0 = sin tema claro)."""
    t = norm(txt)
    if RX_IA_S.search(txt or '') or RX_IA.search(t): return IA
    for nombre, rx in REGLAS:
        if rx.search(t): return TEMAS.index(nombre) + 1
    return 0

def tema(titulo, idioma=None, en=None, es=None, cf=False):
    """Posición del tema en TEMAS (desde 1) o 0 si el titular no tiene tema claro.
    idioma: el del medio; en, es: traducciones automáticas no dudosas (o None); cf: fuente exclusiva de conflictos armados."""
    if cf: return 1
    txt = titulo or ''
    if idioma not in ('en', 'es'):
        tr = en or es
        if tr: txt = tr + ' · ' + txt
    return tema_txt(txt)
