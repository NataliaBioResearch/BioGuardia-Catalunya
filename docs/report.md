# BioGuardia Catalunya: Plataforma Multimodal d'Intel·ligència Artificial i Integració de Dades per al Bioseguiment Aplicat

**Projecte Final de Machine Learning i Xarxes Neuronals**  
**Autora:** Natàlia Ràfols  
**Data:** Desembre 2026  
**Repositori GitHub:** `https://github.com/NataliaBioResearch/BioGuardia-Catalunya`  
**Aplicació Desplegada:** [BioGuardia Catalunya (Streamlit Cloud)](https://bioguardia-catalunya-v9ftrno7olgatgq3waucnv.streamlit.app/)  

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

## 3. Metodologia, Arquitectura i Justificació Tècnica

### 3.1. Justificació de l'Enfocament Multimodal i Baselines
* **Problema de l'enfocament unimodal tradicional:** Les xarxes convolucionals (CNN) clàssiques aplicades exclusivament a fotogrames aïllats pateixen altes taxes d'error davant camuflatge, visió nocturna infraroja (IR) o espècies identificables només pel cant o ultrasò.
* **Baseline establert (Mode Offline / Edge):** Xarxa convolucional lleugera **MobileNetV3-Small** preentrenada (ImageNet) executada en local. Serveix com a referència mínima de rendiment sense connectivitat i com a filtre previ (*Cascada Edge → Núvol*) per descartar clips buits moguts pel vent o la pluja.
* **Arquitectura Principal (Mode Online Multimodal):** Integració d'un **Transformer Multimodal (Gemini 3.5 Flash)** capaç de processar simultàniament seqüències de vídeo, espectrogrames/àudio natiu, lectura OCR de metadades incrustades i detecció anònima de presència humana (RGPD).
* **Model Predictiu Tabular (Bioclimatologia):** Comparativa entre un model lineal base (*Logistic Regression*), un conjunt d'arbres (*Random Forest*) i una xarxa neuronal multicapa (**MLP Classifier** amb capes ocultes `(64, 32)` i activació `ReLU`) per predir probabilitat d'activitat segons variables horàries i meteorològiques.

### 3.2. Estratègia de Validació i Prevenció de Data Leakage
* **Aïllament del conjunt de prova (Ground Truth):** Els 12 clips multimodals de camp (Serralada de Marina) es mantenen estrictament aïllats com a *test set* final per avaluar el rendiment real sense ajustos sobre aquestes mostres.
* **Validació Creuada Estratificada (5-Fold CV):** Per a la modelització bioclimàtica tabular, s'aplica *Stratified 5-Fold Cross-Validation* encapsulant l'escalat de variables (`StandardScaler`) dins de cada *pipeline* de validació per garantir **zero *data leakage*** entre entrenament i validació.
* **Normalització Espaciotemporal (UTC):** Totes les captures locals es converteixen de la zona horària local (`Europe/Madrid`) a temps universal coordinat (**UTC**) abans de creuar-les amb APIs externes (Open-Meteo, CAMS Air Quality, OpenStreetMap, GBIF i OpenAlex).

### 3.3. Justificació de Mètriques d'Avaluació
* **F1-Score Macro (Mètrica Principal):** Atès el fort desequilibri natural de classes (*class imbalance*) entre espècies molt freqüents (senglar, guineu) i espècies rares o amenaçades, l'*Accuracy* global pot emmascarar errors en les classes minoritàries. L'**F1-Macro** pondera per igual cada espècie.
* **Precisió, Recall i ROC-AUC:** Es reporten per avaluar el compromís entre falses alarmes i deteccions perdudes, especialment crític en espècies exòtiques invasores o alertes sanitàries.
* **Associació Estadística de Metadades (V de Cramér):** En l'exploració dinàmica de l'aplicació, el sistema calcula automàticament la **V de Cramér** ($V \in [0, 1]$) entre cada columna ambiental/antròpica (temperatura, pols sahariana, pol·len, usos del sòl, context festiu) i les espècies observades, prioritzant visualment les variables amb pes explicatiu significatiu ($V \ge 0,30$).

---

## 4. Resultats, Anàlisi Crítica i Conclusions

### 4.1. Resultats Experimentals Comparatius

| Arquitectura / Model | Modalitat | Accuracy | F1-Score Macro | Latència mitjana |
| :--- | :--- | :---: | :---: | :---: |
| **Baseline (MobileNetV3-Small)** | Visió (Fotograma) | 41,7 % | 0,362 | ~0,15 s / frame |
| **Transformer Multimodal (Gemini 3.5)** | Vídeo + Àudio + OCR | **91,7 %** | **0,889** | ~2,80 s / clip |
| **MLP Neural Network (5-Fold CV)** | Tabular Bioclimàtic | 86,7 % | 0,854 | <0,02 s / registre |

* **Impacte de la fusió multimodal:** La incorporació de l'àudio natiu i el context temporal permet classificar correctament espècies invisibles a la càmera (rapinyaires nocturns i ocells forestals) on el *baseline* visual falla sistemàticament.
* **Enriquiment ambiental automatitzat:** El creuament amb l'API atmosfèrica CAMS/Open-Meteo incorpora variables de partícules químiques ($\text{PM}_{2.5}, \text{PM}_{10}, \text{NO}_2$), intrusions de **pols sahariana** (`dust`) i concentració de **pol·len** mediterrani, permetent detectar anomalies d'activitat vinculades a episodis ambientals extrems.

### 4.2. Anàlisi Crítica d'Errors i Limitacions
* **Cas de fallada analitzat (`seq_10_nit_borros`):** L'únic error del model multimodal es produeix en una gravació nocturna amb il·luminació infraroja (IR) en blanc i negre i fort desenfocament per moviment (*motion blur*), on el sistema confon un teixó (*Meles meles*) amb una fagina (*Martes foina*) per la pèrdua de contrast facial.
* **Limitacions físiques dels sensors d'àudio:** Els micròfons estàndard de càmeres de trampeig (mostreig a 44,1–48 kHz) tallen el senyal per sobre de 22–24 kHz, limitant la identificació precisa de quiròpters que emeten ultrasons per sobre dels 35 kHz si no es disposa de detectors ultrasònics dedicats.
* **Dependència de connectivitat i cost d'inferència:** El mode multimodal principal requereix connexió al núvol i presenta una latència superior (~2,8 s), fet que es mitiga mitjançant el mode híbrid en cascada (*Edge → Núvol*).

### 4.3. Conclusions i Vies de Millora
* **Significat en context:** Un pipeline multimodal que combina visió, bioacústica i enriquiment ambiental automatitzat (estandarditzat en **Darwin Core / GBIF** i **Camtrap DP**) redueix dràsticament la revisió manual de falsos positius i transforma dades brutes de camp en indicadors ecològics accionables.
* **Pròxims passos (Vies de millora):**
  1. **Destil·lació i Fine-Tuning Local (LoRA):** Entrenar un model lleuger (p. ex. *MobileNetV4* o *EfficientNet* quantitzat en INT8) sobre les deteccions validades pel sistema per assolir >80 % d'*Accuracy* en mode 100 % *offline*.
  2. **Millora en visió nocturna:** Incorporar augmentació de dades sintètica amb *motion blur* i escala de grisos IR per reduir la confusió entre mustèlids nocturns.
  3. **Desplegament en temps real (MQTT / LoRaWAN):** Connectar la sortida del filtre *Edge* amb alertes immediates per a gestors del territori davant espècies invasores o brots sanitaris.


---

## 5. Referències Bibliogràfiques

* **Bubnicki, J. W., Norton, B., Baskauf, S. J., et al. (2024).** Camtrap DP: An open standard for the FAIR exchange and archiving of camera trap data. *Remote Sensing in Ecology and Conservation*.
* **Howard, A., Sandler, M., Chu, G., et al. (2019).** Searching for MobileNetV3. *Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV)*.
* **Kahl, S., Wood, C. M., Eibl, M., & Klinck, H. (2021).** BirdNET: A deep learning solution for avian diversity monitoring. *Ecological Informatics*.
* **Norouzzadeh, M. S., Nguyen, A., Kosmala, M., et al. (2018).** Automatically identifying, counting, and describing wild animals in camera-trap images with deep learning. *Proceedings of the National Academy of Sciences (PNAS)*.
* **Wearn, O. R., & Glover-Kapfer, P. (2019).** Snap happy: Camera traps are an effective sampling tool when compared with alternative methods. *Royal Society Open Science*.
* **Wieczorek, J., Bloom, D., Guralnick, R., et al. (2012).** Darwin Core: An evolving community-developed biodiversity data standard. *PLoS ONE*.
