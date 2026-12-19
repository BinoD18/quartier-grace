"""
Générateur de fiches d'attribution et de registre
Style exact de l'Attestation Provisoire - Quartier La Grace de Dieu
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, black, white
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
from datetime import datetime
import os

# Couleurs du document original
VERT_PRINCIPAL = HexColor("#1B7A3D")
VERT_CLAIR = HexColor("#2E9B4F")
BLEU_CACHE = HexColor("#1A5276")
GRIS_TEXTE = HexColor("#333333")


def generer_fiche_attribution(data: dict, photo_path: str = None, signature_path: str = None) -> BytesIO:
    """
    Génère une fiche d'Attestation Provisoire au format PDF
    correspondant au modèle fourni.
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # --- EN-TÊTE ---
    # Bandeau supérieur
    c.setFillColor(VERT_PRINCIPAL)
    c.rect(0, height - 45*mm, width, 45*mm, fill=1, stroke=0)

    # Titre principal
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width/2, height - 18*mm, "QUARTIER LA GRACE DE DIEU")

    c.setFont("Helvetica", 11)
    c.drawCentredString(width/2, height - 26*mm, "Opération : « Un ivoirien un Toit »")

    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(width/2, height - 35*mm, "SECTION JEAN FOLY  –  COMMUNE DE PORT-BOUËT")

    # Bandeau titre attestation
    c.setFillColor(VERT_CLAIR)
    c.roundRect(25*mm, height - 58*mm, width - 50*mm, 10*mm, 3*mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width/2, height - 54.5*mm, "ATTESTATION PROVISOIRE")

    # --- CORPS DU DOCUMENT ---
    y = height - 72*mm
    c.setFillColor(GRIS_TEXTE)
    c.setFont("Helvetica", 11)

    # Introduction
    c.drawString(25*mm, y, "Je soussigné, Monsieur TIENKOUA GUEZAN JACOL, reconnais avoir attribué")
    y -= 8*mm

    # Lot(s)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(25*mm, y, "Le(s) lot(s) :")
    c.setFont("Helvetica", 11)
    c.drawString(55*mm, y, data.get("numero_lot", ".............................."))
    y -= 7*mm

    c.setFont("Helvetica-Bold", 11)
    c.drawString(25*mm, y, "De dimensions :")
    c.setFont("Helvetica", 11)
    c.drawString(60*mm, y, f"{data.get('dimensions', '........')} m²")
    c.setFont("Helvetica-Bold", 11)
    c.drawString(100*mm, y, "Ilot N° :")
    c.setFont("Helvetica", 11)
    c.drawString(120*mm, y, data.get("ilot", "........"))
    y -= 10*mm

    # Attributaire
    c.setFont("Helvetica-Bold", 11)
    c.drawString(25*mm, y, "A Monsieur / Madame / Mademoiselle")
    y -= 8*mm

    champs = [
        ("Nom", data.get("nom", "")),
        ("Prénoms", data.get("prenoms", "")),
        ("Date et lieu de naissance", data.get("date_naissance", "")),
        ("N° CNI", data.get("numero_cni", "")),
        ("Nationalité", data.get("nationalite", "Ivoirienne")),
        ("Adresse", data.get("adresse", "")),
        ("Cel", data.get("telephone", "")),
        ("Situation matrimoniale", data.get("situation_matrimoniale", "")),
    ]

    for label, valeur in champs:
        c.setFont("Helvetica-Bold", 10)
        c.drawString(25*mm, y, f"{label} :")
        c.setFont("Helvetica", 10)
        c.drawString(75*mm, y, valeur if valeur else "....................................................")
        # Ligne pointillée
        c.setStrokeColor(HexColor("#CCCCCC"))
        c.setDash(1, 2)
        c.line(75*mm, y - 1.5*mm, width - 25*mm, y - 1.5*mm)
        c.setDash()
        y -= 7*mm

    y -= 5*mm

    # Texte d'autorisation
    c.setFont("Helvetica", 9)
    texte_auth = (
        f"Compte tenu de ce qui précède, j'autorise l'attributaire à mettre immédiatement en valeur le "
        f"dit terrain, et ce dans un délai maximum de {data.get('delai_mois', '......')} mois, faute de quoi, "
        f"le terrain lui sera retiré par les cédants."
    )
    # Word wrap simple
    from reportlab.lib.utils import simpleSplit
    lines = simpleSplit(texte_auth, "Helvetica", 9, width - 50*mm)
    for line in lines:
        c.drawString(25*mm, y, line)
        y -= 4.5*mm

    y -= 4*mm
    texte_suite = (
        "Par conséquent, aucune démarche diligentée auprès d'une quelconque juridiction ou des "
        "personnes intermédiaires en vue d'un prétendu remboursement ou d'un règlement à l'amiable "
        "ne peut être recevable auprès de notre bureau de gestion."
    )
    lines = simpleSplit(texte_suite, "Helvetica", 9, width - 50*mm)
    for line in lines:
        c.drawString(25*mm, y, line)
        y -= 4.5*mm

    y -= 5*mm
    c.setFont("Helvetica-Oblique", 9)
    c.drawString(25*mm, y, "En foi de quoi, je lui délivre la présente fiche d'attribution pour servir et valoir ce que de droit.")
    y -= 12*mm

    # Date
    date_str = data.get("date_emission") or datetime.now().strftime("%d/%m/%Y")
    c.setFont("Helvetica", 10)
    c.drawString(25*mm, y, f"Fait à Abidjan le, {date_str}")

    # --- SIGNATURES ---
    y -= 20*mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(30*mm, y, "Le Président Fondateur")
    c.drawString(130*mm, y, "L'Attributaire")

    # Cadre signature attributaire
    c.setStrokeColor(HexColor("#AAAAAA"))
    c.setDash(2, 2)
    c.rect(120*mm, y - 35*mm, 55*mm, 30*mm, fill=0, stroke=1)
    c.setDash()
    c.setFont("Helvetica", 7)
    c.setFillColor(HexColor("#888888"))
    c.drawCentredString(147.5*mm, y - 32*mm, "Signature")

    # Photo (si fournie)
    if photo_path and os.path.exists(photo_path):
        try:
            c.drawImage(photo_path, width - 45*mm, height - 95*mm, width=30*mm, height=35*mm,
                        preserveAspectRatio=True, mask='auto')
            c.setStrokeColor(VERT_PRINCIPAL)
            c.setLineWidth(1.5)
            c.rect(width - 45*mm, height - 95*mm, 30*mm, 35*mm, fill=0, stroke=1)
        except Exception:
            pass

    # Cachet (cercle stylisé)
    c.setStrokeColor(BLEU_CACHE)
    c.setLineWidth(2)
    c.circle(50*mm, y - 15*mm, 18*mm, fill=0, stroke=1)
    c.setFont("Helvetica-Bold", 6)
    c.setFillColor(BLEU_CACHE)
    c.drawCentredString(50*mm, y - 10*mm, "Le Président")
    c.drawCentredString(50*mm, y - 14*mm, "Fondateur")
    c.setFont("Helvetica", 5)
    c.drawCentredString(50*mm, y - 20*mm, "TIENKOUA GUEZAN JACOL")

    # Pied de page
    c.setFillColor(VERT_PRINCIPAL)
    c.rect(0, 0, width, 15*mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica", 8)
    c.drawCentredString(width/2, 6*mm, "Cel : 45 77 28 31 / 01 45 97 10 / 08 41 60 82 / 40 17 21 99")

    c.save()
    buffer.seek(0)
    return buffer


def generer_registre_pdf(attributaires: list) -> BytesIO:
    """
    Génère un registre PDF au format tableau
    (colonnes du registre manuscrit fourni)
    """
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # En-tête
    c.setFillColor(VERT_PRINCIPAL)
    c.rect(0, height - 25*mm, width, 25*mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(width/2, height - 12*mm, "REGISTRE DES COPROPRIÉTAIRES")
    c.setFont("Helvetica", 9)
    c.drawCentredString(width/2, height - 19*mm, "Quartier La Grace de Dieu – Section Jean Foly – Port-Bouët")

    # Colonnes
    headers = ["N°", "Nom & Prénoms", "N° Lot / Ilot", "Dim. (m²)", "Date Naiss.", "N° CNI", "Sit. Mat.", "Tél", "Sign."]
    col_widths = [10*mm, 45*mm, 25*mm, 18*mm, 25*mm, 30*mm, 20*mm, 25*mm, 15*mm]
    x_start = 10*mm
    y = height - 35*mm

    # Header row
    c.setFillColor(VERT_CLAIR)
    c.rect(x_start, y - 7*mm, sum(col_widths), 8*mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 7)
    x = x_start
    for i, h in enumerate(headers):
        c.drawString(x + 1*mm, y - 5*mm, h)
        x += col_widths[i]

    y -= 8*mm
    c.setFillColor(black)
    c.setFont("Helvetica", 7)

    for idx, a in enumerate(attributaires, 1):
        if y < 25*mm:
            c.showPage()
            y = height - 20*mm
            # Réimprimer header
            c.setFillColor(VERT_CLAIR)
            c.rect(x_start, y - 7*mm, sum(col_widths), 8*mm, fill=1, stroke=0)
            c.setFillColor(white)
            c.setFont("Helvetica-Bold", 7)
            x = x_start
            for i, h in enumerate(headers):
                c.drawString(x + 1*mm, y - 5*mm, h)
                x += col_widths[i]
            y -= 8*mm
            c.setFillColor(black)
            c.setFont("Helvetica", 7)

        # Alternance de couleur
        if idx % 2 == 0:
            c.setFillColor(HexColor("#F0F7F0"))
            c.rect(x_start, y - 6*mm, sum(col_widths), 7*mm, fill=1, stroke=0)

        c.setFillColor(black)
        values = [
            str(idx),
            f"{a.get('nom', '')} {a.get('prenoms', '')}"[:28],
            f"{a.get('numero_lot', '')} / {a.get('ilot', '')}",
            str(a.get('dimensions', '')),
            a.get('date_naissance', '')[:12],
            a.get('numero_cni', '')[:15],
            a.get('situation_matrimoniale', '')[:8],
            a.get('telephone', '')[:12],
            "✓" if a.get('signe') else ""
        ]
        x = x_start
        for i, v in enumerate(values):
            c.drawString(x + 1*mm, y - 4.5*mm, str(v))
            x += col_widths[i]
        y -= 7*mm

    # Pied
    c.setFillColor(VERT_PRINCIPAL)
    c.rect(0, 0, width, 12*mm, fill=1, stroke=0)
    c.setFillColor(white)
    c.setFont("Helvetica", 7)
    c.drawCentredString(width/2, 5*mm, f"Généré le {datetime.now().strftime('%d/%m/%Y %H:%M')} – Quartier La Grace de Dieu")

    c.save()
    buffer.seek(0)
    return buffer
