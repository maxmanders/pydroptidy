import json

import pytest

from pydroptidy.lambdas import tidy as tidy_lambda

SECRET_ID = "arn:aws:secretsmanager:eu-west-1:123456789012:secret:pydroptidy/dropbox-AbCdEf"


@pytest.fixture
def secret_env(monkeypatch):
    monkeypatch.setenv("DROPBOX_SECRET_ID", SECRET_ID)
    monkeypatch.delenv("DRY_RUN", raising=False)


@pytest.fixture
def secretsmanager(mocker):
    client = mocker.patch.object(tidy_lambda.boto3, "client").return_value
    client.get_secret_value.return_value = {
        "SecretString": json.dumps(
            {"app_key": "app-key", "app_secret": "app-secret", "refresh_token": "refresh-token"},
        ),
    }
    return client


@pytest.fixture
def dropbox_client(mocker):
    return mocker.patch.object(tidy_lambda.dropbox, "Dropbox").return_value


@pytest.fixture
def run_tidy(mocker):
    return mocker.patch.object(tidy_lambda.tidy, "tidy", return_value=0)


def test_raises_without_secret_id(monkeypatch, secretsmanager, run_tidy):
    monkeypatch.delenv("DROPBOX_SECRET_ID", raising=False)

    with pytest.raises(RuntimeError, match="DROPBOX_SECRET_ID"):
        tidy_lambda.lambda_handler({}, None)

    secretsmanager.get_secret_value.assert_not_called()
    run_tidy.assert_not_called()


def test_tidies_uploads_folder(secret_env, secretsmanager, dropbox_client, run_tidy):
    tidy_lambda.lambda_handler({}, None)

    tidy_lambda.boto3.client.assert_called_once_with("secretsmanager")
    secretsmanager.get_secret_value.assert_called_once_with(SecretId=SECRET_ID)
    tidy_lambda.dropbox.Dropbox.assert_called_once_with(
        app_key="app-key",
        app_secret="app-secret",
        oauth2_refresh_token="refresh-token",
    )
    dropbox_client.files_list_folder.assert_called_once_with(path="/Camera Uploads")
    run_tidy.assert_called_once_with(dropbox_client, dropbox_client.files_list_folder.return_value, False)


def test_raises_when_moves_fail(secret_env, secretsmanager, dropbox_client, run_tidy):
    run_tidy.return_value = 2

    with pytest.raises(RuntimeError, match="Unable to move 2 file"):
        tidy_lambda.lambda_handler({}, None)


@pytest.mark.parametrize(
    ("value", "expected"),
    [("true", True), ("1", True), ("t", True), ("True", True), ("false", False), ("0", False), ("no", False)],
)
def test_dry_run_from_environment(monkeypatch, secret_env, secretsmanager, dropbox_client, run_tidy, value, expected):
    monkeypatch.setenv("DRY_RUN", value)

    tidy_lambda.lambda_handler({}, None)

    assert run_tidy.call_args.args[2] is expected


def test_sets_up_logging(mocker, secret_env, secretsmanager, dropbox_client, run_tidy):
    setup_logging = mocker.patch.object(tidy_lambda.log_config, "setup_logging")

    tidy_lambda.lambda_handler({}, None)

    setup_logging.assert_called_once_with()
