import logging

import dropbox
import pytest

from pydroptidy import tidy
from pydroptidy.tests.conftest import file_entry, folder_entry, list_result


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


def test_skips_files_without_a_date(mocker):
    client = mocker.Mock()

    tidy.process(client, list_result([file_entry("IMG_0001.jpg")]), dry_run=False)

    client.files_move_v2.assert_not_called()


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
