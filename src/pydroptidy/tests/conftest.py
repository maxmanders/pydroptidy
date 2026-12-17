import pytest
from dropbox.files import FileMetadata, FolderMetadata, ListFolderResult

DROPBOX_ENV = {
    "DROPBOX_APP_KEY": "app-key",
    "DROPBOX_APP_SECRET": "app-secret",
    "DROPBOX_REFRESH_TOKEN": "refresh-token",
}


def file_entry(name):
    return FileMetadata(name=name, path_display=f"/Camera Uploads/{name}")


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
