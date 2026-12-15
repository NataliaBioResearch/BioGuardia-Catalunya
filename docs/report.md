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

El sistema integra i interrelaciona quatre fonts de dades complementàries:

* **Captures de camp multi-sensor:** Seqüències de vídeo i àudio enregistrades a la **Serralada de Marina** (41.483° N, 2.266° E), incloent-hi preses diürnes en color (RGB), nocturnes en infrarojos (IR), clips amb múltiples escenes concatenades, seqüències de soroll ambiental, pistes bioacústiques d'aus i registres ultrasònics/tèrmics.
* **Dades meteorològiques i astronòmiques (UTC):** Registres horaris històrics i de previsió d'**Open-Meteo Archive** (temperatura, humitat relativa, precipitació, vent, pressió atmosfèrica, visibilitat i codis WMO de boira) i efemèrides astronòmiques calculades amb **PyEphem** (alçada solar i il·luminació lunar).
* **Catàlegs de biodiversitat i actualització normativa:** Consultes dinàmiques a **GBIF Backbone** (`gbif_key`) i **iNaturalist API** per verificar l'estatus d'espècie autòctona, exòtica/invasora o amenaçada (UICN) vinculat a la data de registre, així com histogrames fenològics mensuals per detectar migradores fora de temporada.
* **Cartografia territorial:** Consultes espacials a **OpenStreetMap Overpass API** (radi de 250–300 m) per avaluar el risc d'atropellament per proximitat a carreteres, corredors fluvials o interfície urbana.

### 1.3 Preprocessament, Privacitat i Biaixos

* **Segmentació adaptativa (`FFmpeg`):** Els vídeos llargs es divideixen en fragments de 25 segons a 2 FPS (`libx264`, CRF 22) preservant la resolució original per garantir la lectura OCR de data, hora i estació, i mantenint la pista d'àudio (`AAC`).
* **Privacitat per disseny (RGPD):** Mitjançant classificadors en cascada d'**OpenCV** (*Haar Cascades* facials i de cos sencer) i detecció semàntica, qualsevol persona detectada és difuminada (*Gaussian Blur*) abans de desar o mostrar el fotograma.
* **Estandardització temporal (UTC):** Les marques horàries locals (`Europe/Madrid`) es transformen a **UTC** (`zoneinfo`) per evitar salts d'hora en els canvis estacionals i complir l'estàndard **Darwin Core** (Wieczorek et al., 2012).
* **Biaixos identificats:** Les mostres de fototrampeig presenten un fort desequilibri de classes entre espècies abundants (senglar, tudó) i carnívors nocturns esquius (geneta, fagina, teixó), així com desenfocament per moviment (*motion blur*) en preses nocturnes ràpides.
