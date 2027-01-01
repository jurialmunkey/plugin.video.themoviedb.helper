from jurialmunkey.ftools import cached_property
from tmdbhelper.lib.addon.plugin import get_infolabel


class SkinSettings:
    """
    TMDbHelper skin settings read together in one infolabel call in place of a getCondVisibility call for each
    Kodi only adds the marker of a setting when it is enabled, so the result is checked for markers not localised values
    Values are read on first use so a new instance is made to read them again
    """

    prefix = 'TMDbHelper'
    names = (
        'Service',
        'UseLocalWidgetContainer',
        'ForceWidgetContainer',
        'DisableRatings',
        'DisableArtwork',
        'DisableExtendedProperties',
        'EnableTranslationProperties',
        'DisablePVR',
        'EnableCrop',
        'EnableBlur',
        'EnableDesaturate',
        'EnableColors',
        'EnableCurrentWindowImages',
    )

    @staticmethod
    def get_marker(name):
        return f'|{name}='

    @cached_property
    def label(self):
        return self.get_label()

    def get_label(self):
        return ''.join(
            f'$INFO[Skin.HasSetting({self.prefix}.{name}),{self.get_marker(name)}]'
            for name in self.names
        )

    @cached_property
    def result(self):
        return self.get_result()

    def get_result(self):
        return get_infolabel(self.label)

    @cached_property
    def enabled(self):
        return self.get_enabled()

    def get_enabled(self):
        return frozenset(
            name
            for name in self.names
            if self.get_marker(name) in self.result
        )

    def is_enabled(self, name):
        return name in self.enabled


class SkinSettingsGetter:
    """
    Provides skin_settings, read again for each access by default
    Subclasses override get_skin_settings() to share an instance that has already been read
    """

    @property
    def skin_settings(self):
        return self.get_skin_settings()

    @staticmethod
    def get_skin_settings():
        return SkinSettings()
