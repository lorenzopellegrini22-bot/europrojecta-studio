"""Fonti dei ministeri per gli enti locali: termini delle domande nel testo, Finanza locale
(Ministero dell'Interno), Dipartimento per lo Sport.

L'HTML è costruito qui con la stessa struttura delle pagine (verifica del 02/12/2026), con
testi di prova."""

from datetime import date

from app.sources.ministeri import interno, sport
from app.sources.ministeri.scadenze import termini_domande

# --- Termini delle domande ------------------------------------------------------------------


def test_apertura_e_scadenza_delle_domande():
    testo = (
        "La richiesta di contributo deve essere trasmessa tramite la piattaforma prevista dal "
        "decreto legislativo 29 dicembre 2011, n. 229, a partire dal 1° dicembre 2026 ed entro "
        "le ore 23:59 del 15 gennaio 2027, a pena di decadenza."
    )
    assert termini_domande(testo) == (date(2026, 12, 1), date(2027, 1, 15))


def test_proroga_vale_il_termine_piu_lontano_anche_con_la_data_in_grassetto():
    testo = (
        "Nuova scadenza. Le candidature potranno essere trasmesse fino alle ore 17:00 del\n"
        "30 ottobre 2026\n, anziché fino alle ore 12:00 del 16 ottobre 2026."
    )
    assert termini_domande(testo) == (None, date(2026, 10, 30))


def test_le_fasi_successive_non_sono_il_termine_delle_domande():
    testo = (
        "È prorogato il termine per la fase di esame e selezione delle candidature da parte "
        "delle Regioni; tale termine è fissato alle ore 12:00 del 10 dicembre 2026. "
        "Le domande ammesse saranno pubblicate in graduatoria entro il 20 gennaio 2027."
    )
    assert termini_domande(testo) == (None, None)


def test_senza_domande_nessun_termine():
    testo = "È prorogato al 15 gennaio 2027 il termine per l'invio della certificazione."
    assert termini_domande(testo) == (None, None)


# --- Ministero dell'Interno, Finanza locale ------------------------------------------------


def _articolo(slug: str, data: str, sommario: str) -> str:
    return f"""
<article class="search-article-result"><div class="row">
  <div class="search-article-result-sx col-md-12 col-lg-3"><h3>Notizia</h3>
    <p class="search-article-result-data">
      <time class="datetime" datetime="{data}T12:00:00Z">x</time></p>
  </div>
  <div class="search-article-result-dx col-md-12 col-lg-9">
    <h2><a href="/finanza-locale/notizie/{slug}" hreflang="it">Comunicato di prova</a></h2>
    <p>{sommario}</p>
  </div>
</div></article>"""


ELENCO_INTERNO = (
    "<html><body>"
    + _articolo(
        "comunicato-a",
        "2026-11-27",
        "Approvazione delle modalità di trasmissione dell'istanza per la richiesta di "
        "contributo, annualità 2027, per la progettazione.",
    )
    + _articolo("comunicato-b", "2026-11-30", "Prorogato il termine per la certificazione")
    + _articolo("comunicato-c", "2026-10-28", "Pagamento del saldo del contributo spettante.")
    + "</body></html>"
)


def test_interno_elenco_e_filtro_dei_sommari():
    voci = interno.elenco(ELENCO_INTERNO)
    assert [v["link"].rsplit("/", 1)[1] for v in voci] == [
        "comunicato-a",
        "comunicato-b",
        "comunicato-c",
    ]
    assert voci[0]["link"].startswith("https://dait.interno.gov.it/finanza-locale/notizie/")
    assert voci[0]["data"] == "2026-11-27"
    # si apre solo il comunicato che annuncia un contributo; non i pagamenti
    assert [interessa for interessa in map(interno.interessa, voci)] == [True, False, False]


