"""Temi di interesse del cliente: «cerca solo bandi per l'edilizia scolastica» e simili.

Ogni tema ha parole chiave (italiano per i bandi nazionali e regionali, inglese per quelli
europei) che si cercano nel titolo e all'inizio della descrizione del bando, già
normalizzati (minuscole, senza accenti: app.utils.ricerca.normalizza).

Nell'abbinamento (app/opportunita/abbinamento.py):
- tema nel titolo: +15 («Tema di interesse: Edilizia scolastica»);
- tema solo nella descrizione: +5 («forse», da verificare);
- nessun tema: −10, oppure escluso se il cliente ha scelto «solo questi temi».

«per» dice a chi si propone il tema nel modulo del cliente: enti pubblici, imprese o tutti.
"""

import re
from typing import Any

# codice → (etichetta, per chi, parole chiave)
TEMI: dict[str, tuple[str, str, str]] = {
    # --- Enti pubblici --------------------------------------------------------------------
    "edilizia_scolastica": (
        "Edilizia scolastica e asili",
        "enti",
        # solo l'edilizia: «scuola» da sola portava viaggi d'istruzione e corsi IeFP (test 02/12)
        r"edilizia scolastica|edifici scolastici|plessi scolastici|istituti scolastici|"
        r"scuole sicure|sicurezza delle scuole|nuove scuole|costruzione di scuole|"
        r"asil[io] nido|poli? dell.?infanzia|mense scolastiche|palestre scolastiche|"
        r"school buildings?",
    ),
    "strade_mobilita": (
        "Strade, ponti e mobilità",
        "enti",
        r"strad[ae]|viabilita|pont[ei]\b|piste ciclabili|ciclovi[ae]|mobilita sostenibile|"
        r"trasporto pubblico|parcheggi|roads?\b|bridges?\b|cycling|public transport",
    ),
    "dissesto_idrogeologico": (
        "Dissesto idrogeologico e protezione civile",
        "enti",
        r"dissesto|idrogeologic\w*|frane?\b|alluvion\w*|messa in sicurezza del territorio|"
        r"protezione civile|rischio sismico|adeguamento sismico|prevenzione sismica|"
        r"landslides?|floods?\b|civil protection",
    ),
    "rigenerazione_urbana": (
        "Rigenerazione urbana e spazi pubblici",
        "enti",
        r"rigenerazione urbana|riqualificazione urban\w*|centri storici|centro storico|"
        r"spazi pubblici|verde urbano|aree verdi|borgh[io]|arredo urbano|"
        r"urban regeneration|public spaces?|neighbourhoods?(?! (east|south))",
    ),
    "acqua_rifiuti": (
        "Acqua, rifiuti e bonifiche",
        "enti",
        r"rifiuti|raccolta differenziata|bonific\w*|servizio idrico|depurazion\w*|"
        r"acquedott\w*|fognatur\w*|risorse idriche|economia circolare|waste|wastewater|"
        r"water management",
    ),
    "sociale_welfare": (
        "Servizi sociali e welfare",
        "tutti",
        r"servizi sociali|inclusione sociale|anzian\w*|disabilita|poverta|famigli\w*|"
        r"minori|non autosufficien\w*|welfare|terzo settore|social inclusion|"
        r"homelessness",
    ),
    "digitalizzazione_pa": (
        "Digitalizzazione della PA",
        "enti",
        r"pa digitale|transizione digitale|servizi digitali|servizi online|pagopa|app io|"
        r"spid|cloud|cybersicurezza|digitalizzazione|interoperabilita|"
        r"e-government|digital public services",
    ),
    "sicurezza_urbana": (
        "Sicurezza urbana e polizia locale",
        "enti",
        r"videosorveglianza|polizia locale|sicurezza urbana|sicurezza integrata",
    ),
    "memoria_cittadinanza": (
        "Cittadinanza, memoria e gemellaggi",
        "enti",
        r"gemellagg\w*|cittadinanza attiva|memoria|pari opportunita|remembrance|"
        r"town[- ]twinning|citizens'? engagement",
    ),
    # --- Imprese ----------------------------------------------------------------------------
    "macchinari_industria": (
        "Macchinari e Industria 4.0",
        "imprese",
        r"macchinar\w*|beni strumentali|industria 4\.0|transizione 4\.0|transizione 5\.0|"
        r"impianti produttivi|nuova sabatini|attrezzature|manufacturing",
    ),
    "digitale_imprese": (
        "Digitalizzazione e software",
        "imprese",
        r"digitalizzazione|digitale|software|e-commerce|cybersecurity|cybersicurezza|"
        r"intelligenza artificiale|cloud|voucher digital\w*|digital\b|artificial intelligence",
    ),
    "ricerca_innovazione": (
        "Ricerca, sviluppo e innovazione",
        "imprese",
        r"ricerca|sviluppo sperimentale|innovazion\w*|brevett\w*|startup innovativ\w*|"
        r"trasferimento tecnologico|research|innovation",
    ),
    "export": (
        "Export e internazionalizzazione",
        "imprese",
        r"export|esportazion\w*|esportat\w*|internazionalizzazion\w*|mercati esteri|"
        r"fiere internazionali|simest",
    ),
    "assunzioni_formazione": (
        "Assunzioni e formazione del personale",
        "imprese",
        r"assunzion\w*|occupazion\w*|formazione|apprendistat\w*|tirocin\w*|competenze|"
        r"lavorator\w*|skills|training",
    ),
    "avvio_impresa": (
        "Nuove imprese e autoimpiego",
        "imprese",
        r"nuove imprese|avvio d.?impresa|autoimpiego|start-?up|imprenditoria femminile|"
        r"imprenditoria giovanile|nuova imprenditorialita|creazione d.?impresa|"
        r"imprese femminili|imprese giovanili",
    ),
    "credito_liquidita": (
        "Credito, garanzie e liquidità",
        "imprese",
        r"credito(?! d.?imposta)|garanzi\w*|liquidita|finanziamenti? agevolat\w*|"
        r"microcredito|confidi|fondo di garanzia|minibond|capitale circolante",
    ),
    "agricoltura": (
        "Agricoltura e agroalimentare",
        "imprese",
        r"agricol\w*|agroalimentar\w*|zootecni\w*|vitivinicol\w*|agriturism\w*|psr|"
        r"sviluppo rurale|pesca|acquacoltura|agri-?food|farming",
    ),
    "turismo_commercio": (
        "Turismo, commercio e ristorazione",
        "imprese",
        r"turism\w*|ricettiv\w*|alberghi\w*|commercio|negozi|esercizi commerciali|"
        r"ristorazion\w*|botteghe|tourism",
    ),
    "edilizia_imprese": (
        "Edilizia e immobili",
        "imprese",
        r"edilizi\w*|ristrutturazion\w*|immobil\w*|costruzion\w*|cantier\w*",
    ),
    # --- Per tutti ---------------------------------------------------------------------------
    "energia": (
        "Energia, efficienza e rinnovabili",
        "tutti",
        r"efficien\w* energetic\w*|efficientamento|rinnovabil\w*|fotovoltaic\w*|"
        r"comunita energetiche|illuminazione pubblica|risparmio energetico|conto termico|"
        r"pompe di calore|energy|renewable|photovoltaic|hydrogen",
    ),
    "cultura": (
        "Cultura e patrimonio",
        "tutti",
        r"cultur\w*|patrimonio|beni culturali|muse[io]|bibliotec\w*|teatr\w*|cinema|"
        r"spettacol\w*|archivi|cultural heritage|creative",
    ),
    "sport": (
        "Sport e impianti sportivi",
        "tutti",
        r"sport\w*|impianti sportivi|palestr\w*|piscin\w*|credito sportivo",
    ),
    "ambiente_clima": (
        "Ambiente, clima e natura",
        "tutti",
        r"ambient\w*|clima\w*|biodiversita|natura|forest\w*|transizione ecologica|"
        r"decarbonizzazione|emissioni|climate|biodiversity|nature",
    ),
}
PER = {"enti": "Enti pubblici", "imprese": "Imprese", "tutti": "Enti e imprese"}

