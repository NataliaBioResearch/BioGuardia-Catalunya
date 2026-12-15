---
marp: true
theme: default
paginate: true
size: 16:9
style: |
  section {
    font-family: 'DejaVu Sans', 'Segoe UI', Roboto, Arial, sans-serif;
    background-color: #f8fafc;
    color: #1e293b;
    padding: 32px 46px;
    font-size: 22px;
  }
  section.lead {
    background: linear-gradient(135deg, #064e3b 0%, #0f766e 100%);
    color: #ffffff;
    justify-content: center;
  }
  section.lead h1 {
    color: #ffffff;
    font-size: 2.2em;
    border-bottom: none;
    margin-bottom: 8px;
  }
  section.lead h2 {
    color: #a7f3d0;
    font-size: 1.25em;
    font-weight: normal;
    margin-top: 0;
    margin-bottom: 24px;
  }
  section.lead p {
    color: #ecfdf5;
    font-size: 0.95em;
  }
  h1 {
    color: #064e3b;
    border-bottom: 3px solid #0d9488;
    padding-bottom: 5px;
    font-size: 1.45em;
    margin-top: 0;
    margin-bottom: 14px;
  }
  h2 {
    color: #0f766e;
    font-size: 1.02em;
    margin-top: 4px;
    margin-bottom: 6px;
  }
  ul, ol {
    margin-top: 4px;
    margin-bottom: 6px;
    padding-left: 20px;
  }
  li {
    margin-bottom: 5px;
    line-height: 1.32;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.72em;
    margin-top: 4px;
  }
  th {
    background-color: #064e3b;
    color: white;
    padding: 6px 8px;
    text-align: left;
  }
  td {
    border: 1px solid #cbd5e1;
    padding: 5px 8px;
  }
  tr:nth-child(even) { background-color: #f1f5f9; }
  .cols {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 22px;
    align-items: start;
  }
  .card {
    background: white;
    border-left: 4px solid #0d9488;
    padding: 11px 15px;
    border-radius: 8px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.06);
    font-size: 0.78em;
  }
  .cite {
    font-size: 0.60em;
    color: #64748b;
    margin-top: 10px;
  }
  img {
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    max-height: 330px;
    width: 100%;
    object-fit: contain;
  }
---

<!-- _class: lead -->

# 🌿 BioGuardia Catalunya
## Plataforma Multimodal d'IA i Integració de Dades per al Bioseguiment Aplicat

**Projecte Final de Machine Learning**  
**Autora:** Natàlia Ràfols · Desembre 2026  

---

# 1. El Problema, les Dades i la Privacitat (RGPD)

<div class="cols">
<div class="card">

## 🔴 Limitacions del Seguiment Tradicional
* **Fragmentació:** Models separats per imatge, bioacústica (*BirdNET*) i transcripció manual (OCR).
* **Falsos positius:** Fins al 70–80% dels clips són soroll ambiental (vent, pluja, vegetació).
* **Aïllament:** Registres sense meteorologia, cartografia ni temps universal (**UTC**).

</div>
<div class="card">

## 🟢 Solució i Preprocessament
* **Dades de camp:** Serralada de Marina (dia RGB, nit infrarojos IR, àudio i soroll).
* **Segmentació (`FFmpeg`):** Clips de 25s a 2 FPS preservant resolució OCR + conversió a **UTC**.
* **Privacitat (`OpenCV`):** Detecció i difuminat automàtic de persones (*Gaussian Blur* RGPD).

</div>
</div>

<div class="cite">
Referències: Wearn & Glover-Kapfer (2019), <i>Royal Society Open Science</i>; Kahl et al. (2021), <i>Ecological Informatics</i>; Wieczorek et al. (2012), <i>PLoS ONE</i> (Darwin Core).
</div>

---

# 2. Arquitectura Dual: Edge CNN vs. Transformer

<div class="cols">
<div class="card">

## 📴 Mode Offline / Edge (*Baseline*)
* **Model:** CNN local (`MobileNetV3-Small`) + anàlisi HSV (dia/crepuscle/nit).
* **Avantatge:** Zero dependència de xarxa i baixa latència (~0,15 s/fotograma).

## 🌐 Mode Online (Model Principal)
* **Model:** **Transformer Multimodal** (*Gemini 3.5*).
* **Capacitats:** Vídeo + àudio + OCR simultanis en JSON estructurat.

</div>
<div class="card">

## 🌍 Interrelació de Fonts Externes (UTC)
* **Clima i Boira:** Open-Meteo Archive (Tª, P, H, vent, visibilitat WMO).
* **Astronomia:** Alçada solar i fase lunar (*PyEphem*).
* **Territori:** OpenStreetMap Overpass (carreteres, rius, nuclis urbans).
* **Taxonomia i Normativa:** **GBIF Backbone** + **iNaturalist** (actualització dinàmica d'invasores, UICN i fenologia).

</div>
</div>

<div class="cite">
Referències: Howard et al. (2019), <i>ICCV</i> (MobileNetV3); Norouzzadeh et al. (2018), <i>PNAS</i>.
</div>

---

# 3. Resultats Experimentals i Validació Creuada

<div class="cols">
<div>

| Model / Arquitectura | Accuracy | F1 (Weighted) | F1 (Macro) |
| :--- | :---: | :---: | :---: |
| **Baseline 1: Dummy** | 16,7% | 0,048 | 0,032 |
| **Baseline 2: CNN Edge** | 41,7% | 0,417 | 0,389 |
| **Transformer Multimodal** | **91,7%** | **0,917** | **0,889** |

<div class="card" style="margin-top: 10px;">

## 🎯 Predicció Bioclimàtica (5-Fold CV)
* **Random Forest** i **MLP** assoleixen **F1 > 0,88** segons hora UTC, temperatura i humitat.
* Salt de **+50 punts** per identificació acústica pura (*Merla*) i filtratge de soroll.

</div>
</div>
<div>

![Avaluació experimental](img/captura_notebook_metrics.png)

</div>
</div>

---

# 4. Plataforma Interactiva i Valor Aplicat

<div class="cols">
<div class="card">

## 🏛️ Gestió Ambiental i Recerca
* **Alertes desplegables:** Espècies invasores, migradores fora de temporada, anomalies físiques o patologies visibles i fauna protegida (UICN).
* **Indicadors ecològics:** Índex de **Shannon (H')**, **taxa de reproducció (% cries)**, noves aparicions/absències i risc viari (OSM).
* **Col·laboració i Estàndards:** Xarxa multi-usuari, filtres modulables i exportació **Darwin Core (GBIF)** / **Camtrap DP**.

</div>
<div>

![Deteccions multimodals](img/captura_app_deteccions.png)

</div>
</div>

<div class="cite">
Referència: Bubnicki et al. (2024), <i>Remote Sensing in Ecology and Conservation</i> (Camtrap DP).
</div>

---

# 5. Anàlisi Crítica d'Errors i Evolució Tècnica

<div class="cols">
<div class="card">

## 🔍 Anàlisi d'Errors (*Error Analysis*)
* **Baseline CNN:** Confon la *geneta* nocturna (blanc i negre) amb un gat domèstic i intercanvia mustèlids (*fagina* vs. *mostela*).
* **Transformer Multimodal:** Únic error en **desplaçament nocturn molt ràpid (*motion blur*)** on un teixó desenfocat es classifica com a fagina.
* **Bioacústica:** Ultrasons de ratpenats (>25 kHz) requereixen espectrogrames expandits en temps (*Time Expansion 10x*).

</div>
<div class="card">

## 🚀 Evolució Tècnica i Transferència
1. **Cascada Edge → Núvol:** Filtrar localment els fotogrames buits abans d'enviar a l'API multimodal.
2. **Actualització normativa dinàmica:** Verificació d'estatus invasor i protecció vinculada a la data de registre (GBIF/iNaturalist).
3. **Estàndards FAIR:** Interoperabilitat completa amb **Darwin Core** i **Camtrap DP**.

</div>
</div>
