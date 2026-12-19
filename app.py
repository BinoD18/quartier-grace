"""
PWA - Recensement des Copropriétaires
Quartier La Grace de Dieu – Opération « Un ivoirien un Toit »
Section Jean Foly – Commune de Port-Bouët
"""

import os
import uuid
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    flash, send_file, jsonify, session
)
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from io import BytesIO

from utils.pdf_generator import generer_fiche_attribution, generer_registre_pdf
from utils.ocr import extraire_donnees_fiche

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "grace-dieu-2026-secret-key-change-in-prod")
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{os.path.join(BASE_DIR, 'data', 'database.db')}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = os.path.join(BASE_DIR, "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 Mo

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, "data"), exist_ok=True)

db = SQLAlchemy(app)

# ---------------------------------------------------------------------------
# Modèles
# ---------------------------------------------------------------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    nom_complet = db.Column(db.String(150))
    role = db.Column(db.String(20), default="agent")  # admin | agent
    actif = db.Column(db.Boolean, default=True)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        return self.role == "admin"


class Attributaire(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(100), nullable=False)
    prenoms = db.Column(db.String(150), nullable=False)
    date_naissance = db.Column(db.String(50))
    numero_cni = db.Column(db.String(50))
    nationalite = db.Column(db.String(50), default="Ivoirienne")
    adresse = db.Column(db.String(200))
    telephone = db.Column(db.String(30))
    situation_matrimoniale = db.Column(db.String(50))
    numero_lot = db.Column(db.String(30))
    dimensions = db.Column(db.String(20))
    ilot = db.Column(db.String(20))
    delai_mois = db.Column(db.String(10), default="6")
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    gps_accuracy = db.Column(db.Float)  # précision en mètres
    photo_path = db.Column(db.String(255))
    signe = db.Column(db.Boolean, default=False)
    date_creation = db.Column(db.DateTime, default=datetime.utcnow)
    notes = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey("user.id"))
    agent = db.relationship("User", backref="attributaires")

    def to_dict(self):
        return {
            "id": self.id,
            "nom": self.nom,
            "prenoms": self.prenoms,
            "date_naissance": self.date_naissance or "",
            "numero_cni": self.numero_cni or "",
            "nationalite": self.nationalite or "Ivoirienne",
            "adresse": self.adresse or "",
            "telephone": self.telephone or "",
            "situation_matrimoniale": self.situation_matrimoniale or "",
            "numero_lot": self.numero_lot or "",
            "dimensions": self.dimensions or "",
            "ilot": self.ilot or "",
            "delai_mois": self.delai_mois or "6",
            "latitude": self.latitude,
            "longitude": self.longitude,
            "gps_accuracy": self.gps_accuracy,
            "photo_path": self.photo_path,
            "signe": self.signe,
            "date_creation": self.date_creation.strftime("%d/%m/%Y") if self.date_creation else "",
            "notes": self.notes or "",
            "created_by": self.created_by,
            "agent_nom": self.agent.nom_complet if self.agent else ""
        }


# ---------------------------------------------------------------------------
# Auth helpers
# ---------------------------------------------------------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Connectez-vous pour continuer.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Connectez-vous pour continuer.", "warning")
            return redirect(url_for("login"))
        user = User.query.get(session["user_id"])
        if not user or not user.is_admin():
            flash("Accès réservé aux administrateurs.", "danger")
            return redirect(url_for("index"))
        return f(*args, **kwargs)
    return decorated


def current_user():
    if "user_id" in session:
        return User.query.get(session["user_id"])
    return None


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username, actif=True).first()
        if user and user.check_password(password):
            session["user_id"] = user.id
            session["username"] = user.username
            session["role"] = user.role
            flash(f"Bienvenue, {user.nom_complet or user.username} !", "success")
            next_url = request.args.get("next") or url_for("index")
            return redirect(next_url)
        flash("Identifiants incorrects.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Déconnecté.", "info")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Routes principales
# ---------------------------------------------------------------------------
@app.route("/")
@login_required
def index():
    total = Attributaire.query.count()
    derniers = Attributaire.query.order_by(Attributaire.date_creation.desc()).limit(5).all()
    return render_template("index.html", total=total, derniers=derniers)