_REGEX = {
    codice: re.compile(rf"(?<![a-z0-9])(?:{parole})", re.IGNORECASE)
    for codice, (_e, _p, parole) in TEMI.items()
}


def etichetta(codice: str) -> str:
    return TEMI[codice][0] if codice in TEMI else codice


def per_tipo(tipo_soggetto: str | None) -> list[tuple[str, str]]:
    """Temi da proporre nel modulo per un tipo di cliente: prima i suoi, poi quelli di tutti."""
    proprio = "enti" if tipo_soggetto == "ente_pubblico" else "imprese"
    return [(c, t[0]) for c, t in TEMI.items() if t[1] == proprio] + [
        (c, t[0]) for c, t in TEMI.items() if t[1] == "tutti"
    ]


def temi_del_bando(b: Any) -> tuple[set[str], set[str]]:
    """(temi nel titolo, temi solo all'inizio della descrizione). Nella descrizione serve
    che il tema torni almeno due volte: una parola sola (es. «famiglie» in un bando per
    i Confidi) portava bandi fuori tema (test dei 50 scenari, 02/12/2026)."""
    from app.utils.ricerca import normalizza

    titolo = normalizza(getattr(b, "titolo", None) or "")
    testo = normalizza((getattr(b, "descrizione", None) or "")[:1200])
    nel_titolo = {c for c, r in _REGEX.items() if r.search(titolo)}
    nel_testo = {c for c, r in _REGEX.items() if len(r.findall(testo)) >= 2} - nel_titolo
    return nel_titolo, nel_testo