def test_interno_record_con_termine_e_titolo_leggibile():
    pagina = (
        '<div class="content-article"><div class="field--name-body"><p>La richiesta di '
        "contributo va trasmessa dal 1° dicembre 2026 ed entro il <strong>15 gennaio 2027"
        "</strong>.</p></div></div>"
    )
    voce = interno.elenco(ELENCO_INTERNO)[0] | {"testo": interno.testo_comunicato(pagina)}
    r = interno.record(voce)
    assert r is not None
    assert r.titolo == "Richiesta di contributo, annualità 2027, per la progettazione"
    assert (r.data_apertura, r.data_chiusura) == (date(2026, 12, 1), date(2027, 1, 15))
    assert r.requisiti.tipologie_soggetto == ["Ente Pubblico"]
    assert r.requisiti.territorio == "nazionale"
    assert r.id_esterno == "interno-comunicato-a"
    # un comunicato senza termine per le domande non è un bando
    assert interno.record(voce | {"testo": "Si comunica il riparto del fondo."}) is None


# --- Dipartimento per lo Sport --------------------------------------------------------------

ELENCO_SPORT = """<html><body>
<ul><li><a href="/it/bandi-e-avvisi/">Bandi e avvisi</a></li></ul>
<ul>
 <li><a href="/it/bandi-e-avvisi/sport-e-periferie-prova/">Sport e periferie prova</a></li>
 <li><a href="/it/bandi-e-avvisi/oratori-prova/">Avviso oratori prova</a></li>
 <li><a href="/it/bandi-e-avvisi/oratori-prova/pubblicato-l-avviso/">notizia</a></li>
</ul></body></html>"""

SEZIONE_ORATORI = """<html><body><h1>Avviso oratori prova</h1>
<div id="main-page">
 <a href="/it/bandi-e-avvisi/oratori-prova/prorogati-i-termini/">Prorogati i termini</a>
 <a href="/it/bandi-e-avvisi/oratori-prova/domande-frequenti-faq/">FAQ</a>
 <a href="/it/bandi-e-avvisi/oratori-prova/pubblicato-l-avviso/">Pubblicato l'avviso</a>
</div></body></html>"""


def test_sport_sezioni_e_notizie():
    sez = sport.sezioni(ELENCO_SPORT)
    assert [s["percorso"] for s in sez] == [
        "/it/bandi-e-avvisi/sport-e-periferie-prova/",
        "/it/bandi-e-avvisi/oratori-prova/",
    ]
    notizie = sport.notizie(SEZIONE_ORATORI, "/it/bandi-e-avvisi/oratori-prova/")
    # le FAQ non contano; l'ordine della pagina resta (più recenti prima)
    assert notizie == [
        "/it/bandi-e-avvisi/oratori-prova/prorogati-i-termini/",
        "/it/bandi-e-avvisi/oratori-prova/pubblicato-l-avviso/",
    ]


def test_sport_record_dalla_proroga():
    sez = {
        "percorso": "/it/bandi-e-avvisi/oratori-prova/",
        "titolo": "Avviso oratori prova",
        "notizie": [
            {
                "titolo": "Prorogati i termini",
                "testo": "Le candidature potranno essere trasmesse fino al 30 ottobre 2026.",
            },
            {
                "titolo": "Pubblicato l'avviso",
                "testo": "Le domande si presentano dal 16 luglio 2026 ed entro il 16 ottobre 2026.",
            },
        ],
    }
    r = sport.record(sez)
    assert r is not None
    assert (r.data_apertura, r.data_chiusura) == (date(2026, 7, 16), date(2026, 10, 30))
    assert r.link_ufficiale == "https://www.sport.governo.it/it/bandi-e-avvisi/oratori-prova/"
    assert r.requisiti.tipologie_soggetto is None  # i destinatari li valuta l'abbinamento
    sez["notizie"] = [{"titolo": "FAQ", "testo": "Risposte alle domande più frequenti."}]
    assert sport.record(sez) is None
