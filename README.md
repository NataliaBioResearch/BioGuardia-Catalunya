# 🌿 BioGuardia Catalunya: Xarxa Intel·ligent de Biodiversitat

**BioGuardia Catalunya** és una aplicació web desenvolupada amb Python i Streamlit per al monitoratge automatitzat de fauna mitjançant càmeres de fototrampeig, gravacions d'àudio i vídeo. El sistema combina visió i audició artificial multimodal amb bases de dades ecològiques, meteorològiques i astronòmiques en temps real.

---

## ✨ Funcionalitats principals

* **Anàlisi Multimodal (Vídeo, Àudio i Imatge):** Identifica espècies de fauna tant per trets morfològics visuals com per la pista d'àudio (cants d'ocells, vocalitzacions i moviment) mitjançant **Google Gemini (`gemini-3.5-flash-lite`)**.
* **Segmentació Automàtica de Seqüències:** Processa vídeos llargs o concatenats (dividint-los automàticament amb `ffmpeg` sense perdre resolució) i separa cada tall d'escena o nova aparició d'animals en registres independents.
* **Lectura OCR de Metadades (sense invenció de dades):** Escaneja qualsevol zona de la pantalla i el nom del fitxer per extreure **data**, **hora** i **ubicació** (coordenades GPS o topònims) impreses per la càmera de fototrampeig. Si un vídeo no conté aquestes metadades, el sistema respecta l'absència de dades (`N/D`) i classifica la franja lumínica observable (*Dia*, *Nit (infrarojos)* o *Crepuscle*).
* **Geolocalització i Enriquiment Ecològic Automàtic:**
  * **Biodiversitat i Fenologia (iNaturalist):** Comprova si l'espècie és autòctona, una nova cita local o si presenta una anomalia migratòria segons l'època de l'any.
  * **Detecció d'Espècies Invasores:** Alerta automàticament davant espècies exòtiques invasores catalogades a Catalunya (com *Vespa velutina*, *Procyon lotor* o *Trachemys scripta*).
  * **Meteorologia Històrica (Open-Meteo):** Creua la data, hora i ubicació exactes de la gravació amb la temperatura, humitat relativa i precipitació registrades.
  * **Astronomia (`ephem`):** Calcula l'alçada solar i el percentatge d'il·luminació lunar en el moment exacte de la captura.
* **Persistència i Visualització:** Emmagatzema els registres de manera sincronitzada a **Google Sheets** (o en CSV local com a còpia de seguretat) i genera mapes interactius (`PyDeck`) i gràfiques d'activitat.

---

## 🛠️ Estructura del projecte

```text
├── app.py                  # Interfície principal en Streamlit, mapes i panell d'anàlisi
├── core/
│   └── connectors.py       # Connexions amb Gemini API, FFmpeg, Open-Meteo, iNaturalist i Google Sheets
├── data/
│   └── registre_global/    # Emmagatzematge local en CSV de seguretat
└── requirements.txt        # Dependències del projecte
```

---

## ⚙️ Configuració i Execució

### 1. Instal·lació de dependències
```bash
pip install -r requirements.txt
```

### 2. Configuració de Secrets (`.streamlit/secrets.toml`)
Per executar l'aplicació a Streamlit Cloud o en local, configura la teva clau gratuïta de Google AI Studio (i opcionalment les credencials de Google Sheets):

```toml
GEMINI_API_KEY = "la_teva_clau_de_google_ai_studio"
GOOGLE_SHEET_URL = "https://google.com..."

[gcp_service_account]
type = "service_account"
project_id = "..."
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "..."
client_id = "..."
auth_uri = "https://google.com"
token_uri = "https://googleapis.com"
```

### 3. Arrencar l'aplicació
```bash
streamlit run app.py
```
