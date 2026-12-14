BioGuardia Catalunya: Sistema Multimodal d'Intel·ligència Artificial per al Monitoratge de Biodiversitat i Detecció d'Espècies Invasores

Projecte Final de Machine Learning
Autor/a: [El teu nom i cognoms]
Data: Desembre 2026
Repositori GitHub: https://github.com/NataliaBioResearch/BioGuardia-Catalunya
Aplicació Desplegada: https://bioguardia-catalunya-v9ftrno7olgatgq3waucnv.streamlit.app/

Resum Executiu (Abstract)

El monitoratge de fauna salvatge mitjançant càmeres de fototrampeig i gravadores bioacústiques genera volums massius d'arxius audiovisuals que requereixen centenars d'hores d'anàlisi manual. En aquest treball es presenta BioGuardia Catalunya, un sistema integral basat en xarxes neuronals multimodals (Transformers) i visió per computador Edge (CNN) capaç d'automatitzar la identificació taxonòmica (visual i acústica), el filtratge de soroll ambiental, l'extracció per OCR de metadades espaciotemporals i l'anàlisi etològica i sanitària de la fauna. El pipeline estandarditza les captures a Temps Universal Coordinat (UTC), anonimitza automàticament la presència humana (RGPD) i enriqueix cada cita amb dades meteorològiques històriques, astronòmiques, territorials (OpenStreetMap) i ecològiques (GBIF i iNaturalist). L'avaluació experimental sobre seqüències reals de la Serralada de Marina demostra que l'arquitectura multimodal assoleix un 91,7% d'Accuracy (F₁-score weighted = 0,917), superant àmpliament els models baseline de visió estàtica (MobileNetV3-Small, 41,7%) i de freqüència (16,7%).

1. Definició del Problema i Dades (Criteri 1 — 2,0 punts)


1.1 Context i Objectiu del Projecte

