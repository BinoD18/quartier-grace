# PWA – Recensement des Copropriétaires
## Quartier La Grace de Dieu – Opération « Un ivoirien un Toit »
### Section Jean Foly – Commune de Port-Bouët

---

## Fonctionnalités

| Module | Description |
|--------|-------------|
| **Formulaire** | Saisie complète d'un attributaire (identité, lot, photo, GPS) |
| **Scanner OCR** | Photo d'une ancienne fiche → extraction automatique des champs |
| **Génération PDF** | Attestation provisoire au style exact du modèle fourni (en-tête, cachet, signature) |
| **Registre** | Tableau type registre manuscrit + export PDF / Excel |
| **Carte** | Plan interactif Leaflet avec géolocalisation des lots |
| **PWA** | Installable sur téléphone, mode offline partiel |

---

## Installation

```bash
cd quartier_grace_dieu
python -m venv venv
source venv/bin/activate          # Linux/Mac
# venv\Scripts\activate           # Windows

pip install -r requirements.txt

# Tesseract OCR (requis pour le scan)
# Ubuntu/Debian : sudo apt install tesseract-ocr tesseract-ocr-fra
# macOS         : brew install tesseract tesseract-lang
# Windows       : installer depuis https://github.com/UB-Mannheim/tesseract/wiki

python app.py
```

Ouvrir : **http://localhost:5000**

Sur mobile : ouvrir l'URL dans Chrome → « Ajouter à l'écran d'accueil ».

---

## Structure

```
quartier_grace_dieu/
├── app.py                  # Backend Flask
├── requirements.txt
├── static/
│   ├── css/style.css
│   ├── js/app.js + sw.js   # Service Worker PWA
│   ├── img/                # Icônes
│   └── manifest.json
├── templates/              # Pages HTML
├── utils/
│   ├── pdf_generator.py    # Fiches + Registre PDF
│   └── ocr.py              # Extraction OCR
├── data/database.db        # SQLite
└── uploads/                # Photos des attributaires
```

---

## Utilisation rapide

1. **Nouveau** → remplir le formulaire (ou scanner une fiche)
2. Capturer la position GPS (bouton 📍)
3. Enregistrer → la fiche PDF se télécharge automatiquement
4. Consulter le **Registre** (export PDF/Excel)
5. Visualiser sur la **Carte** les lots géolocalisés

---

## Contacts (pied de page officiel)

Cel : 45 77 28 31 / 01 45 97 10 / 08 41 60 82 / 40 17 21 99

Président Fondateur : TIENKOUA GUEZAN JACOL