@app.route("/formulaire", methods=["GET", "POST"])
@login_required
def formulaire():
    if request.method == "POST":
        errors = []
        nom = request.form.get("nom", "").strip().upper()
        prenoms = request.form.get("prenoms", "").strip().title()
        numero_lot = request.form.get("numero_lot", "").strip()
        ilot = request.form.get("ilot", "").strip()
        numero_cni = request.form.get("numero_cni", "").strip()
        telephone = request.form.get("telephone", "").strip()
        dimensions = request.form.get("dimensions", "").strip()
        delai_mois = request.form.get("delai_mois", "6").strip()
        force = request.form.get("force_save") == "1"

        # --- Validation serveur ---
        if not nom or len(nom) < 2:
            errors.append("Le nom est obligatoire (min. 2 caractères).")
        if not prenoms or len(prenoms) < 2:
            errors.append("Les prénoms sont obligatoires (min. 2 caractères).")
        if not numero_lot:
            errors.append("Le numéro de lot est obligatoire.")
        if telephone and len("".join(c for c in telephone if c.isdigit())) < 8:
            errors.append("Le numéro de téléphone semble invalide (min. 8 chiffres).")
        if dimensions:
            try:
                d = float(dimensions.replace(",", "."))
                if d <= 0 or d > 50000:
                    errors.append("Les dimensions doivent être entre 1 et 50 000 m².")
            except ValueError:
                errors.append("Dimensions invalides (nombre attendu).")
        if delai_mois:
            try:
                m = int(delai_mois)
                if m < 1 or m > 36:
                    errors.append("Le délai doit être entre 1 et 36 mois.")
            except ValueError:
                errors.append("Délai invalide.")

        # --- Conflits ---
        conflits = []
        if numero_lot:
            q = Attributaire.query.filter(
                Attributaire.numero_lot == numero_lot
            )
            if ilot:
                q = q.filter(Attributaire.ilot == ilot)
            exist_lot = q.first()
            if exist_lot:
                conflits.append(
                    f"Le lot {numero_lot}" + (f" / Ilot {ilot}" if ilot else "") +
                    f" est déjà attribué à {exist_lot.nom} {exist_lot.prenoms}."
                )
        if numero_cni:
            exist_cni = Attributaire.query.filter_by(numero_cni=numero_cni).first()
            if exist_cni:
                conflits.append(
                    f"Le N° CNI {numero_cni} est déjà enregistré pour "
                    f"{exist_cni.nom} {exist_cni.prenoms} (Lot {exist_cni.numero_lot})."
                )

        if errors:
            for e in errors:
                flash(e, "danger")
            prefill = dict(request.form)
            return render_template("formulaire.html", prefill=prefill, conflits=conflits)

        if conflits and not force:
            for c in conflits:
                flash(c, "warning")
            flash("Cochez « Forcer l'enregistrement » en bas du formulaire pour confirmer malgré le conflit.", "warning")
            prefill = dict(request.form)
            return render_template("formulaire.html", prefill=prefill, conflits=conflits)

        # Photo
        photo_path = None
        if "photo" in request.files:
            f = request.files["photo"]
            if f and f.filename:
                filename = secure_filename(f"{uuid.uuid4().hex}_{f.filename}")
                path_photo = os.path.join(app.config["UPLOAD_FOLDER"], filename)
                f.save(path_photo)
                photo_path = path_photo

        accuracy = None
        if request.form.get("gps_accuracy"):
            try:
                accuracy = float(request.form["gps_accuracy"])
            except ValueError:
                pass

        attr = Attributaire(
            nom=nom,
            prenoms=prenoms,
            date_naissance=request.form.get("date_naissance", "").strip(),
            numero_cni=numero_cni,
            nationalite=request.form.get("nationalite", "Ivoirienne").strip(),
            adresse=request.form.get("adresse", "").strip(),
            telephone=telephone,
            situation_matrimoniale=request.form.get("situation_matrimoniale", "").strip(),
            numero_lot=numero_lot,
            dimensions=dimensions,
            ilot=ilot,
            delai_mois=delai_mois,
            latitude=float(request.form["latitude"]) if request.form.get("latitude") else None,
            longitude=float(request.form["longitude"]) if request.form.get("longitude") else None,
            gps_accuracy=accuracy,
            photo_path=photo_path,
            signe=bool(request.form.get("signe")),
            notes=request.form.get("notes", "").strip(),
            created_by=session.get("user_id")
        )
        db.session.add(attr)
        db.session.commit()
        msg = f"Attributaire {attr.nom} {attr.prenoms} enregistré (Lot {attr.numero_lot})."
        if conflits:
            msg += " (enregistré malgré conflit)"
        flash(msg, "success")
        return redirect(url_for("fiche_pdf", id=attr.id))

    prefill = session.pop("ocr_data", {})
    return render_template("formulaire.html", prefill=prefill, conflits=[])


