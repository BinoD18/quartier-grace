"""
OCR pour scanner les anciennes fiches physiques
"""

import re
from PIL import Image

try:
    import pytesseract
    TESSERACT_OK = True
except ImportError:
    TESSERACT_OK = False


def extraire_donnees_fiche(image_path: str) -> dict:
    """
    Analyse une image de fiche d'attribution et tente d'extraire
    les champs principaux via OCR.
    """
    vide = {
        "nom": "",
        "prenoms": "",
        "date_naissance": "",
        "numero_cni": "",
        "nationalite": "Ivoirienne",
        "adresse": "",
        "telephone": "",
        "situation_matrimoniale": "",
        "numero_lot": "",
        "dimensions": "",
        "ilot": "",
        "delai_mois": "",
        "texte_brut": ""
    }

    if not TESSERACT_OK:
        vide["erreur"] = (
            "OCR non disponible. Installez : pip install pytesseract "
            "et le logiciel Tesseract (https://github.com/UB-Mannheim/tesseract/wiki)"
        )
        return vide

    try:
        img = Image.open(image_path)
        img = img.convert("L")  # Niveaux de gris

        texte = pytesseract.image_to_string(img, lang="fra")

        data = {
            "nom": "",
            "prenoms": "",
            "date_naissance": "",
            "numero_cni": "",
            "nationalite": "Ivoirienne",
            "adresse": "",
            "telephone": "",
            "situation_matrimoniale": "",
            "numero_lot": "",
            "dimensions": "",
            "ilot": "",
            "delai_mois": "",
            "texte_brut": texte
        }

        patterns = {
            "nom": r"(?:Nom\s*[:：]\s*)([A-ZÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ\s\-']{2,})",
            "prenoms": r"(?:Prénoms?\s*[:：]\s*)([A-Za-zÀÂÄÉÈÊËÎÏÔÖÙÛÜÇ\s\-']{2,})",
            "date_naissance": r"(?:Date\s*(?:et\s*lieu\s*)?de\s*naissance\s*[:：]\s*)([0-9]{1,2}[/\-\.][0-9]{1,2}[/\-\.][0-9]{2,4})",
            "numero_cni": r"(?:N[°o]\s*CNI\s*[:：]\s*)([A-Z0-9\s\-]{5,20})",
            "telephone": r"(?:Cel|Tél|Telephone)\s*[:：]?\s*([0-9\s\.]{8,15})",
            "numero_lot": r"(?:lot\s*\(?s?\)?\s*[:：]?\s*)([0-9A-Z\-/]+)",
            "dimensions": r"(?:dimensions?\s*[:：]?\s*)([0-9]+(?:[.,][0-9]+)?)\s*m",
            "ilot": r"(?:Ilot\s*N[°o]?\s*[:：]?\s*)([0-9A-Z\-]+)",
        }

        for key, pattern in patterns.items():
            match = re.search(pattern, texte, re.IGNORECASE)
            if match:
                data[key] = match.group(1).strip()

        if re.search(r"ivoirienne|ivoirien", texte, re.IGNORECASE):
            data["nationalite"] = "Ivoirienne"

        return data

    except Exception as e:
        vide["erreur"] = str(e)
        return vide
