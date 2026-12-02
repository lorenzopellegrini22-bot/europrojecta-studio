# Fonti dei ministeri per gli enti locali

Verifica del 02/12/2026, chiesta dal committente: molti consulenti hanno come clienti comuni e
province, e per gli enti le fonti esistenti non avevano bandi su edilizia scolastica, strade,
dissesto, sicurezza (vedi il collaudo dei temi del 02/12/2026).

## Riepilogo

| Portale | Stato | Motivo |
|---|---|---|
| Ministero dell'Interno – Finanza locale (`dait.interno.gov.it/finanza-locale/notizie`) | **Attiva** (`ministero_interno`) | Annuncia le domande di contributo riservate agli enti locali |
| Dipartimento per lo Sport (`www.sport.governo.it/it/bandi-e-avvisi/`) | **Attiva** (`dipartimento_sport`) | Sport e periferie, oratori, impianti, avvisi per enti e associazioni |
| Italia Domani (PNRR) | Esclusa | Risponde 403 (protezione Akamai) a un programma, anche per robots.txt: non si aggira |
| Ministero dell'Ambiente (`mase.gov.it`) | Esclusa | robots.txt bloccato da Akamai (403): le regole non si possono verificare |
| PA digitale 2026 | Esclusa | L'elenco degli avvisi arriva da `/api/`, vietata dal robots.txt; avvisi PNRR ormai chiusi |
| Regione Lazio (`regione.lazio.it`, `bandiavvisi.regione.lazio.it`) | Esclusa | «Avvisi e bandi» contiene gare, aste e concorsi del personale; la piattaforma è per presentare domande. I bandi regionali per enti arrivano già da Lazio Europa |
| Ministero dell'Istruzione (`mim.gov.it`) | Esclusa | Gli «avvisi» del sito sono note su scioperi e incarichi; i fondi per l'edilizia scolastica ai comuni passano dai decreti e dalla Finanza locale |
| Ministero delle Infrastrutture (`mit.gov.it`) | Esclusa | Il feed RSS ha solo notizie istituzionali, senza un elenco di avvisi |
| Protezione Civile | Esclusa | Pubblica solo bandi di gara |
| Affari regionali | Esclusa | Pubblica riparti di fondi alle Regioni, non domande dei comuni |

## Termini delle domande (`app/sources/ministeri/scadenze.py`)
Nessuno dei due siti ha date strutturate. Il termine si legge nel testo e conta solo se:
- è preceduto da «entro», «fino al», «scadenza» o «termine»;
- la frase parla di domande, candidature, istanze o richieste;
- la frase non parla di fasi successive (selezione, graduatoria, rendicontazione,
  erogazione, lavori…).

Se ci sono più termini (per esempio una proroga), vale il più lontano. «A partire dal …» è la
data di apertura. Le abbreviazioni («n. 229», «art. 1», «D. Lgs.») non chiudono la frase.
L'estrazione con l'AI (fase 3) può poi correggere le date sul testo completo.

## Ministero dell'Interno – Finanza locale
- **robots.txt**: vieta solo cartelle tecniche (`/core/`, `/admin/`, ricerca), non le notizie.
- **Elenco**: `/finanza-locale/notizie?page=N`, 20 comunicati per pagina con data e sommario.
  Si leggono le prime 4 pagine, circa cinque mesi.
- **Filtro**: si apre solo il comunicato il cui sommario parla di contributi o finanziamenti.
  Pagamenti, rendicontazioni, rimborsi e quantificazioni di somme già assegnate si saltano.
- **Bando**: il comunicato diventa un bando solo se il testo ha un termine per le domande. Tipologia «Ente
  Pubblico», territorio nazionale. I comunicati già scaduti restano con la loro data, così il
  runner li chiude.
- **Prova del 02/12/2026**: 80 comunicati, 22 aperti, un solo bando: la richiesta di
  contributo per la progettazione, annualità 2027 (dal 1/12/2026 al 15/1/2027). Gli altri
  erano riparti, pagamenti o certificazioni.

## Dipartimento per lo Sport
- **robots.txt**: `Allow: /`.
- **Elenco**: la pagina «Bandi e avvisi» ha una sezione per ogni misura. Dentro ogni sezione
  le notizie sono in ordine dalla più recente: si leggono le prime 3, saltando FAQ,
  graduatorie ed elenchi dei beneficiari.
- **Bando**: una sezione con un termine per le domande. I destinatari cambiano da misura a
  misura e non si fissano: l'abbinamento li legge dal testo. Gli avvisi per associazioni o
  enti di promozione sportiva non arrivano quindi ai comuni.
- **Prova del 02/12/2026**: 10 misure con un termine, tutte già chiuse (es. avviso oratori,
  prorogato al 30/10/2026).

## Regole comuni
- Una richiesta al secondo per dominio, con un user agent che dichiara chi siamo.
- `vuoto_ammesso`: zero domande aperte è normale per settimane, quindi la raccolta non si
  ferma come errore se non trova bandi.
- Le informazioni sono pubbliche e non hanno una licenza di riuso. Si usano internamente, con
  il link alla pagina ufficiale.
