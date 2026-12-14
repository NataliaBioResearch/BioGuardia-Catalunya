# 🌿 BioGuardia Catalunya · Xarxa Intel·ligent de Biodiversitat

[![Streamlit App](https://streamlit.io)](https://streamlit.app)
![Python](https://shields.io)
![AI Architecture](https://shields.io)
![Standard](https://shields.io)

**BioGuardia Catalunya** és una plataforma de codi obert basada en **Intel·ligència Artificial Multimodal** i **Ciència de Dades Ambientals** per a l'automatització del seguiment de fauna salvatge, detecció primerenca d'espècies invasores i anàlisi d'impacte climàtic i antròpic a Catalunya.

---

## 🎯 Objectius i Valor Diferencial
Els programes tradicionals de fototrampeig i bioacústica generen grans volums d'arxius que requereixen centenars d'hores de revisió manual. **BioGuardia Catalunya** resol aquest coll d'ampolla integrant en un sol flux:

1. **Processament Multimodal Multi-Sensor (Imatge + So + OCR):** Identifica espècies visualment (òptica diürna, infraroig nocturn, imatge tèrmica), acústicament (cants d'ocells, bioacústica) i per telemetria, separant automàticament múltiples espècies simultànies en una mateixa escena i filtrant el soroll ambiental (vent, pluja).
2. **Mode Dual (🌐 Online Núvol vs. 📴 Offline / Edge):** Permet operar tant amb models fundacionals multimodals al núvol (*Gemini 3.5*) com en zones forestals remotes sense cobertura mitjançant una xarxa neuronal convolucional local (**MobileNetV3-Small**).
3. **Etologia, Demografia i Sanitat Animal:** Extreu automàticament l'acció (*etograma*), l'estructura social (*solitari, parella, femella amb cries*), la classe d'edat, l'identificador d'individu (`Ind-01`) i l'estat sanitari (*lesions, coixesa o sarna*).
4. **Privacitat per Disseny (RGPD):** Detecta i difumina automàticament rostres i siluetes humanes mitjançant visió per computador (*OpenCV*) abans d'emmagatzemar o visualitzar cap fotograma.
5. **Estandardització Científica (UTC, GBIF i Darwin Core):** Normalitza totes les marques horàries a **Temps Universal Coordinat (UTC)**, vincula els tàxons amb el **GBIF Backbone (`gbif_key`)** i exporta en **CSV, Excel (.xlsx), Darwin Core (GBIF)** i **Dossier Científic HTML/PDF**.

---

## 🏗️ Arquitectura del Sistema

```text
[ ENTRADA: Vídeo (.mp4/.mov), Àudio (.wav/.mp3/.flac), Tèrmica, Telemetria ]
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. PREPROCESSAMENT I PRIVACITAT (FFmpeg + OpenCV)                       │
│ • Segmentació adaptativa (25s a 2 FPS) preservant resolució per a OCR   │
│ • Anonimització automàtica de persones (Gaussian Blur RGPD)             │
│ • Generació de miniatures JPEG i espectrogrames d'ona sonora            │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                 ┌───────────────────┴───────────────────┐
                 ▼                                       ▼
┌─────────────────────────────────┐     ┌─────────────────────────────────┐
│ 2A. MODE ONLINE (Multimodal)    │     │ 2B. MODE OFFLINE / EDGE (Local) │
│ • Transformer (Gemini 3.5)      │     │ • CNN MobileNetV3-Small         │
│ • Segmentació d'escenes + OCR   │     │ • Anàlisi HSV (Dia/Nit IR)      │
│ • Etologia, sanitat i anti-soroll│     │ • Zero dependència de xarxa     │
└────────────────┬────────────────┘     └────────────────┬────────────────┘
                 └───────────────────┬───────────────────┘
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 3. ENRIQUIMENT CONTEXTUAL, TERRITORIAL I BIOCLIMÀTIC (UTC)              │
│ • Meteorologia Històrica i Previsió: Open-Meteo Archive (Tª, P, H,      │
│   vent, visibilitat i detecció de boira segons codis WMO)               │
│ • Astronomia: Alçada solar i fase lunar (PyEphem)                       │
│ • Entorn Territorial: OpenStreetMap Overpass (carreteres, rius, urbà)   │
│ • Biodiversitat i Fenologia: GBIF Backbone & iNaturalist (autòctona,    │
│   invasora, domèstica, UICN i alertes de migradores fora de temporada)  │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
[ PERSISTÈNCIA I ANÀLISI: Google Sheets + CSV/XLSX + Darwin Core + Dossier ]
```

---

## 📊 Mòduls d'Anàlisi Ecològica i Machine Learning

* **Índexs de Biodiversitat i Fenologia:** Càlcul automàtic de l'**Índex de diversitat de Shannon (H')**, la **taxa de reproducció / naixements (% cries)**, el seguiment d'espècies noves o desaparegudes entre períodes i la separació d'espècies domèstiques vs. autòctones.
* **Anàlisi Bioclimàtica i Pressió Antròpica:** Corbes d'activitat segons temperatura, pressió atmosfèrica, boira/pluja, dia de la setmana (*entre setmana vs. cap de setmana*), presència humana i esdeveniments locals.
* **Xarxa Col·laborativa i Alertes Desplegables:** Fusió de registres externs (CSV/Excel d'altres estacions o observadors), alertes interactives clicables i simulador predictiu d'avistaments.
* **Validació Experta (*Human-in-the-loop*) i Benchmark ML:** Taula editable de revisió científica i pestanya d'avaluació experimental (*Baseline CNN vs. Transformer Multimodal*).

---

## 📁 Estructura del Repositori

```text
BioGuardia-Catalunya/
├── app.py                        # Interfície web principal (3 pestanyes: Càmera/Mapa, Tendències i Benchmark ML)
├── core/
│   └── connectors.py             # Pipeline IA, FFmpeg, OpenCV RGPD, APIs (GBIF, iNat, Open-Meteo, OSM)
├── notebooks/
│   └── avaluacio_models.ipynb    # Experimentació ML: Baselines vs. Multimodal, Cross-Validation i matrius
├── docs/
│   ├── report.md                 # Documentació científica i tècnica (font Markdown)
│   ├── estil_pdf.css             # Full d'estils institucional per a la generació del PDF
│   ├── report.pdf                # Report final compilat automàticament
│   └── img/                      # Captures de pantalla i gràfiques d'avaluació
├── .github/workflows/
│   └── generar_pdf.yml           # Automatització CI/CD (Markdown + CSS -> PDF)
├── data/
│   └── registre_global/          # Base de dades local CSV estandarditzada en UTC
├── requirements.txt              # Dependències del projecte
└── README.md                     # Guia general del projecte
```
