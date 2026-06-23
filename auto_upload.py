import time
import requests
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

WATCH_FOLDER = Path("watch_folder")
SERVER_URL = "http://127.0.0.1:8000/upload"
TARGET_FOLDER = ""

WATCH_FOLDER.mkdir(exist_ok=True)


def upload_file(file_path):
    if not file_path.is_file():
        return

    time.sleep(1)

    try:
        with open(file_path, "rb") as f:
            files = {
                "file": (file_path.name, f)
            }
            data = {
                "folder": TARGET_FOLDER
            }

            response = requests.post(
                SERVER_URL,
                files=files,
                data=data,
                timeout=60
            )

        if response.status_code in [200, 303]:
            print(f"Uploaded: {file_path.name}")
        else:
            print(f"Failed: {file_path.name} | {response.status_code}")

    except Exception as e:
        print(f"Upload error: {file_path.name} | {e}")


class AutoUploadHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            upload_file(Path(event.src_path))

    def on_modified(self, event):
        if not event.is_directory:
            upload_file(Path(event.src_path))


if __name__ == "__main__":
    print("Auto upload started...")
    print(f"Watching: {WATCH_FOLDER.resolve()}")

    observer = Observer()
    observer.schedule(
        AutoUploadHandler(),
        str(WATCH_FOLDER),
        recursive=False
    )

    observer.start()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        observer.stop()

    observer.join()