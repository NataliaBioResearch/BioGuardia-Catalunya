---
marp: true
theme: default
paginate: true
size: 16:9
style: |
  section {
    font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
    background-color: #f8fafc;
    color: #1e293b;
    padding: 40px 55px;
  }
  section.lead {
    background: linear-gradient(135deg, #064e3b 0%, #0f766e 100%);
    color: #ffffff;
    justify-content: center;
  }
  section.lead h1 {
    color: #ffffff;
    font-size: 2.4em;
    border-bottom: none;
    margin-bottom: 10px;
  }
  section.lead p {
    color: #d1fae5;
    font-size: 1.2em;
  }
  h1 {
    color: #064e3b;
    border-bottom: 3px solid #0d9488;
    padding-bottom: 8px;
    font-size: 1.65em;
    margin-top: 0;
  }
  h2 {
    color: #0f766e;
    font-size: 1.15em;
    margin-bottom: 8px;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.78em;
    margin-top: 12px;
  }
  th {
    background-color: #064e3b;
    color: white;
    padding: 8px 10px;
    text-align: left;
  }
  td {
    border: 1px solid #cbd5e1;
    padding: 7px 10px;
  }
  tr:nth-child(even) {
    background-color: #f1f5f9;
  }
  .cols {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 28px;
    align-items: start;
  }
  .card {
    background: white;
    border-left: 4px solid #0d9488;
    padding: 14px 18px;
    border-radius: 8px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.06);
    font-size: 0.85em;
  }
  img {
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    max-height: 360px;
    object-fit: contain;
  }
---

<!-- _class: lead -->

# 🌿 BioGuardia Catalunya
## Xarxa Intel·ligent de Monitoratge de Biodiversitat i Alerta Primerenca

**Projecte Final de Machine Learning**  
Autor/a: [El teu nom i cognoms] · Desembre 2026  
`https://github.com`

---

# 1. El Problema, les Dades i la Privacitat (RGPD)

<div class="cols">
<div class="card">

## 🔴 Colls d'Ampolla Tradicionals
* **Fragmentació:** Models separats per imatge, so i transcripció manual de metadades (OCR).
* **Soroll ambiental:** Fins al 80% dels clips són falsos positius (vent, pluja, fulles).
* **Manca de context:** Cites aïllades sense meteorologia, entorn ni temps universal (UTC).

</div>
<div class="card">

## 🟢 Solució i Preprocessament
* **Dades reals:** Serralada de Marina (dia RGB, nit infrarojos IR, àudio i soroll).
* **Segmentació (`FFmpeg`):** Clips de 25s a 2 FPS preservant resolució per a OCR + conversió a **UTC**.
* **Privacitat (`OpenCV`):** Detecció i difuminat automàtic de persones (*Gaussian Blur*).

</div>
</div>

---

# 2. Arquitectura Dual: Edge CNN vs. Transformer

<div class="cols">
<div>

## 📴 Mode Offline / Edge (*Baseline*)
* **Model:** CNN local (`MobileNetV3-Small`) + anàlisi HSV (dia/nit).
* **Avantatge:** Zero dependència de xarxa i baix consum (~0,15 s/fotograma).

## 🌐 Mode Online (Model Principal)
* **Model:** **Transformer Multimodal** (*Gemini 3.5*).
* **Capacitats:** Vídeo + àudio + OCR simultanis en JSON estructurat.

</div>
<div class="card">

## 🌍 Enriquiment Contextual (UTC)
* **Clima i Boira:** Open-Meteo Archive (Tª, P, H, vent, visibilitat WMO).
* **Astronomia:** Alçada solar i fase lunar (*PyEphem*).
* **Territori:** OpenStreetMap Overpass (carreteres, rius, nuclis urbans).
* **Taxonomia:** **GBIF Backbone** + **iNaturalist** (invasores, UICN i fenologia).

</div>
</div>

---

# 3. Resultats Experimentals i Validació Creuada

| Model / Arquitectura | Accuracy | F1-Score (Weighted) | F1-Score (Macro) | Latència |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline 1: Dummy (Majoritari)** | 16,7% | 0,048 | 0,032 | < 0,01 s |
| **Baseline 2: CNN Edge (MobileNetV3)** | 41,7% | 0,417 | 0,389 | ~0,15 s |
| **Principal: Transformer Multimodal** | **91,7%** | **0,917** | **0,889** | ~2,80 s |

<div class="cols">
<div class="card">

## 📈 Salt de Rendiment (+50 pts)
* Identificació acústica pura (*Merla* fora de pla).
* Filtratge efectiu de clips de vent/pluja.
* Comprensió de fauna nocturna en IR.

</div>
<div class="card">

## 🎯 Predicció Bioclimàtica (5-Fold CV)
* **Random Forest** i **MLP** assoleixen **F₁ > 0,88** segons hora UTC, temperatura i humitat.

</div>
</div>

---

# 4. Aplicació Desplegada i Valor Institucional

<div class="cols">
<div>

## 🏛️ Transferència (Generalitat / CSIC / BETA)
* **Alertes desplegables:** Invasores, sanitat animal (lesions/sarna) i fauna protegida (UICN).
* **Indicadors ecològics:** Índex de **Shannon ($H'$)**, **taxa de reproducció (% cries)** i risc d'atropellament (OSM).
* **Interoperabilitat:** Validació experta (*Human-in-the-loop*) i exportació **Darwin Core (GBIF)**.

</div>
<div>

![Deteccions multimodals](img/captura_app_deteccions.png)

</div>
</div>

---

# 5. Anàlisi Crítica d'Errors i Full de Ruta

<div class="cols">
<div class="card">

## 🔍 Anàlisi d'Errors (*Error Analysis*)
* **Baseline CNN:** Confon la *geneta* nocturna (blanc i negre) amb un gat domèstic i intercanvia mustèlids (*fagina* vs. *mostela*).
* **Transformer Multimodal:** Únic error en **desplaçament nocturn molt ràpid (*motion blur*)** on un teixó desenfocat es classifica com a fagina.
* **Limitació:** Rang audible estàndard (48 kHz) en ultrasons de ratpenats.

</div>
<div class="card">

## 🚀 Pròxims Passos
1. **Cascada Edge → Núvol:** Filtrar el 80% de clips buits en local abans d'enviar a l'API.
2. **Bioacústica ultrasònica:** Suport natiu per a espectrogrames expandits en temps (quiròpters).
3. **Estàndard Camtrap DP:** Exportació completa del paquet europeu de càmeres trampa.

</div>
</div>
