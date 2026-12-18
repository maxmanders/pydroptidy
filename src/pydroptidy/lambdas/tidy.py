import json
import logging
import os

import boto3
import dropbox

from pydroptidy import log_config, settings, tidy

LOG = logging.getLogger(__name__)


def get_dropbox_credentials():
    """
    Read the Dropbox app_key, app_secret and refresh_token from the Secrets Manager secret named by DROPBOX_SECRET_ID
    """
    secret_id = os.getenv("DROPBOX_SECRET_ID", None)
    if secret_id is None:
        raise RuntimeError("Set DROPBOX_SECRET_ID to the Secrets Manager secret holding the Dropbox credentials")

    secret = boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)
    return json.loads(secret["SecretString"])


def lambda_handler(event, context):
    log_config.setup_logging()
    credentials = get_dropbox_credentials()

    DRY_RUN = os.getenv("DRY_RUN", "False").lower() in ("true", "1", "t")
    dropbox_client = dropbox.Dropbox(
        app_key=credentials["app_key"],
        app_secret=credentials["app_secret"],
        oauth2_refresh_token=credentials["refresh_token"],
    )
    uploads = dropbox_client.files_list_folder(path=settings.UPLOADS_FOLDER)

    failures = tidy.tidy(dropbox_client, uploads, DRY_RUN)
    if failures:
        # Fail the invocation so the Lambda Errors metric and its alarm pick it up
        raise RuntimeError(f"Unable to move {failures} file(s), see the warnings above")
