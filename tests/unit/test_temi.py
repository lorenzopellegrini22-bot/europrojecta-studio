"""Temi di interesse del cliente (edilizia scolastica, strade, digitale…)."""

from types import SimpleNamespace as N

from app.opportunita.abbinamento import PUNTEGGIO_MINIMO, valuta_bando, valuta_bando_con_motivo
from app.opportunita.temi import TEMI, per_tipo, temi_del_bando
from tests.unit.test_abbinamento_enti import _bando, _comune


def test_temi_riconosciuti_nei_titoli():
    casi = {
        "Contributi per la messa in sicurezza degli edifici scolastici e degli asili nido": {
            "edilizia_scolastica"
        },
        "Manutenzione straordinaria di strade e ponti provinciali": {"strade_mobilita"},
        "Interventi contro il dissesto idrogeologico": {"dissesto_idrogeologico"},
        "Efficientamento energetico e illuminazione pubblica": {"energia"},
        "Voucher digitalizzazione PMI": {"digitale_imprese"},
        "Fondo per l'acquisto di macchinari e beni strumentali": {"macchinari_industria"},
        "Deploying innovative wastewater management in European cities": {"acqua_rifiuti"},
    }
    for titolo, attesi in casi.items():
        trovati, _ = temi_del_bando(N(titolo=titolo, descrizione=""))
        assert attesi <= trovati, (titolo, trovati)
    # parole dentro altre parole non contano: «esportatrici» non è sport
    trovati, _ = temi_del_bando(N(titolo="Contributi alle imprese esportatrici", descrizione=""))
    assert "sport" not in trovati and "export" in trovati


def test_temi_per_tipo_di_cliente():
    enti = dict(per_tipo("ente_pubblico"))
    imprese = dict(per_tipo("impresa"))
    assert "edilizia_scolastica" in enti and "edilizia_scolastica" not in imprese
    assert "macchinari_industria" in imprese and "macchinari_industria" not in enti
    assert "energia" in enti and "energia" in imprese
    assert len(TEMI) >= 20


def test_solo_edilizia_scolastica():
    provincia = _comune("Viterbo", None)
    provincia.ragione_sociale = "Provincia di Viterbo"
    provincia.temi_interesse, provincia.solo_temi = ["edilizia_scolastica"], True
    scuole = _bando("Messa in sicurezza degli edifici scolastici delle province del Lazio")
    parcheggi = _bando("Contributi per la realizzazione di parcheggi urbani")
    es = valuta_bando(provincia, scuole)
    assert es.punteggio >= PUNTEGGIO_MINIMO
    assert "Tema di interesse: Edilizia scolastica e asili" in es.soddisfatti
    esito, motivo = valuta_bando_con_motivo(provincia, parcheggi)
    assert esito is None and "Non riguarda i temi scelti" in motivo
    # senza «solo questi temi» il bando resta, con meno punti
    provincia.solo_temi = False
    senza = valuta_bando(provincia, parcheggi)
    provincia.temi_interesse = None
    assert senza.punteggio == valuta_bando(provincia, parcheggi).punteggio - 10