@app.route("/api/check-conflit")
@login_required
def api_check_conflit():
    """Vérifie en temps réel lot / CNI déjà utilisés."""
    lot = request.args.get("lot", "").strip()
    ilot = request.args.get("ilot", "").strip()
    cni = request.args.get("cni", "").strip()
    result = {"lot": None, "cni": None}
    if lot:
        q = Attributaire.query.filter(Attributaire.numero_lot == lot)
        if ilot:
            q = q.filter(Attributaire.ilot == ilot)
        exist = q.first()
        if exist:
            result["lot"] = {
                "nom": f"{exist.nom} {exist.prenoms}",
                "lot": exist.numero_lot,
                "ilot": exist.ilot or ""
            }
    if cni:
        exist = Attributaire.query.filter_by(numero_cni=cni).first()
        if exist:
            result["cni"] = {
                "nom": f"{exist.nom} {exist.prenoms}",
                "lot": exist.numero_lot or ""
            }
    return jsonify(result)


@app.route("/scan", methods=["GET", "POST"])
@login_required
def scan():
    if request.method == "POST":
        if "fiche" not in request.files:
            flash("Aucun fichier sélectionné.", "danger")
            return redirect(url_for("scan"))
        f = request.files["fiche"]
        if not f.filename:
            flash("Fichier invalide.", "danger")
            return redirect(url_for("scan"))
        filename = secure_filename(f"{uuid.uuid4().hex}_{f.filename}")
        path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        f.save(path)
        data = extraire_donnees_fiche(path)
        session["ocr_data"] = data
        flash("Fiche analysée. Vérifiez et corrigez les données extraites.", "info")
        return redirect(url_for("formulaire"))
    return render_template("scan.html")


@app.route("/registre")
@login_required
def registre():
    attributaires = Attributaire.query.order_by(Attributaire.nom, Attributaire.prenoms).all()
    return render_template("registre.html", attributaires=attributaires)


@app.route("/registre/pdf")
@login_required
def registre_pdf():
    attributaires = [a.to_dict() for a in Attributaire.query.order_by(Attributaire.nom).all()]
    pdf = generer_registre_pdf(attributaires)
    return send_file(pdf, mimetype="application/pdf",
                     as_attachment=True,
                     download_name=f"registre_grace_dieu_{datetime.now().strftime('%Y%m%d')}.pdf")


@app.route("/registre/excel")
@login_required
def registre_excel():
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Registre Copropriétaires"

    headers = ["N°", "Nom", "Prénoms", "N° Lot", "Ilot", "Dimensions (m²)",
               "Date Naissance", "N° CNI", "Nationalité", "Adresse",
               "Téléphone", "Sit. Matrimoniale", "GPS Lat", "GPS Lng", "Précision (m)",
               "Date création", "Agent", "Signé"]
    ws.append(headers)

    header_fill = PatternFill("solid", fgColor="1B7A3D")
    header_font = Font(bold=True, color="FFFFFF")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    for i, a in enumerate(Attributaire.query.order_by(Attributaire.nom).all(), 1):
        ws.append([
            i, a.nom, a.prenoms, a.numero_lot, a.ilot, a.dimensions,
            a.date_naissance, a.numero_cni, a.nationalite, a.adresse,
            a.telephone, a.situation_matrimoniale,
            a.latitude, a.longitude, a.gps_accuracy,
            a.date_creation.strftime("%d/%m/%Y") if a.date_creation else "",
            a.agent.nom_complet if a.agent else "",
            "Oui" if a.signe else "Non"
        ])

    for col in ws.columns:
        max_len = max(len(str(cell.value or "")) for cell in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 3, 35)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return send_file(buffer, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                     as_attachment=True,
                     download_name=f"registre_grace_dieu_{datetime.now().strftime('%Y%m%d')}.xlsx")


@app.route("/fiche/<int:id>/pdf")
@login_required
def fiche_pdf(id):
    attr = Attributaire.query.get_or_404(id)
    data = attr.to_dict()
    data["date_emission"] = datetime.now().strftime("%d/%m/%Y")
    pdf = generer_fiche_attribution(data, photo_path=attr.photo_path)
    return send_file(pdf, mimetype="application/pdf",
                     as_attachment=True,
                     download_name=f"attestation_{attr.nom}_{attr.numero_lot}.pdf")


