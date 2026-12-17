try:
    from pydroptidy.settings.local import *  # noqa: F403
except ImportError:
    from pydroptidy.settings.base import *  # noqa: F403
