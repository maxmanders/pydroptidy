import logging
import re

import dropbox

from pydroptidy import settings

LOG = logging.getLogger(__name__)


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

        folder_matches = re.search(r"([0-9]{4}\-[0-9]{2})", entry.path_display)

        if folder_matches is None:
            LOG.info(f"Cannot extract target folder name from '{entry.path_display}'")
            continue

        folder = folder_matches[0]
        new_folder = f"{settings.UPLOADS_FOLDER}/{folder}"
        new_path = "{}/{}".format(new_folder, entry.path_display.split("/")[-1:][0])

        LOG.info(f"Moving '{entry.path_display}' to '{new_path}'")

        if not dry_run:
            try:
                dropbox_client.files_move_v2(entry.path_display, new_path)
            except dropbox.exceptions.ApiError:
                LOG.warning(f"Unable to move '{entry.path_display}' to '{new_path}', skipping")
                failures += 1

    return failures
