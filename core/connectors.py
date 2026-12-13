import os
import json
import tempfile
import streamlit as st
from google import genai
from google.genai import types
from moviepy.editor import VideoFileClip

def preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=20):
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp_in:
        tmp_in.write(bytes_arxiu)
        ruta_in = tmp_in.name

    fragments_bytes = []
    try:
        clip = VideoFileClip(ruta_in)
        durada_total = clip.duration
        
        # Dividim el vídeo en blocs de 20 segons mantenint la resolució original
        for inici in range(0, int(durada_total), durada_fragment):
            fi = min(inici + durada_fragment, durada_total)
            subclip = clip.subclip(inici, fi)
            ruta_frag = ruta_in.replace(".mp4", f"_frag_{inici}.mp4")
            
            # Mantenim el 100% de la resolució (sense resize) però a 2 FPS
            subclip.write_videofile(
                ruta_frag,
                fps=2,
                codec="libx264",
                audio_codec="aac",
                preset="fast",
                ffmpeg_params=["-crf", "22"],  # Alta qualitat visual
                logger=None
            )
            subclip.close()
            
            with open(ruta_frag, "rb") as f:
                fragments_bytes.append((inici, fi, f.read()))
                
            if os.path.exists(ruta_frag):
                os.remove(ruta_frag)
                
        clip.close()
        return fragments_bytes
    finally:
        if os.path.exists(ruta_in):
            os.remove(ruta_in)

def identificar_especie_ia(bytes_arxiu, mime_type):
    api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Falta configurar GEMINI_API_KEY als Secrets de Streamlit.")

    if api_key.startswith("AQ."):
        client = genai.Client(vertexai=True, api_key=api_key)
    else:
        client = genai.Client(api_key=api_key)

    prompt = (
        "Ets un biòleg i entomòleg expert en fauna de Catalunya. Analitza amb detall visual i acústic "
        "aquest arxiu (fixa't en patrons d'ales de papallones, abdomen d'himenòpters com Vespa velutina, o sons). "
        "Respon EXCLUSIVAMENT amb un objecte JSON vàlid amb aquestes claus exactes: "
        '{"nom_comu": "Nom en català", "nom_cientific": "Gènere espècie", "confianca": "Alta/Mitjana/Baixa", "notes": "Detalls morfològics o acústics observats"}'
    )

    # Si és un vídeo gran (> 15 MB), el processem per fragments d'alta definició
    if mime_type.startswith("video") and len(bytes_arxiu) > 15 * 1024 * 1024:
        fragments = preparar_fragments_alta_qualitat(bytes_arxiu, durada_fragment=20)
        resultats = []
        
        for inici, fi, frag_bytes in fragments:
            resposta = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=[
                    types.Part.from_bytes(data=frag_bytes, mime_type="video/mp4"),
                    f"{prompt} (Fragment del segon {inici} al {fi})"
                ],
                config=types.GenerateContentConfig(response_mime_type="application/json")
            )
            dades = json.loads(resposta.text)
            dades["notes"] = f"[{inici}s-{fi}s] " + dades.get("notes", "")
            resultats.append(dades)
            
        # Retornem el primer resultat o una llista si el teu app.py està preparat per múltiples files
        return resultats[0] if len(resultats) == 1 else resultats

    # Per a imatges d'alta resolució o vídeos curts (< 15 MB)
    resposta = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=[
            types.Part.from_bytes(data=bytes_arxiu, mime_type=mime_type),
            prompt
        ],
        config=types.GenerateContentConfig(response_mime_type="application/json")
    )
    return json.loads(resposta.text)
