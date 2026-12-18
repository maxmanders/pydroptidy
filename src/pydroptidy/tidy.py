import logging
import re
from datetime import datetime

import dropbox

from pydroptidy import settings

LOG = logging.getLogger(__name__)

# Camera Uploads names files after when they were taken, e.g. "2024-05-17 10.32.01.jpg"
DATE_PATTERN = re.compile(r"(?<!\d)(\d{4}-\d{2}-\d{2})(?!\d)")


def target_folder(name):
    """
    Return the YYYY-MM folder for the first real date in a file name, or None if it doesn't have one
    """
    for match in DATE_PATTERN.finditer(name):
        try:
            datetime.strptime(match[1], "%Y-%m-%d")
        except ValueError:
            continue
        return match[1][:7]
    return None


def tidy(dropbox_client, list_folder_result, dry_run):
    """
    Tidy every page of list_folder_result, returning how many moves failed
    """
    failures = 0

    while True:
        failures += process(dropbox_client, list_folder_result, dry_run)
        if list_folder_result.has_more:
            list_folder_result = dropbox_client.files_list_folder_continue(list_folder_result.cursor)
        else:
            break

    return failures


def process(dropbox_client, list_folder_result, dry_run):
    failures = 0

    for entry in list_folder_result.entries:
        LOG.info(f"Considering '{entry.path_display}'")

        if isinstance(entry, dropbox.files.FolderMetadata):
            LOG.info(f"Skipping folder '{entry.path_display}'")
            continue

        folder = target_folder(entry.name)

        if folder is None:
            LOG.info(f"Cannot extract target folder name from '{entry.path_display}'")
            continue

        new_path = f"{settings.UPLOADS_FOLDER}/{folder}/{entry.name}"

        LOG.info(f"Moving '{entry.path_display}' to '{new_path}'")

        if not dry_run:
            try:
                dropbox_client.files_move_v2(entry.path_display, new_path)
            except dropbox.exceptions.ApiError:
                LOG.warning(f"Unable to move '{entry.path_display}' to '{new_path}', skipping")
                failures += 1

    return failures
