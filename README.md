# 🌿 BioGuardia Catalunya · Xarxa Intel·ligent de Monitoratge de Biodiversitat

[![Streamlit App](https://streamlit.io)](https://streamlit.app)
![Python](https://shields.io)
![AI Architecture](https://shields.io)
![Standard](https://shields.io)

**BioGuardia Catalunya** és una plataforma de codi obert basada en **Intel·ligència Artificial Multimodal** i **Ciència de Dades Ambientals** per a l'automatització del seguiment de fauna salvatge, detecció primerenca d'espècies invasores i anàlisi d'impacte climàtic i antròpic a Catalunya.

---

## 🎯 Objectius i Valor Diferencial
Els programes tradicionals de fototrampeig i bioacústica generen grans volums d'arxius que requereixen centenars d'hores de revisió manual. **BioGuardia Catalunya** resol aquest coll d'ampolla integrant en un sol flux:

1. **Processament Multimodal Unificat (Imatge + So + OCR):** Identifica espècies tant visualment (òptica diürna, infraroig nocturn, imatge tèrmica) com acústicament (cants d'ocells, amfibis, bioacústica), separant automàticament múltiples espècies simultànies en una mateixa escena i filtrant el soroll ambiental (vent, pluja).
2. **Mode Dual (🌐 Online Núvol vs. 📴 Offline / Edge):** Permet operar tant amb models fundacionals multimodals al núvol (*Gemini 3.5*) com en zones forestals remotes sense cobertura mitjançant una xarxa neuronal convolucional local (**MobileNetV3-Small**).
3. **Etologia, Demografia i Sanitat Animal:** Extreu automàticament l'acció (*etograma*), l'estructura social (*solitari, parella, femella amb cries*), la classe d'edat i l'estat sanitari (*detecció de lesions, coixesa o sarna*).
4. **Privacitat per Disseny (RGPD):** Detecta i difumina automàticament rostres i siluetes humanes mitjançant visió per computador (*OpenCV*) abans d'emmagatzemar o visualitzar cap fotograma.
5. **Estandardització Científica (UTC, GBIF i Darwin Core):** Normalitza totes les marques horàries a **Temps Universal Coordinat (UTC)**, vincula els tàxons amb el **GBIF Backbone** i exporta directament en format **Darwin Core** compatible amb el *Banc de Dades de Biodiversitat de Catalunya (BDBC)*.

---

## 🏗️ Arquitectura del Sistema

```text
[ ENTRADA: Vídeo (.mp4/.mov), Àudio (.wav/.mp3/.flac), Tèrmica, Telemetria ]
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ 1. PREPROCESSAMENT I PRIVACITAT (FFmpeg + OpenCV + EXIF)                │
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
│ • Meteorologia i Qualitat de l'Aire: Open-Meteo Archive (Tª, P, H,      │
│   vent, boira/visibilitat, radiació solar, PM2.5, NO₂, índex de pol·len)│
│ • Astronomia: Alçada solar i fase lunar (PyEphem)                       │
│ • Entorn Territorial: OpenStreetMap Overpass (carreteres, rius, urbà)   │
│ • Biodiversitat i Fenologia: iNaturalist & GBIF (autòctona, invasora,   │
│   domèstica, estat UICN i alertes de migradores fora de temporada)      │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                                     ▼
[ PERSISTÈNCIA I ANÀLISI: Google Sheets + CSV/XLSX + Darwin Core + ML ]
```

---

## 📊 Mòduls d'Anàlisi Ecològica i Machine Learning

* **Índexs de Biodiversitat:** Càlcul automàtic de l'**Índex de diversitat de Shannon (\(H'\))**, l'**Índex d'Abundància Relativa (RAI)**, la **taxa de reproducció (% cries)** i el seguiment d'espècies noves o desaparegudes entre períodes.
* **Pressió Antròpica i Calendari:** Avaluació de l'activitat de fauna segons el dia de la setmana (*entre setmana vs. cap de setmana*), coincidència amb presència humana i dates d'esdeveniments locals (*curses, diades*).
* **Validació Experta (*Human-in-the-loop*):** Taula interactiva editable perquè investigadors i agents rurals puguin validar, corregir o descartar cites abans de l'exportació oficial.
* **Benchmarking ML (Rúbrica Experimental):** Comparativa quantitativa entre el model *Baseline* (CNN local) i el *Transformer* multimodal, acompanyada de models predictius d'activitat segons variables bioclimàtiques.

---

## 🚀 Instal·lació i Desplegament Local

1. **Clona el repositori:**
   ```bash
   git clone https://github.com
   cd bioguardia-catalunya
   ```

2. **Instal·la les dependències:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configura les credencials (`.streamlit/secrets.toml`):**
   ```toml
   GEMINI_API_KEY = "la-teva-clau-api-gemini"
   GOOGLE_SHEET_URL = "https://google.com..."

   [gcp_service_account]
   # Credencials JSON del compte de servei de Google Cloud
   ```

4. **Executa l'aplicació:**
   ```bash
   streamlit run app.py
   ```

---

## 📁 Estructura del Projecte

```text
bioguardia-catalunya/
├── app.py                      # Interfície web principal (Streamlit + HTML/CSS + PyDeck)
├── core/
│   └── connectors.py           # Pipeline IA, FFmpeg, OpenCV RGPD, APIs (GBIF, iNat, Open-Meteo, OSM)
├── notebooks/
│   └── avaluacio_models.ipynb  # Experimentació ML: Baseline vs. Multimodal, Cross-Validation i mètriques
├── data/
│   └── registre_global/        # Emmagatzematge local CSV i conjunt de validació anotat
├── requirements.txt            # Dependències del projecte
└── README.md                   # Documentació tècnica i científica
```

---

## ⚖️ Llicència i Ús Científic
Desenvolupat com a Projecte Final de Machine Learning amb vocació de transferència tecnològica per a la gestió del medi natural, parcs naturals i centres de recerca ecològica de Catalunya.
