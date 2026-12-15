# 🌿 BioGuardia Catalunya · Xarxa Intel·ligent de Biodiversitat

[![Streamlit App](https://streamlit.io)](https://streamlit.app)
![Python](https://shields.io)
![AI Architecture](https://shields.io)
![Standard](https://shields.io)

**BioGuardia Catalunya** és una plataforma de codi obert desenvolupada per **Natàlia Ràfols**, basada en **Intel·ligència Artificial Multimodal** i **Ciència de Dades Ambientals**, per a l'automatització del seguiment de fauna terrestre i marina, la detecció primerenca d'espècies invasores i l'anàlisi d'impacte climàtic i antròpic.

---

## 🎯 Objectius i Valor Diferencial

1. **Processament Multi-Sensor Integral:** Analitza vídeo i imatge òptica/IR, imatge tèrmica, bioacústica d'aus, **ultrasons de ratpenats (`freq_khz`)**, **hidròfons de cetacis**, **telemetria/PIT-RFID**, **ADN ambiental (eDNA)** i **rastres indirectes**, separant espècies simultànies i filtrant el soroll ambiental.
2. **Arquitectura Triple (🌐 Online, ⚡ Cascada Edge → Núvol i 📴 Offline):** Permet operar amb models fundacionals multimodals al núvol (*Gemini 3.5*), en zones sense cobertura amb **MobileNetV3-Small** local, o en **mode cascada** prefiltrant fotogrames buits abans d'enviar-los al núvol.
3. **Etologia, Seguiment Individual i Sanitat:** Extreu l'acció (*etograma*), l'estructura social, la classe d'edat, l'identificador d'individu (`individu_id` per marques físiques, codis `PIT-RFID` o **signatures vocals**), l'esforç de mostreig (**RAI / 100 dies**) i anomalies físiques o patologies visibles.
4. **Privacitat RGPD i Control d'Estudis Confidencials:** Anonimitza persones automàticament (*OpenCV*), permet gestionar registres en mode **🔒 Privat** o **🌐 Compartit** fila per fila i arrodoneix coordenades (~1 km) per a espècies amenaçades (UICN).
5. **Interoperabilitat Científica (UTC, GBIF, Darwin Core i Camtrap DP):** Estandarditza totes les captures a **UTC**, vincula tàxons amb **GBIF Backbone (`gbif_key`)** i exporta en **CSV, Excel, Darwin Core, Camtrap DP** i **Dossier Científic**.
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
