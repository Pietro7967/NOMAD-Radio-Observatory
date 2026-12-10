# NOMAD Radio Observatory

Un progetto amatoriale e aperto di radiotelescopio per osservare la **riga a 21 cm dell’idrogeno neutro (H I)**, intorno a 1420,4058 MHz. La prima configurazione combina un’antenna elicoidale assiale, un front-end Nooelec SAWbird+ H1 e un ricevitore RTL-SDR, con una pipeline Python aperta e monografie tecniche in [italiano](docs/NOMAD_Radio_Observatory_Monografia_Rev1_IT.pdf) e [inglese](docs/NOMAD_Radio_Observatory_Monograph_Rev1_EN.pdf).

> [!IMPORTANT]
> **Il sistema non è ancora stato caratterizzato né utilizzato per una rivelazione astronomica.** L’hardware è assemblato, ma non sono state pubblicate misure VNA, misure del rumore del ricevitore o osservazioni. I valori prestazionali sono calcoli, ipotesi o stime empiriche, non risultati misurati. Vedi lo [stato del progetto](docs/status.md).

## Obiettivi e contenuti

NOMAD è sviluppato pubblicamente e accoglie osservazioni tecniche su antenna, catena di ricezione, calibrazione e analisi. Le [domande aperte](docs/open-questions.md) raccolgono le richieste di revisione.

| Percorso | Contenuto |
|---|---|
| [`docs/`](docs/) | [Monografie](docs/README.md), stato, domande aperte e convenzioni dei dati |
| [`software/`](software/) | Pacchetto Python/CLI `nomad-hi` e GUI desktop opzionale per Linux |
| [`hardware/`](hardware/) | Distinta dei componenti e calcolatore dell’elica basato sulle formule di Kraus |
| [`templates/`](templates/) | Modelli CSV per log osservativi e misure VNA |
| [`.github/`](.github/) | CI e modelli per le segnalazioni |

## Prima configurazione hardware

Il percorso del segnale attuale è:

**Elica assiale a 20 spire** (filo di rame Ø3 mm, diametro medio 67,18 mm, passo 52,77 mm, riflettore 250 × 250 mm) → piastrina triangolare di rame (2 × 5 cm) → connettore SMA da pannello → cavo da 15 cm → Nooelec SAWbird+ H1 → cavo da 1 m → Nooelec NESDR SMArt v5 → portatile Kubuntu.

I valori dell’antenna sono **stime di progetto, non misure**. Le stime basate sulle formule di Kraus includono un HPBW di circa 23,3° e una direttività di circa 18,7 dBi. La [distinta dei componenti](hardware/BILL_OF_MATERIALS.md) documenta l’assemblaggio e le verifiche ancora da fare.

## Avvio rapido del software

È richiesto Python 3.9 o successivo. Dalla directory principale del repository:

```bash
cd software
python -m pip install -e ".[astro,dev]"
python -m pytest
cd examples
bash quickstart.sh
```

La demo usa solo registrazioni sintetiche: non richiede telescopio né ricevitore SDR. Crea file intermedi e un grafico in `software/examples/`, dove i file generati sono ignorati da Git. Lo script richiede Bash (disponibile su Linux, macOS, WSL e Git Bash); installa il pacchetto nello stesso ambiente Python usato da Bash (con WSL, installalo dentro WSL).

Per i dettagli sul pacchetto, i comandi e il formato dei dati, consulta la [guida software](software/README.md), il [formato dei dati](docs/data_format.md) e la [roadmap dell’architettura software](docs/software-architecture.md).

### Applicazione desktop opzionale per Linux

L’applicazione desktop offre acquisizione RTL-SDR, visualizzazione dello spettro in tempo reale, apertura di file `.cu8` / CSV e un indice SQLite locale delle sessioni concluse. Su Debian o Ubuntu, installa la libreria SDR di sistema, poi installa e avvia la GUI:

```bash
sudo apt install rtl-sdr librtlsdr0
cd software
python -m pip install -e ".[gui]"
nomad-observatory
```

Senza SDR, l’applicazione può aprire registrazioni esistenti. Le acquisizioni live vengono conservate come `.cu8` grezzo con metadati JSON; la potenza mostrata non è calibrata e il driver sincrono attuale non fornisce un conteggio affidabile dei campioni persi. L’indice SQLite registra file e metadati; waterfall, spettri calibrati, prodotti FITS e fitting H I restano pianificati. Vedi le [note di integrazione delle monografie](docs/README.md).

## Sostieni NOMAD

Se desideri sostenere il progetto radioastronomico aperto, visita la [campagna GoFundMe di NOMAD](https://gofund.me/8a8d8307a). Il contributo è volontario ed è gestito da GoFundMe; prima di donare, consulta i dettagli della campagna e le condizioni della piattaforma.

## Contributi e revisioni

Non è necessario scrivere codice per contribuire:

1. Esamina una delle [domande aperte](docs/open-questions.md), indicando fonti o riferimenti.
2. Segnala un problema software usando il [modello per bug](.github/ISSUE_TEMPLATE/bug_report.md).
3. Proponi una correzione con il [modello per revisione tecnica](.github/ISSUE_TEMPLATE/expert_review.md).
4. Condividi risultati con il [modello per misurazioni](.github/ISSUE_TEMPLATE/measurement_report.md) e i modelli CSV.

Consulta [CONTRIBUTING.md](CONTRIBUTING.md) per sviluppo e gestione dei dati. Distingui sempre i valori **misurati**, **calcolati** e **ipotizzati**.

## Citazione e licenze

I metadati per la citazione sono in [`CITATION.cff`](CITATION.cff). Il codice è distribuito con licenza [MIT](LICENSE); le monografie e la documentazione con licenza [CC BY 4.0](docs/LICENSE.md).

English: [English README](README.md).
