"""Google Drive publisher for saving daily PGN and JSON match files in the user's Drive."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional


def _load_service_account_info(service_account_env: str) -> dict:
    raw = service_account_env.strip()
    if raw.startswith("{"):
        return json.loads(raw)
    return json.loads(Path(raw).read_text(encoding="utf-8"))


class GoogleDrivePublisher:
    """Uploads daily PGNs, JSONs, and summaries into a structured Google Drive folder."""

    def __init__(
        self,
        root_folder_id: Optional[str] = None,
        service_account_json: Optional[str] = None,
    ) -> None:
        self.root_folder_id = root_folder_id or os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
        self.service_account_json = service_account_json or os.getenv(
            "GOOGLE_SERVICE_ACCOUNT_JSON", ""
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.root_folder_id and self.service_account_json)

    def _build_service(self):
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        info = _load_service_account_info(self.service_account_json)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/drive.file"]
        )
        return build("drive", "v3", credentials=creds, cache_discovery=False)

    def _get_or_create_folder(self, service, name: str, parent_id: str) -> str:
        query = (
            f"name = '{name}' and mimeType = 'application/vnd.google-apps.folder' "
            f"and '{parent_id}' in parents and trashed = false"
        )
        resp = service.files().list(q=query, fields="files(id, name)").execute()
        files = resp.get("files", [])
        if files:
            return files[0]["id"]

        metadata = {
            "name": name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [parent_id],
        }
        folder = service.files().create(body=metadata, fields="id").execute()
        return folder["id"]

    def _upload_or_update_file(self, service, local_path: Path, parent_id: str, mime_type: str) -> str:
        from googleapiclient.http import MediaFileUpload

        query = f"name = '{local_path.name}' and '{parent_id}' in parents and trashed = false"
        resp = service.files().list(q=query, fields="files(id)").execute()
        files = resp.get("files", [])
        media = MediaFileUpload(str(local_path), mimetype=mime_type, resumable=False)

        if files:
            file_id = files[0]["id"]
            service.files().update(fileId=file_id, media_body=media).execute()
            return file_id

        metadata = {"name": local_path.name, "parents": [parent_id]}
        created = service.files().create(body=metadata, media_body=media, fields="id").execute()
        return created["id"]

    def publish_day(self, date_str: str, day_games_dir: str | Path, site_data_path: str | Path) -> dict:
        """Upload all PGN/JSON files from a day's run plus latest site_data.json to Google Drive."""
        if not self.is_configured:
            return {"status": "skipped", "reason": "Google Drive env vars not set"}

        service = self._build_service()
        games_folder_id = self._get_or_create_folder(service, "games", self.root_folder_id)
        day_folder_id = self._get_or_create_folder(service, date_str, games_folder_id)

        uploaded = []
        day_dir = Path(day_games_dir)
        for path in sorted(day_dir.iterdir()):
            if not path.is_file():
                continue
            mime = "application/json" if path.suffix == ".json" else "text/plain"
            fid = self._upload_or_update_file(service, path, day_folder_id, mime)
            uploaded.append({"file": path.name, "id": fid})

        site_path = Path(site_data_path)
        if site_path.exists():
            fid = self._upload_or_update_file(service, site_path, self.root_folder_id, "application/json")
            uploaded.append({"file": site_path.name, "id": fid})

        return {"status": "uploaded", "count": len(uploaded), "files": uploaded}
