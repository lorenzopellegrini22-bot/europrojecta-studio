"""Fonte nazionale per gli enti locali: Ministero dell'Interno, Finanza locale (verifica del
02/12/2026, dettagli in docs/fonti/ministeri.md).

La Direzione Centrale per la Finanza Locale annuncia con un «comunicato» le domande di
contributo riservate agli enti locali (es. contributi per la progettazione, per la messa in
sicurezza di edifici e territorio, per strade e scuole), con il termine scritto nel testo:
«la richiesta di contributo deve essere trasmessa … dal 1° dicembre 2026 ed entro le ore
23:59 del 15 gennaio 2027».

Come si raccoglie:
1. elenco dei comunicati https://dait.interno.gov.it/finanza-locale/notizie?page=N (20 per
   pagina, i più recenti per primi): si leggono le prime PAGINE_ELENCO pagine;
2. si aprono solo i comunicati il cui sommario parla di contributi o finanziamenti;
3. un comunicato diventa un bando se nel testo c'è un termine per le domande
   (app/sources/ministeri/scadenze.py). I comunicati già scaduti restano nell'elenco con la
   loro data: lo stato lo calcola il runner.
robots.txt: vieta solo cartelle tecniche (/core/, /admin/, ricerca…), non le notizie.
"""

import re
from pathlib import Path
from typing import Any

import httpx

from app.sources import http
from app.sources.base import RecordBando, RequisitiFonte
from app.sources.ministeri.scadenze import termini_domande
from app.sources.regioni import comune
from app.sources.regioni.comune import ErroreFormato

CODICE = "ministero_interno"
NOME = "Ministero dell'Interno (Finanza locale: contributi agli enti locali)"
BASE = "https://dait.interno.gov.it"
URL = f"{BASE}/finanza-locale/notizie"
PAGINE_ELENCO = 4

# Sommari che annunciano un contributo o un finanziamento
_CONTRIBUTO = re.compile(r"contribut|finanziament|fondo per|incentiv|risorse per", re.I)
# …ma non i pagamenti, le rendicontazioni e i riparti di quanto già assegnato
_GIA_ASSEGNATO = re.compile(
    r"^\s*(pagamento|rendicontazione|rimborso|erogazione|quantificazione|monitoraggio|"
    r"proroga del termine di conclusione|corso)",
    re.I,
)
# «Approvazione delle modalità di trasmissione dell'istanza per la richiesta di contributo…»
# diventa «Richiesta di contributo…»: nel titolo conta di che contributo si tratta
_PREAMBOLO = re.compile(
    r"^(approvazione|definizione) dell[ae] modalit\w+ (di|per la) (trasmissione|presentazione) "
    r"dell.?(istanz[ae]|richiest[ae]|domand[ae]) per (la |il |l.)?",
    re.I,
)


def titolo(voce: dict[str, Any]) -> str:
    sommario = re.sub(r"\s+", " ", voce.get("sommario") or "").strip().rstrip(".")
    sommario = _PREAMBOLO.sub("", sommario)
    if not sommario:
        return voce["titolo"]
    return (sommario[0].upper() + sommario[1:])[:300]


def elenco(testo_html: str) -> list[dict[str, str]]:
    """Comunicati di una pagina elenco: link, titolo, data, sommario."""
    s = comune.zuppa(testo_html)
    articoli = s.select("article.search-article-result")
    if not articoli and "search-article-result" not in testo_html:
        raise ErroreFormato("Finanza locale: elenco dei comunicati non trovato")
    voci = []
    for art in articoli:
        a = art.select_one("h2 a[href]")
        if a is None:
            continue
        sommario = art.select_one(".search-article-result-dx p")
        data = art.select_one("time[datetime]")
        voci.append(
            {
                "link": http_assoluto(a["href"]),
                "titolo": a.get_text(" ", strip=True),
                "sommario": sommario.get_text(" ", strip=True) if sommario else "",
                "data": (data["datetime"][:10] if data else ""),
            }
        )
    return voci


def http_assoluto(href: str) -> str:
    return href if href.startswith("http") else f"{BASE}{href}"


def interessa(voce: dict[str, str]) -> bool:
    sommario = voce.get("sommario") or ""
    return bool(_CONTRIBUTO.search(sommario)) and not _GIA_ASSEGNATO.search(sommario)


def testo_comunicato(testo_html: str) -> str:
    s = comune.zuppa(testo_html)
    corpo = s.select_one(".field--name-body") or s.select_one(".content-article")
    if corpo is None:
        raise ErroreFormato("Finanza locale: testo del comunicato non trovato")
    return comune.testo_da_html(str(corpo))


def record(voce: dict[str, Any]) -> RecordBando | None:
    testo = voce.get("testo") or ""
    apertura, scadenza = termini_domande(testo)
    if scadenza is None:
        return None
    slug = voce["link"].rstrip("/").rsplit("/", 1)[-1]
    req = RequisitiFonte(
        territorio="nazionale",
        tipologie_soggetto=["Ente Pubblico"],
        forma_agevolazione=["Contributo/Fondo perduto"],
    )
    req.da_verificare = ["importi", "regime", "modalita", "categorie_spesa", "date"]
    return RecordBando(
        id_esterno=f"interno-{slug}",
        titolo=titolo(voce),
        raw={k: voce.get(k) for k in ("link", "titolo", "sommario", "data", "testo")},
        ente="Ministero dell'Interno - Direzione Centrale per la Finanza Locale",
        descrizione=f"{voce['titolo']}. {testo}"[: comune.MAX_CARATTERI_DESCRIZIONE],
        link_ufficiale=voce["link"],
        data_apertura=apertura,
        data_chiusura=scadenza,
        note_apertura_chiusura=(
            "Termine delle domande letto nel testo del comunicato: da verificare sul decreto."
        ),
        requisiti=req,
    )


class MinisteroInterno:
    codice = CODICE
    nome = NOME
    url = URL
    soglia_sanita = 0.0
    assenze_per_scomparsa = 3  # i comunicati più vecchi escono dalle pagine lette
    vuoto_ammesso = True  # mesi senza domande aperte sono normali

    def versione_remota(self, client: httpx.Client) -> str | None:
        return None

    def scarica(self, client: httpx.Client) -> Path:
        voci: list[dict[str, str]] = []
        for n in range(PAGINE_ELENCO):
            r = http.pagina(client, URL, params={"page": str(n)})
            voci += elenco(r.text)
        for voce in voci:
            if interessa(voce):
                voce["testo"] = testo_comunicato(http.pagina(client, voce["link"]).text)
        return comune.salva_pacchetto({"voci": voci})

    def interpreta(self, percorso: Path) -> list[RecordBando]:
        dati = comune.leggi_pacchetto(percorso)
        record_ = [record(v) for v in dati.get("voci") or [] if v.get("testo")]
        return [r for r in record_ if r is not None]


FONTE = MinisteroInterno()
