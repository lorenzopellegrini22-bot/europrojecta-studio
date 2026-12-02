"""Fonte nazionale: Dipartimento per lo Sport della Presidenza del Consiglio, «Bandi e avvisi»
(verifica del 02/12/2026, dettagli in docs/fonti/ministeri.md).

Il sito ha una sezione per ogni misura (Sport e periferie, Sport illumina, avviso oratori,
contributi ai gestori di piscine…); dentro ciascuna, le notizie in ordine dalla più recente:
pubblicazione dell'avviso, proroghe, FAQ, graduatorie. Le date non sono strutturate.

Come si raccoglie:
1. dalla pagina https://www.sport.governo.it/it/bandi-e-avvisi/ le sezioni delle misure;
2. per ogni sezione, le NOTIZIE_PER_SEZIONE notizie più recenti;
3. la sezione è un bando se nel testo delle notizie c'è un termine per le domande
   (app/sources/ministeri/scadenze.py); vale il termine più lontano (es. una proroga).
I destinatari cambiano da misura a misura (comuni, associazioni sportive, enti di
promozione): non si fissano qui, li valuta l'abbinamento dal testo.
robots.txt: «Allow: /».
"""

import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

from app.sources import http
from app.sources.base import RecordBando, RequisitiFonte
from app.sources.ministeri.scadenze import termini_domande
from app.sources.regioni import comune
from app.sources.regioni.comune import ErroreFormato

CODICE = "dipartimento_sport"
NOME = "Dipartimento per lo Sport (bandi e avvisi)"
BASE = "https://www.sport.governo.it"
URL = f"{BASE}/it/bandi-e-avvisi/"
PERCORSO = "/it/bandi-e-avvisi/"
NOTIZIE_PER_SEZIONE = 3
_SALTA = re.compile(r"faq|domande-frequenti|graduatori|elenco-|esiti|beneficiari", re.I)


def _percorso(href: str) -> str:
    return urlsplit(urljoin(BASE, href)).path


def sezioni(testo_html: str) -> list[dict[str, str]]:
    """Sezioni delle misure: percorsi /it/bandi-e-avvisi/<slug>/ con il loro titolo."""
    s = comune.zuppa(testo_html)
    trovate: dict[str, str] = {}
    for a in s.select(f'a[href*="{PERCORSO}"]'):
        p = _percorso(a["href"])
        parti = [x for x in p.split("/") if x]
        if len(parti) == 3 and p not in trovate:
            trovate[p] = a.get_text(" ", strip=True)
    if not trovate:
        raise ErroreFormato("Dipartimento Sport: nessuna sezione nella pagina Bandi e avvisi")
    return [{"percorso": p, "titolo": t} for p, t in trovate.items()]


def notizie(testo_html: str, sezione: str) -> list[str]:
    """Percorsi delle notizie di una sezione, nell'ordine della pagina (più recenti prima)."""
    s = comune.zuppa(testo_html)
    trovate: list[str] = []
    for a in s.select(f'a[href*="{sezione}"]'):
        p = _percorso(a["href"])
        if p != sezione and p.startswith(sezione) and p not in trovate and not _SALTA.search(p):
            trovate.append(p)
    return trovate


def testo_pagina(testo_html: str) -> tuple[str, str]:
    """(titolo, testo) di una pagina del sito."""
    s = comune.zuppa(testo_html)
    h1 = s.find("h1")
    corpo = s.select_one("#main-page")
    if corpo is None:
        return (h1.get_text(" ", strip=True) if h1 else ""), ""
    return (h1.get_text(" ", strip=True) if h1 else ""), comune.testo_da_html(str(corpo))


def record(sez: dict[str, Any]) -> RecordBando | None:
    testi = [n for n in sez.get("notizie") or [] if n.get("testo")]
    if not testi:
        return None
    apertura, scadenza = None, None
    for n in testi:
        a, s = termini_domande(n["testo"])
        if s and (scadenza is None or s > scadenza):
            scadenza = s
        if a and (apertura is None or a < apertura):
            apertura = a
    if scadenza is None:
        return None
    descrizione = "\n\n".join(f"{n['titolo']}\n{n['testo']}" for n in testi)
    slug = sez["percorso"].strip("/").rsplit("/", 1)[-1]
    req = RequisitiFonte(territorio="nazionale")
    req.da_verificare = ["tipologie_soggetto", "importi", "regime", "modalita", "date"]
    return RecordBando(
        id_esterno=f"sport-{slug}"[:120],
        titolo=sez["titolo"][:300],
        raw={"percorso": sez["percorso"], "titolo": sez["titolo"], "notizie": testi},
        ente="Presidenza del Consiglio dei Ministri - Dipartimento per lo Sport",
        descrizione=descrizione[: comune.MAX_CARATTERI_DESCRIZIONE],
        link_ufficiale=f"{BASE}{sez['percorso']}",
        data_apertura=apertura if apertura and apertura <= scadenza else None,
        data_chiusura=scadenza,
        note_apertura_chiusura=(
            "Termine delle domande letto nelle notizie della misura: da verificare sull'avviso."
        ),
        requisiti=req,
    )


class DipartimentoSport:
    codice = CODICE
    nome = NOME
    url = URL
    soglia_sanita = 0.0
    assenze_per_scomparsa = 2
    vuoto_ammesso = True

    def versione_remota(self, client: httpx.Client) -> str | None:
        return None

    def scarica(self, client: httpx.Client) -> Path:
        elenco = sezioni(http.pagina(client, URL).text)
        for sez in elenco:
            pagina = http.pagina(client, f"{BASE}{sez['percorso']}")
            percorsi = notizie(pagina.text, sez["percorso"])
            sez["notizie"] = []
            # la pagina della sezione può essere già la presentazione dell'avviso
            titolo, testo = testo_pagina(pagina.text)
            if testo:
                prima = {"percorso": sez["percorso"], "titolo": titolo, "testo": testo}
                sez["notizie"].append(prima)
            for p in percorsi[:NOTIZIE_PER_SEZIONE]:
                titolo, testo = testo_pagina(http.pagina(client, f"{BASE}{p}").text)
                sez["notizie"].append({"percorso": p, "titolo": titolo, "testo": testo})
        return comune.salva_pacchetto({"sezioni": elenco})

    def interpreta(self, percorso: Path) -> list[RecordBando]:
        dati = comune.leggi_pacchetto(percorso)
        record_ = [record(s) for s in dati.get("sezioni") or []]
        return [r for r in record_ if r is not None]


FONTE = DipartimentoSport()
