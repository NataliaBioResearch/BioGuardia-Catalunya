# 🌿 BioGuardia Catalunya · Xarxa Intel·ligent de Biodiversitat

<p align="left">
  <a href="https://streamlit.app">
    <img src="https://shields.io/badge/Streamlit_App-Activa-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit App">
  </a>
  <img src="https://shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://shields.io/badge/AI-Multimodal_%2B_Edge_CNN-0D9488?style=for-the-badge" alt="AI Architecture">
  <img src="https://shields.io/badge/Standard-Darwin_Core_%7C_Camtrap_DP-16A34A?style=for-the-badge" alt="Standard">
</p>

---

## 🎯 Capacitats Principals i Valor Diferencial

1. **Processament Multi-Sensor Integral:** Analitza vídeo i imatge òptica/IR, imatge tèrmica, bioacústica d'aus, **ultrasons de ratpenats (`freq_khz`)**, **hidròfons de cetacis**, **telemetria/PIT-RFID**, **ADN ambiental (eDNA)** i **rastres indirectes**, separant espècies simultànies i filtrant el soroll ambiental.
2. **Arquitectura Triple (🌐 Online, ⚡ Cascada Edge → Núvol i 📴 Offline):** Permet operar amb models fundacionals multimodals al núvol (*Gemini 3.5*), en zones remotes sense cobertura amb **MobileNetV3-Small** local, o en **mode cascada** prefiltrant fotogrames buits abans d'invocar l'API.
3. **Etologia, Benestar Animal i Seguiment Individual:** Extreu l'acció (*etograma*), l'estructura social, la classe d'edat, l'identificador individual (`individu_id` per marques físiques, codis `PIT-RFID` o **signatures vocals**), l'estat sanitari, el **benestar animal** i trets morfològics/tròfics.
4. **Enriquiment Ambiental, Satèl·lit i Pressions Antròpiques:** Creua cada cita en temps universal (**UTC**) amb meteorologia horària (*Open-Meteo*), altitud (*Copernicus DEM*), hàbitat/cultius (*OpenStreetMap*), **teledetecció satèl·lit del terreny (400×400 m)**, **qualitat de l'aire (PM2.5, PM10, NO2)**, **trànsit aeri i drons (*OpenSky*)**, i calendari de vedes de caça i pesca.
5. **Mapes de Calor de Risc i Literatura Científica Automatitzada:** Projecta **hotspots de risc territorial (Heatmap)**, dispara **alertes epidemiològiques o de plaga** (<15 dies), formula **hipòtesis ecològiques** a partir de correlacions significatives i recupera articles i tesis recents via **OpenAlex API**.
6. **Privacitat RGPD, Control d'Estudis Confidencials i Estàndards FAIR:** Difumina persones automàticament (*OpenCV*), gestiona registres en mode **🔒 Privat** o **🌐 Compartit**, enmascara coordenades sensibles (~1 km) i exporta a **CSV, Excel, Darwin Core (GBIF), Camtrap DP** i **Dossier Científic**.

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
                 ┌───────────────────┴────────────────────┐
                 ▼                                        ▼
┌──────────────────────────────────┐     ┌─────────────────────────────────┐
│ 2A. MODE ONLINE (Multimodal)     │     │ 2B. MODE OFFLINE / EDGE (Local) │
│ • Transformer (Gemini 3.5)       │     │ • CNN MobileNetV3-Small         │
│ • Segmentació d'escenes + OCR    │     │ • Anàlisi HSV (Dia/Nit IR)      │
│ • Etologia, sanitat i anti-soroll│     │ • Zero dependència de xarxa     │
└─────────────────┬────────────────┘     └────────────────┬────────────────┘
                 └───────────────────┬────────────────────┘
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

* **Índexs de Biodiversitat i Fenologia:** Càlcul de Shannon (H') amb registres de tàxons identificats i del percentatge de cites marcades com a cria o immadur. També mostra registres datats per 100 dies de calendari; aquest valor exploratori no corregeix l'esforç de mostreig i no és un RAI per dies-càmera ni una taxa de natalitat.
* **Anàlisi per període:** Els registres sense data queden exclosos dels intervals temporals per defecte; es poden incloure explícitament amb el filtre corresponent.
* **Mapes de Calor de Risc i Literatura Científica:** Capa de calor (*Heatmap*) sobre mapa satèl·lit per a punts crítics, detecció d'emergències sanitàries o plagues (<15 dies) vinculada a **OpenAlex**, correlacions multivariants i hipòtesis automàtiques.
* **Anàlisi Bioclimàtica i Pressió Antròpica:** Corbes d'activitat segons temperatura, pressió atmosfèrica, qualitat de l'aire, boira/pluja, trànsit aeri/drons, vedes de caça/pesca i esdeveniments locals.
* **Validació Experta (*Human-in-the-loop*) i Estàndards FAIR:** Taula editable amb **4 perfils de vista**, validació massiva, gestió **Privat vs. Compartit**, enmascarament espacial (~1 km) i exportació a **Darwin Core (GBIF)** i **Camtrap DP**.

### Criteri per a les dades importades

Les cites importades d'iNaturalist i GBIF conserven la seva procedència, però no s'interpreten com a deteccions fetes o validades per BioGuardia. Conducta, nombre d'individus, sexe/edat, salut, benestar i fenologia queden com a no documentats si la font no els proporciona; l'estat ecològic o UICN no s'assumeix a partir de l'absència d'una alerta. Les hores només es converteixen a UTC quan la marca d'origen inclou una zona horària; sense hora fiable, no s'atribueix meteorologia horària.

---

## 📁 Estructura del Repositori

```text
BioGuardia-Catalunya/
├── app.py                        # Interfície web principal (Càmera/Mapa Heatmap, Tendències i Benchmark ML)
├── core/
│   └── connectors.py             # Pipeline IA, FFmpeg, OpenCV RGPD, Satèl·lit i APIs (GBIF, iNat, Open-Meteo, OSM, OpenSky, OpenAlex)
├── notebooks/
│   └── avaluacio_models.ipynb    # Experimentació ML: Baselines vs. Multimodal, Cross-Validation i matrius
├── docs/
│   ├── report.md                 # Documentació científica i tècnica (font Markdown)
│   ├── slides.md                 # Presentació executiva (font Marp Markdown)
│   ├── estil_pdf.css             # Full d'estils institucional per a la generació del PDF
│   ├── report.pdf                # Report final compilat automàticament
│   ├── slides.pdf                # Diapositives compilades automàticament
│   └── img/                      # Captures de pantalla i gràfiques d'avaluació
├── .github/workflows/
│   ├── generar_pdf.yml           # Automatització CI/CD Report (Markdown + CSS -> PDF)
│   └── generar_slides.yml        # Automatització CI/CD Slides (Marp -> PDF)
├── data/
│   └── registre_global/          # Base de dades local CSV estandarditzada en UTC
├── requirements.txt              # Dependències del projecte
└── README.md                     # Guia general del projecte
```

