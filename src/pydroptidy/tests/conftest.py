from datetime import datetime

import pytest
from dropbox.files import FileMetadata, FolderMetadata, ListFolderResult, MediaInfo, PhotoMetadata

DROPBOX_ENV = {
    "DROPBOX_APP_KEY": "app-key",
    "DROPBOX_APP_SECRET": "app-secret",
    "DROPBOX_REFRESH_TOKEN": "refresh-token",
}


def file_entry(name, client_modified=datetime(2024, 1, 1, 12, 0, 0)):
    path = f"/Camera Uploads/{name}"
    return FileMetadata(name=name, path_display=path, path_lower=path.lower(), client_modified=client_modified)


def photo_metadata(time_taken=None):
    """
    files_get_metadata's result for a photo, with media info
    """
    return FileMetadata(name="photo.jpg", media_info=MediaInfo.metadata(PhotoMetadata(time_taken=time_taken)))


def folder_entry(name):
    return FolderMetadata(name=name, path_display=f"/Camera Uploads/{name}")


def list_result(entries, has_more=False, cursor="cursor"):
    return ListFolderResult(entries=entries, has_more=has_more, cursor=cursor)


@pytest.fixture
def dropbox_env(monkeypatch):
    for name, value in DROPBOX_ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("DRY_RUN", raising=False)


@pytest.fixture
def no_dropbox_env(monkeypatch):
    for name in DROPBOX_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv("DRY_RUN", raising=False)
