import pytest

from pydroptidy.lambdas import tidy as tidy_lambda


@pytest.fixture
def dropbox_client(mocker):
    return mocker.patch.object(tidy_lambda.dropbox, "Dropbox").return_value


@pytest.fixture
def run_tidy(mocker):
    return mocker.patch.object(tidy_lambda.tidy, "tidy")


def test_exits_without_dropbox_credentials(no_dropbox_env, run_tidy):
    with pytest.raises(SystemExit):
        tidy_lambda.lambda_handler({}, None)

    run_tidy.assert_not_called()


def test_tidies_uploads_folder(dropbox_env, dropbox_client, run_tidy):
    tidy_lambda.lambda_handler({}, None)

    tidy_lambda.dropbox.Dropbox.assert_called_once_with(
        app_key="app-key",
        app_secret="app-secret",
        oauth2_refresh_token="refresh-token",
    )
    dropbox_client.files_list_folder.assert_called_once_with(path="/Camera Uploads")
    run_tidy.assert_called_once_with(dropbox_client, dropbox_client.files_list_folder.return_value, False)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("true", True), ("1", True), ("t", True), ("True", True), ("false", False), ("0", False), ("no", False)],
)
def test_dry_run_from_environment(monkeypatch, dropbox_env, dropbox_client, run_tidy, value, expected):
    monkeypatch.setenv("DRY_RUN", value)

    tidy_lambda.lambda_handler({}, None)

    assert run_tidy.call_args.args[2] is expected