Les administracions ambientals (Generalitat de Catalunya) i els centres de recerca ecològica (CEAB-CSIC, Centre Tecnològic BETA, CREAF) necessiten eines àgils per monitorar la dinàmica poblacional de la fauna autòctona, detectar de forma primerenca espècies exòtiques invasores (com el visó americà o l'ós rentador) i avaluar l'impacte de l'activitat humana i el canvi climàtic.
Els sistemes tradicionals presenten tres colls d'ampolla principals:
1. Fragmentació de models: Calen eines separades per a fotografies (Wildlife Insights), àudio (BirdNET) i transcripció manual de les metadades impreses a la pantalla de la càmera.
2. Alt volum de falsos positius: El vent, la pluja o el moviment de la vegetació disparen les càmeres i generen milers de clips buits.
3. Manca de context bioclimàtic i territorial: Les deteccions no es creuen automàticament amb la meteorologia real del moment de la captura ni amb la proximitat a infraestructures (carreteres o zones urbanes).

1.2 Origen i Característiques de les Dades

Per entrenar, validar i avaluar el sistema s'han combinat tres fonts de dades:
• Conjunt de camp (Vídeos i àudios reals de fototrampeig): Gravacions obtingudes a la Serralada de Marina (Catalunya) (41.483° N, 2.266° E), incloent-hi seqüències diürnes en color (RGB), seqüències nocturnes en infrarojos (IR), clips amb múltiples talls d'escena concatenats, captures de soroll ambiental i pistes d'àudio amb vocalitzacions d'aus fora de pla.
• Dades ambientals i astronòmiques (APIs en temps real i històriques): Registres horaris d'Open-Meteo Archive (temperatura, humitat relativa, precipitació, velocitat del vent, pressió atmosfèrica, visibilitat i codis WMO de boira) i càlculs astronòmics amb PyEphem (alçada solar i fase lunar).
• Dades de biodiversitat i territori: Consultes a GBIF Backbone (identificadors taxonòmics oficials), iNaturalist API (estatus autòcton/introduït, estat de conservació UICN i histogrames fenològics mensuals) i OpenStreetMap Overpass API (proximitat a carreteres, rius i nuclis urbans).

1.3 Anàlisi Exploratòria, Preprocessament i Biaixos

• Segmentació i preservació de resolució (FFmpeg): Els vídeos llargs es divideixen en fragments de 25 segons a 2 FPS (libx264, CRF 22) mantenint la resolució original perquè el text sobreimprès (data, hora i estació) sigui llegible per OCR, i conservant la pista d'àudio (AAC).
• Privacitat per disseny (RGPD): Mitjançant classificadors en cascada d'OpenCV (Haar Cascades facials i de cos sencer) i detecció semàntica, qualsevol persona que passa davant la càmera és difuminada (Gaussian Blur) abans de desar o mostrar el fotograma.
• Estandardització temporal (UTC): Les marques horàries locals (Europe/Madrid) es converteixen a UTC (zoneinfo) per evitar salts d'hora en els canvis d'horari d'estiu/hivern i garantir la compatibilitat amb l'estàndard internacional Darwin Core.
• Biaixos identificats: Les dades de fototrampeig presenten un fort desequilibri de classes (predomini d'espècies abundants com el senglar o el tudó davant de carnívors nocturns esquius com la geneta o la fagina) i una degradació de la qualitat visual en preses nocturnes amb infrarojos i moviment ràpid.

2. Metodologia i Arquitectura (Criteri 2 — 3,0 punts)


2.1 Justificació de l'Arquitectura Dual

El sistema implementa una arquitectura híbrida amb dos modes d'operació seleccionables:
1. Model Principal — Transformer Multimodal (gemini-3.5-flash-lite amb fallback a gemini-3.5-flash): Justificat per la seva capacitat nativa de processar simultàniament seqüències de vídeo, espectres d'àudio i text incrustat (OCR zero-shot), retornant una estructura JSON estricta. Això elimina la necessitat d'entrenar tres xarxes neuronals independents i permet extreure variables complexes com l'etograma (acció), l'estructura social, l'edat i l'estat sanitari.
2. Mode Offline / Edge i Baseline — CNN Convolucional (MobileNetV3-Small): Per a zones forestals sense cobertura mòbil i com a punt de referència (baseline) metodològic, s'executa localment una xarxa convolucional preentrenada en PyTorch sobre el fotograma central, combinada amb una heurística d'espai de color HSV per distingir dia, crepuscle i nit infraroja.

2.2 Disseny del Baseline i Mètriques d'Avaluació

Per avaluar objectivament l'aportació del model principal sobre un conjunt de validació anotat manualment (Ground Truth de 12 seqüències representatives de dia, nit IR, àudio i soroll), s'han definit:
• Baseline 1 (Regla base): DummyClassifier (predicció de la classe majoritària).
• Baseline 2 (Visió Edge clàssica): MobileNetV3-Small avaluada sobre imatge estàtica (sense àudio ni context temporal).
• Mètriques seleccionades:
	• Accuracy: Proporció global de seqüències classificades correctament.
	• F1-Score (Weighted i Macro): Mètrica principal de decisió, indispensable en ecologia pel fort desequilibri entre espècies comunes i rares.
	• Validació Creuada (Stratified 5-Fold Cross-Validation): Aplicada als models tabulars predictius (Regressió Logística, MLPClassifier i Random Forest) sobre variables bioclimàtiques (hora_utc, temp_c, humitat_%).

3. Execució Tècnica i Resultats (Criteri 3 — 3,0 punts)


3.1 Desplegament i Funcionalitats del Programari

L'aplicació s'ha desenvolupat de forma modular (app.py i core/connectors.py) i s'ha desplegat a Streamlit Cloud amb persistència dual (Google Sheets i CSV local). Entre les funcionalitats tècniques implementades destaquen:
• Filtratge anti-soroll i agrupació d'esdeveniments (Event Grouping): Descarta fragments buits de vent/pluja i fusiona aparicions consecutives de la mateixa espècie en fragments adjacents.
• Discriminació multi-espècie simultània: Si en un mateix pla apareix un mamífer i de fons canta un ocell, el sistema genera dos registres independents vinculats per coetanietat (< 60 min).
• Validació Experta (Human-in-the-loop) i Exportació Científica: Taula interactiva editable per a biòlegs i exportació directa a Excel (.xlsx) i Darwin Core (GBIF).
![Figura 1. Deteccions multimodals, fotogrames, ona sonora i alertes a la Pestanya 1](img/captura_app_deteccions.png)

3.2 Resultats Experimentals: Baselines vs. Transformer Multimodal

Els resultats obtinguts al Jupyter Notebook d'avaluació (notebooks/avaluacio_models.ipynb) sobre el conjunt de validació són els següents:

Model / Arquitectura	Accuracy (%)	Precision (Weighted)	Recall (Weighted)	F1-Score (Weighted)	F1-Score (Macro)
Baseline 1: Dummy (Classe Majoritària)
	16,7%	0,028	0,167	0,048	0,032
Baseline 2: CNN Edge (MobileNetV3)
	41,7%	0,417	0,417	0,417	0,389
Model Principal: Transformer Multimodal
	91,7%	0,917	0,917	0,917	0,889

L'increment de +50,0 punts percentuals d'Accuracy respecte a la CNN clàssica s'explica per tres factors: (1) la capacitat de reconèixer espècies únicament pel cant (Merla), (2) l'eliminació correcta de seqüències de soroll ambiental i (3) la comprensió de la morfologia i el moviment en visió nocturna infraroja.
![Figura 2. Comparativa d'Accuracy i Matrius de Confusió (Baseline CNN vs. Transformer Multimodal)](img/captura_notebook_metrics.png)

3.3 Validació Creuada del Model Predictiu Bioclimàtic

En l'avaluació mitjançant Stratified 5-Fold Cross-Validation per predir l'activitat de fauna segons variables ambientals (hora_utc, temp_c, humitat_%), el Random Forest i la Xarxa Neuronal (MLP) han assolit un F₁-score mitjà superior a 0,88, confirmant la forta estacionalitat i especialització circadiana de les espècies estudiades.
![Figura 3. Corbes d'activitat bioclimàtica i evolució poblacional a la Pestanya 2](img/captura_app_bioclima.png)

4. Anàlisi Crítica, Limitacions i Pròxims Passos (Criteri 4 — 2,0 punts)


4.1 Anàlisi d'Errors i Casos Límits

L'anàlisi detallada de les matrius de confusió revela patrons d'error molt clars:
