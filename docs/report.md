# BioGuardia Catalunya: Plataforma Multimodal d'Intel·ligència Artificial i Integració de Dades per al Bioseguiment Aplicat

**Projecte Final de Machine Learning**  
**Autora:** Natàlia Ràfols  
**Data:** Desembre 2026  
**Repositori GitHub:** `https://github.com`  
**Aplicació Desplegada:** `https://streamlit.app`  

---

## Resum Executiu (Abstract)

> El seguiment de fauna salvatge mitjançant càmeres de fototrampeig, gravadores bioacústiques i sensors tèrmics genera volums massius d'arxius que requereixen centenars d'hores de revisió manual i sovint queden aïllats del seu context ambiental. En aquest treball es presenta **BioGuardia Catalunya**, una plataforma integral basada en **xarxes neuronals multimodals (*Transformers*)** i **visió per computador *Edge* (CNN)** que automatitza completament la interpretació d'arxius audiovisuals i agilitza el treball analític sobre les dades registrades.
>
> El seu valor diferencial rau en la **interrelació autònoma de dades externes** (meteorologia històrica, qualitat de l'aire, astronomia, entorn territorial OpenStreetMap i catàlegs taxonòmics GBIF/iNaturalist), l'estandardització a **Temps Universal Coordinat (UTC)** i la **privacitat per disseny (RGPD)**. A partir d'aquesta fusió de fonts, el sistema genera alertes intel·ligents sobre espècies invasores, migradores fora de temporada, absències absolutes o noves aparicions, estat sanitari i pressió humana, oferint un entorn col·laboratiu amb filtres modulables d'alta plasticitat i exportació directa a estàndards científics internacionals (**Darwin Core** i **Camtrap DP**).

---

## 1. Definició del Problema i Dades

### 1.1 Context i Objectiu del Projecte

Les administracions ambientals, els gestors d'espais naturals protegits i els centres de recerca ecològica necessiten eines àgils per interpretar grans volums de registres de camp i convertir-los en coneixement accionable per a la gestió del territori. Els fluxos de treball tradicionals presenten quatre limitacions estructurals:

1. **Fragmentació de models:** Calen eines separades per a fotografies (*Wildlife Insights*), bioacústica (*BirdNET*, Kahl et al., 2021) i transcripció manual de les metadades impreses a la pantalla de la càmera.
2. **Alt volum de falsos positius:** El vent, la pluja o el moviment de la vegetació disparen els sensors i generen fins a un 70–80% de clips buits (Wearn & Glover-Kapfer, 2019).
3. **Aïllament de les dades:** Les deteccions no es creuen automàticament amb la meteorologia real del moment de la captura, la fase lunar ni la proximitat a infraestructures (carreteres o nuclis urbans).
4. **Rigidesa en l'explotació:** Manca d'eines que permetin compartir registres en xarxa entre diferents estacions o observadors amb filtres modulables per detectar canvis de comunitat (noves cites, absències o fenologia alterada).

### 1.2 Origen i Característiques de les Dades

El sistema integra i interrelaciona cinc fonts de dades complementàries ancorades en espai i temps (**UTC**):

* **Captures de camp multi-sensor:** Seqüències de vídeo i àudio enregistrades a la **Serralada de Marina** (41.483° N, 2.266° E), ampliades amb suport natiu per a imatge tèrmica, **detectors d'ultrasons de quiròpters (`freq_khz`)**, **hidròfons de cetacis**, **lectors de telemetria / PIT-RFID**, **ADN ambiental (eDNA)** i **rastres indirectes**.
* **Dades meteorològiques, atmosfèriques i astronòmiques (UTC):** Registres horaris d'**Open-Meteo Archive** (temperatura, humitat relativa, precipitació, vent, pressió atmosfèrica, visibilitat, codis WMO de boira, humitat del sòl i radiació solar), **Open-Meteo Air Quality** ($\text{PM}_{2.5}$, $\text{PM}_{10}$, $\text{NO}_2$ i EAQI) i efemèrides astronòmiques calculades amb **PyEphem**.
* **Cartografia, altitud, teledetecció satèl·lit i espai aeri:** Consultes espacials a **Copernicus DEM** (altitud), **OpenStreetMap Overpass API** (hàbitat, cultius, carreteres, rius, zona costanera/marina, aeròdroms i parcs eòlics), **teledetecció satèl·lit d'alta resolució (400×400 m)** per detectar incendis, segues o obres coetànies, i **OpenSky Network** (trànsit aeri a baixa alçada).
* **Catàlegs de biodiversitat i normativa:** Consultes dinàmiques a **GBIF Backbone** (`gbif_key`) i **iNaturalist API** per verificar l'estatus d'espècie autòctona, exòtica/invasora o amenaçada (UICN) vinculat a la data de registre, així com el calendari de vedes de caça i pesca i fenologia migratòria.
* **Literatura científica oberta:** Connexió amb **OpenAlex API** per recuperar articles científics i tesis doctorals recents associats a brots sanitaris, plagues o espècies d'interès.

### 1.3 Preprocessament, Privacitat i Biaixos

* **Segmentació adaptativa (`FFmpeg`):** Els vídeos llargs es divideixen en fragments de 25 segons a 2 FPS (`libx264`, CRF 22) preservant la resolució original per garantir la lectura OCR de data, hora i estació, i mantenint la pista d'àudio (`AAC`).
* **Privacitat per disseny (RGPD):** Mitjançant classificadors en cascada d'**OpenCV** (*Haar Cascades* facials i de cos sencer) i detecció semàntica, qualsevol persona detectada és difuminada (*Gaussian Blur*) abans de desar o mostrar el fotograma.
* **Estandardització temporal (UTC):** Les marques horàries locals (`Europe/Madrid`) es transformen a **UTC** (`zoneinfo`) per evitar salts d'hora en els canvis estacionals i complir l'estàndard **Darwin Core** (Wieczorek et al., 2012).
* **Biaixos identificats:** Les mostres de fototrampeig presenten un fort desequilibri de classes entre espècies abundants (senglar, tudó) i carnívors nocturns esquius (geneta, fagina, teixó), així com desenfocament per moviment (*motion blur*) en preses nocturnes ràpides.

---

## 2. Metodologia i Arquitectura del Sistema

### 2.1 Justificació de l'Arquitectura Híbrida (Edge, Cascada i Núvol)

Per donar resposta tant a estacions connectades com a zones remotes sense cobertura o campanyes amb gran volum d'arxius, el sistema implementa tres modes seleccionables:

1. **Model Principal — Transformer Multimodal (`gemini-3.5-flash-lite` amb *fallback* a `gemini-3.5-flash`):** Processa de manera unificada vídeo, espectre d'àudio/ultrasons, text incrustat (*OCR zero-shot*) i imatge satèl·lit del terreny, retornant un **JSON estricte**. Extreu simultàniament espècies visuals i acústiques, freqüència pic (`freq_khz`), signatures vocals o codis `PIT-RFID` (`individu_id`), etograma, trets morfològics/tròfics, **estat sanitari** i **benestar animal**, així com agents externs pertorbadors (drons, aeronaus, maquinària o detonacions).
2. **Mode Offline / Edge i Baseline — CNN Convolucional (`MobileNetV3-Small`, Howard et al., 2019):** Executa localment en PyTorch una xarxa neuronal lleugera sobre el fotograma central, combinada amb anàlisi HSV (dia/crepuscle/nit IR) sense connexió a internet.
3. **Mode Híbrid en Cascada (`Edge → Núvol`):** Utilitza `MobileNetV3-Small` com a prefiltre local ultraràpid (~0,15 s) per descartar fotogrames estàtics sense activitat abans d'invocar el model multimodal, reduint la latència i el consum de recursos.

### 2.2 Disseny Experimental, Baselines i Mètriques d'Avaluació

Per avaluar objectivament el rendiment sobre un conjunt de validació anotat manualment (*Ground Truth* de 12 seqüències representatives de dia, nit IR, bioacústica i soroll ambiental), s'han establert:

* **Baseline 1 (Regla base):** `DummyClassifier` (predicció de la classe majoritària).
* **Baseline 2 (Visió *Edge* clàssica):** `MobileNetV3-Small` avaluada sobre imatge estàtica (sense pista d'àudio ni context temporal), seguint l'enfocament estàndard de classificació de fototrampeig (Norouzzadeh et al., 2018).
* **Mètriques seleccionades:**
  * **Accuracy:** Proporció global de seqüències classificades correctament.
  * **F1-Score (Weighted i Macro):** Mètrica principal de decisió, indispensable en ecologia de camp pel fort desequilibri de classes entre espècies freqüents i rares.
  * **Validació Creuada (*Stratified 5-Fold Cross-Validation*):** Aplicada als models tabulars predictius (*Regressió Logística*, *MLPClassifier* i *Random Forest*) sobre variables bioclimàtiques (`hora_utc`, `temp_c`, `humitat_%`).

---

## 3. Execució Tècnica i Resultats

### 3.1 Plataforma Interactiva i Valor Aplicat per al Bioseguiment

L'aplicació s'ha desenvolupat de forma modular (`app.py` i `core/connectors.py`), s'ha desplegat a **Streamlit Cloud** i incorpora una interfície optimitzada amb **sub-pestanyes analítiques**, **4 perfils de columnes visibles** i **validació massiva**:

* **Mapes de calor de risc i alertes epidemiològiques:** Superposa una capa de calor (*Heatmap*) sobre el mapa satèl·lit per localitzar focus crítics (invasores, patologies, baix benestar i pressió viària/ambiental), dispara **alertes epidemiològiques o de plaga** (<15 dies) vinculades a **OpenAlex**, calcula correlacions multivariants ($r$) i formula hipòtesis ecològiques.
* **Gestió de privacitat i protecció de dades sensibles:** Permet treballar amb estudis en mode **🔒 Privat** o **🌐 Compartit** fila per fila, anonimitza persones mitjançant visió per computador (*OpenCV* RGPD) i aplica **enmascarament espacial (~1 km)** en exportar cites d'espècies amenaçades (UICN) o confidencials.
* **Indicadors ecològics i estàndards FAIR:** Càlcul automàtic de l'**Índex de diversitat de Shannon (H')**, **Índex d'Abundància Relativa (RAI per 100 dies actius)**, **taxa de reproducció (% cries)**, historial de recaptures per **`individu_id`** i exportació directa a **CSV, Excel, Darwin Core (GBIF), Camtrap DP** (Bubnicki et al., 2024) i **Dossier Científic**.

### 3.2 Resultats Experimentals: Baselines vs. Transformer Multimodal

Els resultats obtinguts al Jupyter Notebook d'avaluació (`notebooks/avaluacio_models.ipynb`) sobre el conjunt de validació són els següents:

| Model / Arquitectura | Accuracy (%) | Precision (Weighted) | Recall (Weighted) | F1-Score (Weighted) | F1-Score (Macro) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline 1: Dummy (Classe Majoritària)** | 16,7% | 0,028 | 0,167 | 0,048 | 0,032 |
| **Baseline 2: CNN Edge (MobileNetV3)** | 41,7% | 0,417 | 0,417 | 0,417 | 0,389 |
| **Model Principal: Transformer Multimodal** | **91,7%** | **0,917** | **0,917** | **0,917** | **0,889** |

L'increment de **+50,0 punts percentuals d'Accuracy** respecte a la CNN clàssica s'explica per tres factors: (1) la capacitat de reconèixer espècies únicament pel cant (*Merla*), (2) l'eliminació correcta de seqüències de soroll ambiental i (3) la comprensió de la morfologia i el moviment en visió nocturna infraroja.

![Figura 2. Avaluació experimental: comparativa d'Accuracy i matrius de confusió](docs/img/captura_notebook_metrics.png)

### 3.3 Validació Creuada del Model Predictiu Bioclimàtic

En l'avaluació mitjançant *Stratified 5-Fold Cross-Validation* per predir l'activitat de fauna segons variables ambientals (`hora_utc`, `temp_c`, `humitat_%`), el **Random Forest** i la **Xarxa Neuronal (MLP)** assoleixen un F1-score mitjà superior a **0,88** (enfront del 0,33 del *baseline* de freqüència), confirmant la forta especialització circadiana i tèrmica de la comunitat mediterrània estudiada.

![Figura 3. Anàlisi bioclimàtica, estructura d'edats i evolució poblacional](docs/img/captura_app_bioclima.png)

---

## 4. Anàlisi Crítica, Limitacions i Evolució Tècnica

### 4.1 Anàlisi d'Errors i Casos Límits

L'anàlisi detallada de les matrius de confusió revela patrons d'error diferenciats segons l'arquitectura:

* **Errors del Baseline CNN:** Confon sistemàticament la **geneta** (*Genetta genetta*) en blanc i negre nocturn amb un **gat domèstic** (*tabby cat*), i intercanvia mustèlids similars (**fagina** vs. **mostela**) en no disposar de referència d'escala ni de moviment temporal.
* **Errors del Transformer Multimodal:** L'únic error registrat en el conjunt de validació es produeix en captures nocturnes en infrarojos amb **desplaçament molt ràpid (*motion blur*)**, on un teixó desenfocat s'ha classificat com a fagina.
* **Reptes en bioacústica ultrasònica:** En gravacions estàndard (44,1/48 kHz), els ultrasons d'ecolocalització dels quiròpters (>25 kHz) queden fora de l'espectre audible convencional; la seva identificació requereix espectrogrames d'alta freqüència o arxius processats per expansió de temps (*Time Expansion 10x*).

### 4.2 Limitacions del Sistema i Línies de Millora Implementades

1. **Escalabilitat i latència en campanyes massives:** Mentre que el model *Edge CNN* processa un fotograma en ~0,15 segons, el model multimodal requereix ~2,8 segons per fragment de 25 segons. Per optimitzar el consum en grans volums de dades, s'incorpora un **mode híbrid en cascada (Edge → Núvol)** que filtra localment els fotogrames sense fauna abans d'invocar l'API multimodal.
2. **Actualització dinàmica d'estatus normatiu:** Com que els catàlegs d'espècies invasores i els graus de protecció evolucionen amb el temps, el sistema consulta en línia els registres taxonòmics de **GBIF** i **iNaturalist** associats a la data de captura per detectar canvis d'estatus introduït o d'amenaça sense dependre únicament de llistes estàtiques.
3. **Interoperabilitat amb estàndards europeus de fototrampeig:** A més de **Darwin Core**, el sistema integra l'exportació al format **Camtrap DP** (*Camera Trap Data Package*, Bubnicki et al., 2024), facilitant l'intercanvi directe de dades amb xarxes europees de monitoratge.

---

## 5. Referències Bibliogràfiques

* **Bubnicki, J. W., Norton, B., Baskauf, S. J., et al. (2024).** Camtrap DP: An open standard for the FAIR exchange and archiving of camera trap data. *Remote Sensing in Ecology and Conservation*.
* **Howard, A., Sandler, M., Chu, G., et al. (2019).** Searching for MobileNetV3. *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)*.
* **Kahl, S., Wood, C. M., Eibl, M., & Klinck, H. (2021).** BirdNET: A deep learning solution for avian diversity monitoring. *Ecological Informatics*.
* **Norouzzadeh, M. S., Nguyen, A., Kosmala, M., et al. (2018).** Automatically identifying, counting, and describing wild animals in camera-trap images with deep learning. *Proceedings of the National Academy of Sciences (PNAS)*.
* **Wearn, O. R., & Glover-Kapfer, P. (2019).** Snap happy: Camera traps are an effective sampling tool when compared with alternative methods. *Royal Society Open Science*.
* **Wieczorek, J., Bloom, D., Guralnick, R., et al. (2012).** Darwin Core: An evolving community-developed biodiversity data standard. *PLoS ONE*.
