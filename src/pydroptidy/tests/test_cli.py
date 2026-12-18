import pytest
from click.testing import CliRunner

from pydroptidy import cli


@pytest.fixture
def dropbox_client(mocker):
    return mocker.patch.object(cli.dropbox, "Dropbox").return_value


@pytest.fixture
def run_tidy(mocker):
    return mocker.patch.object(cli.tidy, "tidy", return_value=0)


def test_exits_without_dropbox_credentials(no_dropbox_env, run_tidy):
    result = CliRunner().invoke(cli.run, [])

    assert result.exit_code == 1
    assert "Set the Dropbox APP_KEY" in result.output
    run_tidy.assert_not_called()


def test_tidies_uploads_folder(dropbox_env, dropbox_client, run_tidy):
    result = CliRunner().invoke(cli.run, [])

    assert result.exit_code == 0
    dropbox_client.users_get_current_account.assert_called_once_with()
    dropbox_client.files_list_folder.assert_called_once_with(path="/Camera Uploads")
    run_tidy.assert_called_once_with(dropbox_client, dropbox_client.files_list_folder.return_value, False)


@pytest.mark.parametrize(
    ("args", "env", "expected"),
    [
        (["--dry-run"], {}, True),
        (["--no-dry-run"], {}, False),
        ([], {"DRY_RUN": "true"}, True),
        (["--no-dry-run"], {"DRY_RUN": "true"}, False),
    ],
)
def test_dry_run_from_flag_or_environment(dropbox_env, dropbox_client, run_tidy, args, env, expected):
    result = CliRunner().invoke(cli.run, args, env=env)

    assert result.exit_code == 0
    assert run_tidy.call_args.args[2] is expected


def test_exits_when_moves_fail(dropbox_env, dropbox_client, run_tidy):
    run_tidy.return_value = 2

    result = CliRunner().invoke(cli.run, [])

    assert result.exit_code == 1
    assert "Unable to move 2 file(s)" in result.output


def test_sets_up_logging(mocker, dropbox_env, dropbox_client, run_tidy):
    setup_logging = mocker.patch.object(cli.log_config, "setup_logging")

    CliRunner().invoke(cli.run, [])

    setup_logging.assert_called_once_with()
