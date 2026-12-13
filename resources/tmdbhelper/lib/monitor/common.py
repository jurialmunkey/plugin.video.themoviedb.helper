from threading import Lock
from jurialmunkey.ftools import cached_property
from tmdbhelper.lib.addon.logger import kodi_try_except
from tmdbhelper.lib.addon.plugin import get_setting
from tmdbhelper.lib.api.contains import CommonContainerAPIs
from tmdbhelper.lib.monitor.ratings import MonitorPartialRatings
from jurialmunkey.window import WindowPropertySetter
from tmdbhelper.lib.monitor.skinsettings import SkinSettingsGetter


class CommonMonitorDetails(CommonContainerAPIs):
    @cached_property
    def lidc(self):
        from tmdbhelper.lib.items.database.listitem import ListItemDetails
        lidc = ListItemDetails(self)
        lidc.cache_refresh = None
        lidc.cache_translations = False
        lidc.extendedinfo = True
        lidc.parent_params = {}
        return lidc

    @kodi_try_except('lib.monitor.common get_tmdb_id')
    def get_tmdb_id(self, tmdb_type, imdb_id=None, query=None, year=None, episode_year=None):
        return self.query_database.get_tmdb_id(
            tmdb_type=tmdb_type,
            imdb_id=imdb_id if imdb_id and imdb_id.startswith('tt') else None,
            query=query,
            year=year,
            episode_year=episode_year,
        )

    @kodi_try_except('lib.monitor.common get_tmdb_id_multi')
    def get_tmdb_id_multi(self, tmdb_type=None, imdb_id=None, query=None, year=None, episode_year=None):
        return self.query_database.get_tmdb_id(
            tmdb_type=tmdb_type,
            imdb_id=imdb_id if imdb_id and imdb_id.startswith('tt') else None,
            query=query,
            year=year,
            episode_year=episode_year,
            use_multisearch=True
        )

    @kodi_try_except('lib.monitor.common get_tmdb_id_parent')
    def get_tmdb_id_parent(self, tmdb_id, item_type, season=None, episode=None, imdb_id=None, tvdb_id=None):
        if item_type != 'episode':
            return tmdb_id
        return self.query_database.get_episode_parent_id(
            tmdb_id=tmdb_id,
            season=season,
            episode=episode,
            imdb_id=imdb_id,
            tvdb_id=tvdb_id,
        )

    @kodi_try_except('lib.monitor.common get_identifier_details')
    def get_identifier_details(self, identifier):
        return self.query_database.get_identifier(identifier)

    @kodi_try_except('lib.monitor.common set_identifier_details')
    def set_identifier_details(self, identifier, tmdb_id, tmdb_type):
        return self.query_database.set_identifier(identifier, tmdb_id, tmdb_type)

    @kodi_try_except('lib.monitor.common del_identifier_details')
    def del_identifier_details(self, identifier):
        return self.query_database.del_identifier(identifier)

    @property
    def is_ratings_enabled(self):
        if not get_setting('use_online_ratings'):
            return False
        return not self.skin_settings.is_enabled('DisableRatings')

    @property
    def ratings_mode(self):
        """Details requests prewarm ratings in the item detail service for get_partial_ratings()."""
        return 'prewarm' if self.is_ratings_enabled else None

    def get_partial_ratings(self, tmdb_type, tmdb_id, season=None, episode=None, is_current=None):
        return MonitorPartialRatings(self.lidc, tmdb_type, tmdb_id, season, episode, is_current)


