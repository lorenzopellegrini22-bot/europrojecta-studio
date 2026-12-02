"""Termini delle domande scritti nel testo di un comunicato o di un avviso.

I siti dei ministeri non hanno date strutturate: il termine sta in frasi come
«la richiesta di contributo deve essere trasmessa … a partire dal 1° dicembre 2026 ed entro
le ore 23:59 del 15 gennaio 2027» oppure «le candidature potranno essere trasmesse … fino
alle ore 17:00 del 30 ottobre 2026».

Una data conta come termine delle domande se:
- poco prima (40 caratteri) c'è «entro», «fino al», «scadenza», «termine»;
- nella frase (fino a 160 caratteri prima) si parla di domande, candidature, istanze o
  richieste;
- nella stessa frase non si parla di fasi successive (selezione, esame, graduatoria,
  rendicontazione, erogazione, lavori…): «la selezione delle candidature da parte delle
  Regioni è prorogata al 10 dicembre» non è il termine per chi presenta la domanda.
"""

import re
from datetime import date

from app.sources.regioni.comune import MESI

_DATA = re.compile(
    r"\b(\d{1,2})(?:°|º)?(?:/(\d{1,2})/(\d{4})|\s+(" + "|".join(MESI) + r")\s+(\d{4}))",
    re.IGNORECASE,
)
_TERMINE = re.compile(r"entro|fino|scadenz|termine|prorogat|differit", re.IGNORECASE)
_DOMANDE = re.compile(
    r"domand|candidatur|istanz|richiest|manifestazion\w* di interesse|proposte progettuali|"
    r"presentazione dei progetti|partecipazion",
    re.IGNORECASE,
)
_APERTURA = re.compile(r"(a partire|a decorrere) da|dalle ore|dal\b", re.IGNORECASE)
_FASI_SUCCESSIVE = re.compile(
    r"selezion|esame|valutazion|istruttori|graduatori|rendicontazion|erogazion|liquidazion|"
    r"aggiudicazion|affidament|lavori|collaud|conclusion|ultimazion|certificazion|"
    r"monitoraggio|impegn|accredit|pagament",
    re.IGNORECASE,
)


def _date(testo: str) -> list[tuple[int, date]]:
    trovate = []
    for m in _DATA.finditer(testo):
        g = int(m.group(1))
        try:
            if m.group(2):
                d = date(int(m.group(3)), int(m.group(2)), g)
            else:
                d = date(int(m.group(5)), MESI[m.group(4).lower()], g)
        except ValueError:
            continue
        trovate.append((m.start(), d))
    return trovate


# fine frase: punto o punto e virgola, ma non dopo «n.», «art.», «lett.», «co.», «D.», «L.»
_FINE_FRASE = re.compile(r"(?<![\s(]n)(?<!art)(?<!ett)(?<![\s(]co)(?<![\s(.][A-Z])[.;]\s")


def _frase(testo: str, pos: int, ampiezza: int = 400) -> str:
    """La frase che porta alla data: dall'ultima fine frase (al massimo `ampiezza` caratteri)."""
    pezzo = testo[max(0, pos - ampiezza) : pos]
    fini = [m.end() for m in _FINE_FRASE.finditer(pezzo)]
    return pezzo[fini[-1] :] if fini else pezzo


def termini_domande(testo: str) -> tuple[date | None, date | None]:
    """(apertura, scadenza) delle domande trovate nel testo; None se non c'è un termine.
    Con più termini (es. una proroga) vale il più lontano."""
    apertura: date | None = None
    scadenze: list[date] = []
    # il grassetto sulla data spezza la riga: «…trasmesse fino alle ore 17:00 del\n30 ottobre»
    testo = re.sub(r"\s+", " ", testo)
    for pos, d in _date(testo):
        frase = _frase(testo, pos)
        if not _DOMANDE.search(frase) or _FASI_SUCCESSIVE.search(frase[-80:]):
            continue
        if _APERTURA.search(testo[max(0, pos - 20) : pos]):
            if apertura is None or d < apertura:
                apertura = d
        elif _TERMINE.search(testo[max(0, pos - 40) : pos]):
            scadenze.append(d)
    scadenza = max(scadenze) if scadenze else None
    if apertura and scadenza and apertura > scadenza:
        apertura = None
    return apertura, scadenza
