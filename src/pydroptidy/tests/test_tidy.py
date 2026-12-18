import logging
from datetime import datetime

import dropbox
import pytest
from dropbox.files import FileMetadata, MediaInfo

from pydroptidy import tidy
from pydroptidy.tests.conftest import file_entry, folder_entry, list_result, photo_metadata


def test_moves_file_into_month_folder(mocker):
    client = mocker.Mock()

    failures = tidy.process(client, list_result([file_entry("2024-05-17 10.32.01.jpg")]), dry_run=False)

    assert failures == 0
    client.files_move_v2.assert_called_once_with(
        "/Camera Uploads/2024-05-17 10.32.01.jpg",
        "/Camera Uploads/2024-05/2024-05-17 10.32.01.jpg",
    )


def test_skips_folders(mocker):
    client = mocker.Mock()

    tidy.process(client, list_result([folder_entry("2024-05")]), dry_run=False)

    client.files_move_v2.assert_not_called()


def test_moves_undated_file_by_when_it_was_taken(mocker):
    client = mocker.Mock()
    client.files_get_metadata.return_value = photo_metadata(time_taken=datetime(2023, 8, 9, 18, 30, 0))

    tidy.process(client, list_result([file_entry("IMG_0001.JPG")]), dry_run=False)

    client.files_get_metadata.assert_called_once_with("/camera uploads/img_0001.jpg", include_media_info=True)
    client.files_move_v2.assert_called_once_with(
        "/Camera Uploads/IMG_0001.JPG",
        "/Camera Uploads/2023-08/IMG_0001.JPG",
    )


@pytest.mark.parametrize(
    "metadata",
    [
        photo_metadata(time_taken=None),
        FileMetadata(name="photo.jpg", media_info=MediaInfo.pending),
        FileMetadata(name="photo.jpg"),
    ],
    ids=["no time taken", "media info pending", "no media info"],
)
def test_moves_undated_file_by_when_it_was_modified(mocker, metadata):
    client = mocker.Mock()
    client.files_get_metadata.return_value = metadata

    tidy.process(client, list_result([file_entry("IMG_0001.JPG", datetime(2022, 3, 4))]), dry_run=False)

    client.files_move_v2.assert_called_once_with(
        "/Camera Uploads/IMG_0001.JPG",
        "/Camera Uploads/2022-03/IMG_0001.JPG",
    )


def test_falls_back_to_when_modified_if_media_info_fails(mocker, caplog):
    client = mocker.Mock()
    client.files_get_metadata.side_effect = dropbox.exceptions.ApiError("request-id", "error", None, None)

    with caplog.at_level(logging.WARNING, logger="pydroptidy.tidy"):
        tidy.process(client, list_result([file_entry("IMG_0001.JPG", datetime(2022, 3, 4))]), dry_run=False)

    assert "Unable to read media info for '/Camera Uploads/IMG_0001.JPG'" in caplog.text
    client.files_move_v2.assert_called_once_with(
        "/Camera Uploads/IMG_0001.JPG",
        "/Camera Uploads/2022-03/IMG_0001.JPG",
    )


def test_dated_files_dont_need_media_info(mocker):
    client = mocker.Mock()

    tidy.process(client, list_result([file_entry("2024-05-17 10.32.01.jpg")]), dry_run=False)

    client.files_get_metadata.assert_not_called()


def test_dry_run_does_not_move(mocker):
    client = mocker.Mock()

    tidy.process(client, list_result([file_entry("2024-05-17 10.32.01.jpg")]), dry_run=True)

    client.files_move_v2.assert_not_called()


def test_move_failure_is_logged_and_processing_continues(mocker, caplog):
    client = mocker.Mock()
    client.files_move_v2.side_effect = [
        dropbox.exceptions.ApiError("request-id", "error", None, None),
        None,
    ]
    entries = [file_entry("2024-05-17 10.32.01.jpg"), file_entry("2024-06-01 08.00.00.jpg")]

    with caplog.at_level(logging.WARNING, logger="pydroptidy.tidy"):
        failures = tidy.process(client, list_result(entries), dry_run=False)

    assert failures == 1
    assert client.files_move_v2.call_count == 2
    assert "Unable to move '/Camera Uploads/2024-05-17 10.32.01.jpg'" in caplog.text


def test_tidy_follows_pagination(mocker):
    client = mocker.Mock()
    first_page = list_result([file_entry("2024-05-17 10.32.01.jpg")], has_more=True, cursor="next-page")
    client.files_list_folder_continue.return_value = list_result([file_entry("2024-06-01 08.00.00.jpg")])

    tidy.tidy(client, first_page, dry_run=False)

    client.files_list_folder_continue.assert_called_once_with("next-page")
    assert [c.args[1] for c in client.files_move_v2.call_args_list] == [
        "/Camera Uploads/2024-05/2024-05-17 10.32.01.jpg",
        "/Camera Uploads/2024-06/2024-06-01 08.00.00.jpg",
    ]


def test_tidy_counts_failures_across_pages(mocker):
    client = mocker.Mock()
    client.files_move_v2.side_effect = dropbox.exceptions.ApiError("request-id", "error", None, None)
    first_page = list_result([file_entry("2024-05-17 10.32.01.jpg")], has_more=True, cursor="next-page")
    client.files_list_folder_continue.return_value = list_result([file_entry("2024-06-01 08.00.00.jpg")])

    assert tidy.tidy(client, first_page, dry_run=False) == 2


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("2024-05-17 10.32.01.jpg", "2024-05"),
        ("2024-05-17 10.32.01-1.jpg", "2024-05"),
        ("2024-05-17.png", "2024-05"),
        ("Screenshot 2024-05-17 at 10.32.01.png", "2024-05"),
        ("2024-02-29 08.00.00.heic", "2024-02"),
        ("IMG_1234.JPG", None),
        ("1234-99.jpg", None),
        ("2024-05.jpg", None),
        ("2024-13-01 10.00.00.jpg", None),
        ("2023-02-29 10.00.00.jpg", None),
        ("12024-05-17 10.00.00.jpg", None),
        ("2024-05-170.jpg", None),
        ("2024-02-31 then 2024-03-01.jpg", "2024-03"),
    ],
)
def test_target_folder(name, expected):
    assert tidy.target_folder(name) == expected
