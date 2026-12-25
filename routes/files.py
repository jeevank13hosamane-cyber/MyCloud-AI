import hashlib, os, uuid
from flask import Blueprint, request, render_template, redirect, flash, send_file, abort, current_app
from flask_login import login_required, current_user
from models import db, File, Folder, now

bp = Blueprint("files", __name__)

def owned(model, id):
    return model.query.filter_by(id=id, owner_id=current_user.id).first_or_404()

def clean(name):
    name = (name or "").replace("\\", "/").split("/")[-1]
    name = "".join(c for c in name if c.isprintable()).strip()[:200]
    return "" if name in (".", "..") else name

def path(f):
    return os.path.join(current_app.config["STORAGE"], str(f.owner_id), f.stored)

def used():
    return db.session.query(db.func.coalesce(db.func.sum(File.size), 0)).filter(
        File.owner_id == current_user.id).scalar()

def back(folder_id):
    return redirect(f"/?folder={folder_id}" if folder_id else "/")

@bp.get("/")
@login_required
def drive():
    fid = request.args.get("folder", type=int)
    q = request.args.get("q", "").strip()
    trash = request.args.get("trash") == "1"
    view = request.args.get("view", "overview")
    if view not in ("overview", "drive", "recent", "favorites", "shared", "documents", "images", "videos", "audio"):
        view = "overview"
    crumbs, node = [], owned(Folder, fid) if fid else None
    while node:
        crumbs.insert(0, node)
        node = db.session.get(Folder, node.parent_id) if node.parent_id else None
    files = File.query.filter_by(owner_id=current_user.id)
    folders = []
    if trash:
        files = files.filter(File.deleted.isnot(None))
    elif view == "favorites":
        files = files.filter(File.deleted.is_(None), File.favorite.is_(True))
    elif view in ("recent", "shared"):
        files = files.filter(File.deleted.is_(None))
        folders = []
    else:
        files = files.filter(File.deleted.is_(None))
        if q:
            files = files.filter(File.name.contains(q, autoescape=True))
        elif view in ("overview", "drive"):
            files = files.filter_by(folder_id=fid)
            folders = Folder.query.filter_by(owner_id=current_user.id, parent_id=fid).order_by(Folder.name).all()
    if view == "shared":
        files = files.filter(db.literal(False))
    library_extensions = {
        "documents": (".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"),
        "images": (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp"),
        "videos": (".mp4", ".mov", ".mkv", ".avi", ".webm"),
        "audio": (".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac")}
    if view in library_extensions:
        suffix_filters = [File.name.ilike("%" + ext) for ext in library_extensions[view]]
        files = files.filter(File.deleted.is_(None), db.or_(*suffix_filters))
        folders = []
    storage_used = used()
    total_files = File.query.filter_by(owner_id=current_user.id).filter(File.deleted.is_(None)).count()
    total_folders = Folder.query.filter_by(owner_id=current_user.id).count()
    type_counts = {"Images": 0, "Audio": 0, "Documents": 0, "Videos": 0, "Other": 0}
    for item in File.query.filter_by(owner_id=current_user.id).filter(File.deleted.is_(None)).all():
        ext = os.path.splitext(item.name.lower())[1]
        category = ("Images" if ext in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp"} else
                    "Audio" if ext in {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".aac"} else
                    "Documents" if ext in {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx", ".ppt", ".pptx", ".csv"} else
                    "Videos" if ext in {".mp4", ".mov", ".mkv", ".avi", ".webm"} else "Other")
        type_counts[category] += 1
    quota = max(current_user.quota, 1)
    order = File.created.desc() if view == "recent" else File.name.asc()
    return render_template("drive.html", files=files.order_by(order).all(),
                           folders=folders, crumbs=crumbs, fid=fid, q=q, trash=trash,
                           used=storage_used, total_files=total_files, total_folders=total_folders,
                           available=max(current_user.quota-storage_used, 0),
                           storage_pct=min(100, round(storage_used*100/quota)), view=view,
                           page_title=("Recycle bin" if trash else {"overview": "Overview", "drive": "My Drive", "recent": "Recent", "favorites": "Favourites", "shared": "Shared files", "documents": "Documents", "images": "Images", "videos": "Videos", "audio": "Audio"}.get(view, "My Drive")),
                           page_description=("Restore or permanently remove deleted files." if trash else {"overview": "Your personal cloud is ready when you are.", "drive": "All your files and folders.", "recent": "Your latest files, newest first.", "favorites": "Files you marked as favourites.", "shared": "Files shared with you appear here.", "documents": "Your documents and spreadsheets.", "images": "Your images and photos.", "videos": "Your video files.", "audio": "Your music and audio files."}.get(view, "")),
                           type_counts=type_counts, type_total=sum(type_counts.values()))

@bp.post("/upload")
@login_required
def upload():
    fid = request.form.get("folder", type=int)
    if fid: owned(Folder, fid)
    total = used()
    for item in request.files.getlist("files"):
        name = clean(item.filename)
        if not name: continue
        data = item.read()
        if total + len(data) > current_user.quota:
            flash(f"Not enough storage for {name}."); continue
        f = File(owner_id=current_user.id, folder_id=fid, name=name, stored=uuid.uuid4().hex,
                 size=len(data), sha256=hashlib.sha256(data).hexdigest())
        os.makedirs(os.path.dirname(path(f)), exist_ok=True)
        try:
            with open(path(f), "wb") as out: out.write(data)
            db.session.add(f); db.session.commit()
            total += f.size
        except Exception:
            db.session.rollback()
            if os.path.exists(path(f)): os.remove(path(f))
            flash(f"Could not save {name}.")
    return back(fid)

@bp.post("/folder")
@login_required
def new_folder():
    fid = request.form.get("folder", type=int)
    if fid: owned(Folder, fid)
    name = clean(request.form.get("name"))
    if name:
        db.session.add(Folder(owner_id=current_user.id, parent_id=fid, name=name)); db.session.commit()
    return back(fid)

@bp.get("/file/<int:id>")
@login_required
def download(id):
    f = owned(File, id)
    return send_file(path(f), as_attachment=True, download_name=f.name)

@bp.post("/file/<int:id>/<action>")
@login_required
def change(id, action):
    f = owned(File, id)
    fid = f.folder_id
    if action == "rename":
        f.name = clean(request.form.get("name")) or f.name
    elif action == "trash":
        f.deleted = now()
    elif action == "restore":
        f.deleted = None
    elif action == "favorite":
        f.favorite = not f.favorite
        db.session.commit()
        return redirect(request.referrer or "/")
    elif action == "purge" and f.deleted:
        target = path(f)
        db.session.delete(f); db.session.commit()
        if os.path.exists(target): os.remove(target)
        return redirect("/?trash=1")
    else:
        abort(400)
    db.session.commit()
    return redirect("/?trash=1") if action == "restore" else back(fid)

@bp.post("/folder/<int:id>/delete")
@login_required
def delete_folder(id):
    d = owned(Folder, id)
    if Folder.query.filter_by(parent_id=id).first() or File.query.filter_by(folder_id=id).first():
        flash("Folder is not empty (check the recycle bin too).")
        return back(d.parent_id)
    parent = d.parent_id
    db.session.delete(d); db.session.commit()
    return back(parent)
