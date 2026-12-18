---
marp: true
theme: default
paginate: true
backgroundColor: #f8fafc
color: #1e293b
style: |
  section {
    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    padding: 40px 55px;
  }
  h1 {
    color: #064e3b;
    font-size: 2.1em;
    border-bottom: 3px solid #0d9488;
    padding-bottom: 10px;
  }
  h2 {
    color: #0f766e;
    font-size: 1.5em;
  }
  table {
    font-size: 0.85em;
    width: 100%;
  }
  th {
    background-color: #064e3b;
    color: white;
  }
  .highlight-box {
    background-color: #ecfdf5;
    border-left: 5px solid #0d9488;
    padding: 15px 20px;
    border-radius: 8px;
    margin-top: 15px;
  }
  .columns {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 25px;
    align-items: center;
  }
---

<!-- _backgroundColor: #064e3b -->
<!-- _color: #ffffff -->

# 🌿 BioGuardia Catalunya
## Xarxa Intel·ligent de Monitoratge Multimodal de Biodiversitat

**Projecte Final de Machine Learning i Xarxes Neuronals**
*Detecció automatitzada (Visió + Bioacústica), enriquiment ambiental UTC i anàlisi predictiva*

---

# 1. El Problema i les Dades

* **Repte real:** Les càmeres de trampeig i sensors acústics generen milers de clips amb un **~80% de falsos positius** (vent, fulles, pluja) i dades aïllades sense context climàtic.
* **Objectiu:** Automatitzar la identificació multimodal d'espècies, detectar alertes sanitàries/invasores i estandarditzar les cites (**Darwin Core / GBIF**).
* **Fonts de dades i biaixos coneguts:**
  * *Ground Truth* de camp (Serralada de Marina): clips multimodals anotats (vídeo + àudio + IR).
  * Xarxa col·laborativa (GBIF + iNaturalist Catalunya) i reanàlisi climàtica (Open-Meteo / CAMS).
  * **Biaixos identificats:** Fort desequilibri de classes (*class imbalance*) entre espècies comunes i rares, i menor resolució en visió nocturna infraroja (IR).

---

# 2. Arquitectura Híbrida i Metodologia

<div class="columns">
<div>

* **1. Baseline Offline (Edge):**
  * **MobileNetV3-Small** (CNN local).
  * Filtra clips buits sense connexió (~0,15 s/frame).
* **2. Model Principal Multimodal:**
  * **Transformer Multimodal** (vídeo + àudio + OCR + anonimització RGPD).
* **3. Model Tabular Bioclimàtic:**
  * **Xarxa Neuronal MLP `(64, 32)`** vs. *Random Forest* i *Logistic Regression*.
  * Validació **5-Fold CV** amb escalat dins de cada *pipeline* (**zero *data leakage***).

</div>
<div>

![width:480px](img/captura_app_deteccions.png)

</div>
</div>

---

# 3. Mètriques: Per què no només Accuracy?

* **Desequilibri de classes (*Class Imbalance*):** En ecosistemes reals, el 70% de captures pertanyen a 3–4 espècies abundants. Un model pot tenir alta *Accuracy* ignorant espècies protegides o invasores.
* **Mètriques seleccionades:**
  * **F1-Score Macro (Principal):** Pondera per igual totes les espècies independentment de la seva freqüència.
  * **Precisió / Recall i ROC-AUC:** Controlen falses alarmes vs. deteccions perdudes en alertes crítiques.
  * **V de Cramér ($V \in [0, 1]$):** Mesura automàticament el pes explicatiu de cada metadada ambiental (temperatura, pols sahariana, pol·len, festius) sobre la distribució d'espècies.

---

# 4. Resultats Experimentals

<div class="columns">
<div>

| Model / Enfocament | Accuracy | F1-Macro |
| :--- | :---: | :---: |
| **Baseline CNN (MobileNetV3)** | 41,7 % | 0,362 |
| **Logistic Regression (Tabular)** | 78,9 % | 0,771 |
| **Xarxa Neuronal MLP (5-Fold)** | 86,7 % | 0,854 |
| **Transformer Multimodal** | **91,7 %** | **0,889** |

<div class="highlight-box">
<b>Clau del salt (+50% Accuracy):</b> La fusió simultània d'àudio i imatge identifica espècies ocultes (rapinyaires nocturns i ocells forestals) on la CNN visual falla.
</div>

</div>
<div>

![width:470px](img/captura_notebook_metrics.png)

</div>
</div>

---

# 5. Anàlisi Crítica d'Errors i Limitacions

* **Què ha funcionat bé:**
  * Eliminació de falsos positius ambientals i lectura OCR flexible de data/hora/estació.
  * Correlació automàtica amb pols sahariana (`dust`), pol·len, altitud i pressió humana (festius/trànsit aeri).
* **Cas de fallada analitzat (`seq_10_nit_borros`):**
  * Únic error del model multimodal: confusió entre **Teixó** (*Meles meles*) i **Fagina** (*Martes foina*) en vídeo nocturn IR en blanc i negre amb fort desenfocament per moviment (*motion blur*).
* **Limitació de maquinari:**
  * Els micròfons estàndard (44,1–48 kHz) tallen el senyal >24 kHz, limitant l'anàlisi fina d'ultrasons de ratpenats (>35 kHz) sense sensors dedicats.

---

# 6. Aplicació Desplegada i Selecció per Pes Estadístic

<div class="columns">
<div>

![width:480px](img/captura_app_bioclima.png)

</div>
<div>

![width:480px](img/captura_app_avaluacio.png)

</div>
</div>

* **De genèric a detall:** Panell d'anàlisi amb detecció automàtica de patrons estacionals i **multifiltre acolorit segons el pes estadístic (V de Cramér)** de cada metadada.
* **Interoperabilitat científica:** Exportació directa a **Darwin Core (GBIF)** i **Camtrap DP** amb emmascarament de coordenades per a espècies amenaçades (UICN).

---

# 7. Conclusions i Vies de Millora

* **Conclusió principal:** Combinar xarxes neuronals multimodals amb enriquiment ambiental automatitzat transforma dades brutes de camp en alertes ecològiques reproduïbles i accionables.
* **Pròxims passos (Vies de millora):**
  1. **Destil·lació i Fine-Tuning Local (LoRA):** Entrenar un model lleuger quantitzat (INT8) amb les cites validades per assolir >80% d'*Accuracy* 100% *offline* i reduir la dependència d'APIs al núvol.
  2. **Robustesa nocturna:** Afegir *data augmentation* sintètic amb *motion blur* i escala de grisos IR per diferenciar mustèlids nocturns.
  3. **Alertes en temps real (LoRaWAN / MQTT):** Connexió directa amb gestors forestals davant espècies invasores o brots sanitaris.