@app.route("/carte")
@login_required
def carte():
    attributaires = Attributaire.query.filter(
        Attributaire.latitude.isnot(None),
        Attributaire.longitude.isnot(None)
    ).all()
    points = [{
        "id": a.id,
        "nom": f"{a.nom} {a.prenoms}",
        "lot": a.numero_lot,
        "ilot": a.ilot,
        "lat": a.latitude,
        "lng": a.longitude,
        "accuracy": a.gps_accuracy
    } for a in attributaires]
    return render_template("carte.html", points=points)


@app.route("/api/attributaires")
@login_required
def api_attributaires():
    return jsonify([a.to_dict() for a in Attributaire.query.all()])


@app.route("/supprimer/<int:id>", methods=["POST"])
@login_required
def supprimer(id):
    attr = Attributaire.query.get_or_404(id)
    user = current_user()
    if not user.is_admin() and attr.created_by != user.id:
        flash("Vous ne pouvez supprimer que vos propres enregistrements.", "danger")
        return redirect(url_for("registre"))
    if attr.photo_path and os.path.exists(attr.photo_path):
        try:
            os.remove(attr.photo_path)
        except Exception:
            pass
    db.session.delete(attr)
    db.session.commit()
    flash("Attributaire supprimé.", "warning")
    return redirect(url_for("registre"))


# ---------------------------------------------------------------------------
# Gestion des utilisateurs (admin)
# ---------------------------------------------------------------------------
@app.route("/utilisateurs")
@admin_required
def utilisateurs():
    users = User.query.order_by(User.role, User.username).all()
    return render_template("utilisateurs.html", users=users)


@app.route("/utilisateurs/ajouter", methods=["GET", "POST"])
@admin_required
def utilisateur_ajouter():
    if request.method == "POST":
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")
        nom_complet = request.form.get("nom_complet", "").strip()
        role = request.form.get("role", "agent")
        if not username or not password:
            flash("Nom d'utilisateur et mot de passe obligatoires.", "danger")
            return redirect(url_for("utilisateur_ajouter"))
        if User.query.filter_by(username=username).first():
            flash("Ce nom d'utilisateur existe déjà.", "danger")
            return redirect(url_for("utilisateur_ajouter"))
        user = User(username=username, nom_complet=nom_complet, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"Utilisateur {username} créé.", "success")
        return redirect(url_for("utilisateurs"))
    return render_template("utilisateur_form.html", user=None)


@app.route("/utilisateurs/<int:id>/modifier", methods=["GET", "POST"])
@admin_required
def utilisateur_modifier(id):
    user = User.query.get_or_404(id)
    if request.method == "POST":
        user.nom_complet = request.form.get("nom_complet", "").strip()
        user.role = request.form.get("role", "agent")
        user.actif = bool(request.form.get("actif"))
        new_pass = request.form.get("password", "").strip()
        if new_pass:
            user.set_password(new_pass)
        db.session.commit()
        flash("Utilisateur mis à jour.", "success")
        return redirect(url_for("utilisateurs"))
    return render_template("utilisateur_form.html", user=user)


@app.route("/utilisateurs/<int:id>/supprimer", methods=["POST"])
@admin_required
def utilisateur_supprimer(id):
    user = User.query.get_or_404(id)
    if user.id == session.get("user_id"):
        flash("Vous ne pouvez pas supprimer votre propre compte.", "danger")
        return redirect(url_for("utilisateurs"))
    db.session.delete(user)
    db.session.commit()
    flash("Utilisateur supprimé.", "warning")
    return redirect(url_for("utilisateurs"))


# ---------------------------------------------------------------------------
# PWA
# ---------------------------------------------------------------------------
@app.route("/manifest.json")
def manifest():
    return send_file(os.path.join(BASE_DIR, "static", "manifest.json"),
                     mimetype="application/manifest+json")


@app.route("/sw.js")
def service_worker():
    return send_file(os.path.join(BASE_DIR, "static", "js", "sw.js"),
                     mimetype="application/javascript")


# ---------------------------------------------------------------------------
# Initialisation + admin par défaut
# ---------------------------------------------------------------------------
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", nom_complet="Administrateur", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()
        print(">>> Compte admin créé : admin / admin123  (changez le mot de passe !)")


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(debug=debug, host="0.0.0.0", port=port)
