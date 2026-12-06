from jurialmunkey.ftools import cached_property
from tmdbhelper.lib.addon.consts import COOLDOWN_EXPIRY


TABLE = 'cooldown'


class FindQueriesDatabaseCooldownItem:
    """Cooldown for an online lookup that succeeded without results.
    Subclasses set namespace so different lookups use separate keys."""

    namespace = ''
    expiry_length = COOLDOWN_EXPIRY

    def __init__(self, parent, cooldown_keys):
        self.parent = parent
        self.cooldown_keys = cooldown_keys

    @property
    def access(self):
        return self.parent.access

    @cached_property
    def item_id(self):
        return self.get_item_id()

    def get_item_id(self):
        return '.'.join(map(str, (self.namespace, *self.cooldown_keys)))

    @cached_property
    def expiry(self):
        return self.get_expiry()

    def get_expiry(self):
        with self.parent.session():
            return self.access.get_cached(TABLE, self.item_id, 'expiry')

    @property
    def is_expired(self):
        return self.parent.current_time >= self.expiry

    @property
    def is_active(self):
        if not self.expiry:
            return False
        if not self.is_expired:
            return True
        self.delete()
        return False

    @property
    def new_expiry(self):
        return self.parent.current_time + self.expiry_length

    def set(self):
        with self.parent.transaction():
            self.access.set_cached(TABLE, self.item_id, 'expiry', self.new_expiry)

    def delete(self):
        with self.parent.transaction():
            self.access.del_cached(TABLE, self.item_id, children=False)


class TMDbIDCooldown(FindQueriesDatabaseCooldownItem):
    namespace = 'tmdb_id'


class FindQueriesDatabaseCooldown:
    cooldown_columns = {
        'id': {
            'data': 'TEXT PRIMARY KEY',
        },
        'expiry': {
            'data': 'INTEGER',
        },
    }