class CommonMonitorItem:
    """
    Window properties of one item, which follow those of the previous item in the same chain
    Values that the previous item already set are not written again, so each chain must own its keys:
    no other chain or writer may set or clear them while the chain is in use
    """

    def __init__(self, common_monitor_functions_instance, item, previous_item_instance=None):
        self.common_monitor_functions_instance = common_monitor_functions_instance
        self.previous_values = self.get_previous_values(previous_item_instance)  # Keep values only so instances do not chain
        self.values = {}
        self.item = item

    @staticmethod
    def get_previous_values(previous_item_instance):
        try:
            return previous_item_instance.values
        except AttributeError:  # No previous item since the properties were cleared
            return {}

    @property
    def properties(self):
        return self.values.keys()

    def set_single_property(self, key, dictionary):
        if not isinstance(dictionary, dict):
            return
        if key not in dictionary:
            return
        if dictionary[key] in (None, ''):
            return
        self.update_property(key, dictionary[key])

    def is_unchanged_property(self, key, value):
        return self.previous_values.get(key) == value

    def update_property(self, key, value):
        value = f'{value}'
        self.values[key] = value
        if self.is_unchanged_property(key, value):
            return
        self.common_monitor_functions_instance.set_property(key, value)

    def set_property(self, key, value):
        if key in self.values:
            return
        self.update_property(key, value)

    def clear_property(self, key):
        self.common_monitor_functions_instance.clear_property(key)
        self.values.pop(key, None)

    @cached_property
    def cast(self):
        return self.item.get('cast') or []

    @cached_property
    def art(self):
        return self.item.get('art') or {}

    @cached_property
    def ratings(self):
        return self.item.get('ratings') or {}

    @cached_property
    def infolabels(self):
        infolabels = self.item.get('infolabels') or {}
        return infolabels

    @cached_property
    def infoproperties(self):
        return self.item.get('infoproperties') or {}

    @cached_property
    def unique_ids(self):  # TODO: DOUBLE CHECK CORRECT?
        return self.item.get('unique_ids') or {}

    @cached_property
    def duration(self):
        return self.infolabels.get('duration')

    @cached_property
    def premiered(self):
        return self.infolabels.get('premiered')

    def set_info_properties(self, dictionary: dict, affix=None):
        if not dictionary:
            return

        if not isinstance(dictionary, dict):
            return

        for k, v in dictionary.items():
            if v is None:
                continue

            if affix:
                k = f'{k}_{affix}'

            if isinstance(v, list):
                self.set_property(k, ' / '.join(v))
                continue

            if isinstance(v, dict):
                continue

            self.set_property(k, v)

    def set_rating_property(self):
        rating = self.infolabels.get('rating')
        if rating is None:
            return
        self.set_property('rating', f'{rating:.1f}')

    def set_properties(self):
        self.set_info_properties(self.art)
        self.set_info_properties(self.unique_ids, affix='id')
        self.set_single_property('premiered', self.infoproperties)  # Set Premiered first from infoproperties to ensure correct formatting for shortdate
        self.set_rating_property()
        self.set_info_properties(self.infolabels)
        self.set_info_properties(self.infoproperties)

    def clear_properties(self, ignore_keys=None):
        for k in self.properties - (ignore_keys or set()):
            self.clear_property(k)


class CommonMonitorFunctions(SkinSettingsGetter, WindowPropertySetter, CommonMonitorDetails):
    def __init__(self):
        self.cur_item_instance = None
        self.pre_item_instance = None
        self.cur_ratings_item_instance = None
        self.pre_ratings_item_instance = None
        self.ratings_lock = Lock()  # Ratings are set from their own thread but cleared with the item
        self.property_prefix = 'ListItem'
        super().__init__()

    def clear_property(self, key):
        key = f'{self.property_prefix}.{key}'
        self.remove_property(key)

    def set_property(self, key, value):
        key = f'{self.property_prefix}.{key}'
        if value is None:
            self.remove_property(key)
            return
        self.get_property(key, set_property=f'{value}')

    @kodi_try_except('lib.monitor.common set_properties')
    def set_properties(self, item):
        self.pre_item_instance = self.cur_item_instance
        self.cur_item_instance = CommonMonitorItem(self, item, self.pre_item_instance)
        self.cur_item_instance.set_properties()
        if not self.pre_item_instance:
            return
        self.pre_item_instance.clear_properties(ignore_keys=self.cur_item_instance.properties)

    @kodi_try_except('lib.monitor.common set_ratings_properties')
    def set_ratings_properties(self, item):
        with self.ratings_lock:
            self.pre_ratings_item_instance = self.cur_ratings_item_instance
            self.cur_ratings_item_instance = CommonMonitorItem(self, item, self.pre_ratings_item_instance)
            self.cur_ratings_item_instance.set_info_properties(self.cur_ratings_item_instance.ratings)
            if not self.pre_ratings_item_instance:
                return
            self.pre_ratings_item_instance.clear_properties(ignore_keys=self.cur_ratings_item_instance.properties)

    @kodi_try_except('lib.monitor.common clear_properties')
    def clear_properties(self):
        if self.cur_item_instance:
            self.cur_item_instance.clear_properties()
            self.cur_item_instance = None
            self.pre_item_instance = None

        with self.ratings_lock:
            if self.cur_ratings_item_instance:
                self.cur_ratings_item_instance.clear_properties()
                self.cur_ratings_item_instance = None
                self.pre_ratings_item_instance = None
