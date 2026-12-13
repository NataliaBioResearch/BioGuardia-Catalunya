# 🌿 BioGuardia Catalunya: Xarxa Intel·ligent de Biodiversitat

**BioGuardia Catalunya** és una aplicació web desenvolupada en Python i Streamlit per al monitoratge automatitzat de la fauna i la flora del territori mitjançant intel·ligència artificial multimodal, geolocalització i encreuament de dades ambientals.

🔗 **Aplicació desplegada en directe:** [https://streamlit.app](https://streamlit.app)

---

## 🎯 Objectius i Funcionalitats Principals

* **Anàlisi Multimodal amb IA (Google Gemini):** Processa fotografies, gravacions acústiques i clips de vídeo de càmeres de fototrampeig (en alta definició i fragmentació automàtica) per identificar espècies i detectar múltiples escenes.
* **Geolocalització i Cartografia Interactiva:** Detecta la posició GPS de l'usuari (o permet definir estacions de seguiment com el *PEIN Massís de les Cadiretes*) i mostra sobre un mapa interactiu les cites properes registrades a **iNaturalist**.
* **Enriquiment Ecològic Automàtic:** Cada detecció es creua en temps real amb fonts externes per afegir context científic:
  * **Meteorologia horària:** Temperatura i humitat relativa (*Open-Meteo API*).
  * **Astronomia:** Càlcul de l'altura solar (dia, crepuscle, nit tancada) i fase d'il·luminació lunar (*PyEphem*).
  * **Fenologia i Estat Ecològic:** Comprovació d'estacionalitat històrica a Catalunya i detecció automàtica d'espècies exòtiques invasores.
* **Gestió de Dades i Visualització:** Emmagatzematge persistent en CSV o Google Sheets, gràfics d'activitat per espècie i franja lumínica, i exportació de les bases de dades enriquides.

---

## 📂 Estructura del Projecte

```text
BioGuardia-Catalunya/
├── app.py                  # Interfície principal de Streamlit i lògica de visualització
├── core/
│   └── connectors.py       # Connexions amb Gemini AI, iNaturalist, Open-Meteo, astronomia i Google Sheets
├── data/
│   └── registre_global/    # Carpeta de persistència local per als registres CSV
├── requirements.txt        # Dependències i llibreries de Python necessàries
└── README.md               # Documentació del projecte
```

---

## 💻 Instruccions d'Execució en Local

Per seguretat, aquest repositori no inclou les claus API privades. Si es vol executar l'aplicació en un ordinador local:

1. **Instal·la les dependències:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configura la clau API de Google Gemini:**
   Crea una carpeta `.streamlit` a l'arrel del projecte i afegeix-hi un fitxer `secrets.toml` amb la teva pròpia clau API:
   ```toml
   GEMINI_API_KEY = "LA_TEVA_CLAU_API_AQUI"
   ```
   *(Admet tant claus estàndard d'AI Studio `AIzaSy...` com claus de Vertex AI `AQ...`).*

3. **Inicia l'aplicació:**
   ```bash
   streamlit run app.py
   ```
