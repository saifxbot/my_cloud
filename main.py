from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from pathlib import Path
import shutil
import urllib.parse

app = FastAPI()

BASE_DIR = Path("uploads")
BASE_DIR.mkdir(exist_ok=True)


def safe_path(folder=""):
    path = (BASE_DIR / folder).resolve()
    base = BASE_DIR.resolve()

    if path != base and base not in path.parents:
        raise ValueError("Invalid path")

    return path


def format_size(size):
    for unit in ["B", "KB", "MB", "GB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def folder_size(path):
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            total += item.stat().st_size
    return total


def file_icon(ext):
    if ext in ["jpg", "jpeg", "png", "webp", "gif"]:
        return "image"
    if ext == "pdf":
        return "📕"
    if ext in ["mp4", "mov", "mkv"]:
        return "🎬"
    if ext in ["mp3", "wav"]:
        return "🎵"
    if ext in ["zip", "rar", "7z"]:
        return "🗜️"
    return "📄"


@app.get("/")
def home(folder: str = "", q: str = ""):
    current_path = safe_path(folder)
    folder_encoded = urllib.parse.quote(folder)

    items = list(current_path.iterdir())
    if q:
        items = [i for i in items if q.lower() in i.name.lower()]

    total_size = folder_size(BASE_DIR)

    cards = ""

    if folder:
        parent = str(Path(folder).parent)
        if parent == ".":
            parent = ""
        cards += f"""
        <a class="folder-card" href="/?folder={urllib.parse.quote(parent)}">
            <div class="folder-icon">↩</div>
            <div class="file-name">Back</div>
        </a>
        """

    for item in items:
        name = item.name
        encoded_name = urllib.parse.quote(name)
        item_folder = f"{folder}/{name}" if folder else name
        encoded_item_folder = urllib.parse.quote(item_folder)

        if item.is_dir():
            cards += f"""
            <a class="folder-card" href="/?folder={encoded_item_folder}">
                <div class="folder-icon">📁</div>
                <div class="file-name">{name}</div>
            </a>
            """
        else:
            size = format_size(item.stat().st_size)
            ext = name.lower().split(".")[-1]

            if file_icon(ext) == "image":
                preview = f"""
                <a href="/view/{encoded_item_folder}">
                    <img class="preview" src="/preview/{encoded_item_folder}">
                </a>
                """
            else:
                preview = f'<div class="file-icon">{file_icon(ext)}</div>'

            cards += f"""
            <div class="file-card">
                {preview}
                <div class="file-name">{name}</div>
                <div class="file-size">{size}</div>
                <div class="file-actions">
                    <a href="/download/{encoded_item_folder}">Download</a>
                    <a class="delete" href="/delete/{encoded_item_folder}">Delete</a>
                </div>
            </div>
            """

    if not cards:
        cards = """
        <div class="empty">
            <h2>No files here</h2>
            <p>Upload files or create a folder.</p>
        </div>
        """

    return HTMLResponse(f"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MyCloud</title>
<style>
* {{ box-sizing: border-box; }}

body {{
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f8fafd;
    color: #202124;
}}

.topbar {{
    height: 64px;
    display: flex;
    align-items: center;
    gap: 20px;
    padding: 0 24px;
    border-bottom: 1px solid #e0e0e0;
    background: white;
    position: sticky;
    top: 0;
    z-index: 10;
}}

.logo {{
    font-size: 22px;
    font-weight: 700;
}}

.search {{
    flex: 1;
    max-width: 640px;
}}

.search input {{
    width: 100%;
    padding: 14px 18px;
    border: none;
    border-radius: 999px;
    background: #edf2fa;
    font-size: 15px;
    outline: none;
}}

.status {{
    padding: 8px 14px;
    background: #e6f4ea;
    color: #137333;
    border-radius: 999px;
    font-size: 14px;
    white-space: nowrap;
}}

.layout {{
    display: grid;
    grid-template-columns: 250px 1fr;
    min-height: calc(100vh - 64px);
}}

.sidebar {{
    padding: 20px;
    background: white;
    border-right: 1px solid #e0e0e0;
}}

.upload-box,
.folder-box {{
    margin-bottom: 20px;
}}

.upload-btn,
.create-btn {{
    width: 100%;
    padding: 14px;
    border-radius: 16px;
    border: 1px solid #dadce0;
    background: white;
    font-weight: 700;
    cursor: pointer;
    box-shadow: 0 1px 3px rgba(60,64,67,.18);
}}

.file-input,
.folder-input {{
    margin-top: 10px;
    width: 100%;
}}

.folder-input {{
    padding: 10px;
    border: 1px solid #dadce0;
    border-radius: 12px;
}}

.menu div {{
    padding: 10px 12px;
    border-radius: 999px;
    background: #e8f0fe;
    color: #1967d2;
    font-weight: 600;
}}

.storage {{
    margin-top: 24px;
    padding: 16px;
    border-radius: 18px;
    background: #f1f3f4;
}}

.storage strong {{
    display: block;
    font-size: 20px;
    margin-bottom: 6px;
}}

.main {{
    padding: 28px;
}}

.breadcrumb {{
    color: #5f6368;
    margin-bottom: 8px;
    word-break: break-word;
}}

.main h1 {{
    margin: 0 0 24px;
    font-size: 26px;
}}

.grid {{
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
    gap: 18px;
}}

.file-card,
.folder-card {{
    background: white;
    border: 1px solid #e0e0e0;
    border-radius: 18px;
    padding: 14px;
    min-height: 210px;
    text-decoration: none;
    color: inherit;
    transition: 0.2s;
}}

.file-card:hover,
.folder-card:hover {{
    box-shadow: 0 4px 16px rgba(60,64,67,.18);
    transform: translateY(-2px);
}}

.preview {{
    width: 100%;
    height: 125px;
    object-fit: cover;
    border-radius: 14px;
    margin-bottom: 12px;
    background: #f1f3f4;
}}

.file-icon,
.folder-icon {{
    height: 125px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 48px;
    background: #f1f3f4;
    border-radius: 14px;
    margin-bottom: 12px;
}}

.file-name {{
    font-weight: 700;
    word-break: break-word;
    margin-bottom: 8px;
}}

.file-size {{
    color: #5f6368;
    font-size: 13px;
    margin-bottom: 14px;
}}

.file-actions {{
    display: flex;
    gap: 10px;
    flex-wrap: wrap;
}}

.file-actions a {{
    font-size: 13px;
    text-decoration: none;
    color: #1a73e8;
    font-weight: 600;
}}

.file-actions .delete {{
    color: #d93025;
}}

.empty {{
    grid-column: 1 / -1;
    text-align: center;
    background: white;
    border: 1px dashed #dadce0;
    border-radius: 22px;
    padding: 60px 20px;
    color: #5f6368;
}}

@media (max-width: 760px) {{
    .topbar {{
        padding: 0 14px;
        gap: 10px;
    }}

    .search {{
        display: none;
    }}

    .layout {{
        grid-template-columns: 1fr;
    }}

    .sidebar {{
        border-right: none;
        border-bottom: 1px solid #e0e0e0;
    }}

    .main {{
        padding: 18px;
    }}

    .grid {{
        grid-template-columns: repeat(auto-fill, minmax(145px, 1fr));
    }}
}}
</style>
</head>

<body>
<div class="topbar">
    <div class="logo">MyCloud</div>

    <form class="search" action="/" method="get">
        <input type="hidden" name="folder" value="{folder}">
        <input type="text" name="q" value="{q}" placeholder="Search in this folder">
    </form>

    <div class="status">● Server Online</div>
</div>

<div class="layout">
    <aside class="sidebar">
        <form class="upload-box" action="/upload" method="post" enctype="multipart/form-data">
            <input type="hidden" name="folder" value="{folder}">
            <button class="upload-btn" type="submit">+ Upload File</button>
            <input class="file-input" type="file" name="file" required>
        </form>

        <form class="folder-box" action="/create-folder" method="post">
            <input type="hidden" name="folder" value="{folder}">
            <button class="create-btn" type="submit">+ Create Folder</button>
            <input class="folder-input" type="text" name="folder_name" placeholder="Folder name" required>
        </form>

        <div class="menu">
            <div>My Drive</div>
        </div>

        <div class="storage">
            <strong>{format_size(total_size)}</strong>
            <span>Total storage used</span>
        </div>
    </aside>

    <main class="main">
        <div class="breadcrumb">My Drive / {folder}</div>
        <h1>{Path(folder).name if folder else "My Drive"}</h1>

        <div class="grid">
            {cards}
        </div>
    </main>
</div>
</body>
</html>
""")


@app.post("/upload")
def upload(folder: str = Form(""), file: UploadFile = File(...)):
    current_path = safe_path(folder)
    file_path = current_path / file.filename

    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return RedirectResponse(f"/?folder={urllib.parse.quote(folder)}", status_code=303)


@app.post("/create-folder")
def create_folder(folder: str = Form(""), folder_name: str = Form(...)):
    current_path = safe_path(folder)
    new_folder = current_path / folder_name
    new_folder.mkdir(exist_ok=True)

    return RedirectResponse(f"/?folder={urllib.parse.quote(folder)}", status_code=303)


@app.get("/preview/{file_path:path}")
def preview(file_path: str):
    path = safe_path(file_path)

    if not path.exists() or not path.is_file():
        return {"error": "File not found"}

    return FileResponse(path)


@app.get("/view/{file_path:path}")
def view_image(file_path: str):
    path = safe_path(file_path)

    if not path.exists() or not path.is_file():
        return {"error": "File not found"}

    encoded = urllib.parse.quote(file_path)

    return HTMLResponse(f"""
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{path.name}</title>
<style>
body {{
    margin: 0;
    background: #111;
    color: white;
    font-family: Arial, sans-serif;
}}
.bar {{
    height: 60px;
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 0 18px;
    background: #202124;
}}
.bar a {{
    color: white;
    text-decoration: none;
    font-weight: 700;
}}
.viewer {{
    min-height: calc(100vh - 60px);
    display: grid;
    place-items: center;
    padding: 20px;
}}
.viewer img {{
    max-width: 100%;
    max-height: 82vh;
    border-radius: 12px;
}}
</style>
</head>
<body>
<div class="bar">
    <a href="/">← Back</a>
    <span>{path.name}</span>
    <a href="/download/{encoded}">Download</a>
</div>

<div class="viewer">
    <img src="/preview/{encoded}">
</div>
</body>
</html>
""")


@app.get("/download/{file_path:path}")
def download(file_path: str):
    path = safe_path(file_path)

    if not path.exists() or not path.is_file():
        return {"error": "File not found"}

    return FileResponse(path, filename=path.name)


@app.get("/delete/{file_path:path}")
def delete(file_path: str):
    path = safe_path(file_path)

    parent_folder = ""
    try:
        parent_folder = str(path.parent.relative_to(BASE_DIR))
        if parent_folder == ".":
            parent_folder = ""
    except Exception:
        parent_folder = ""

    if path.exists():
        if path.is_file():
            path.unlink()
        elif path.is_dir():
            shutil.rmtree(path)

    return RedirectResponse(f"/?folder={urllib.parse.quote(parent_folder)}", status_code=303)


@app.get("/health")
def health():
    return {"status": "online", "message": "Ready to upload"}