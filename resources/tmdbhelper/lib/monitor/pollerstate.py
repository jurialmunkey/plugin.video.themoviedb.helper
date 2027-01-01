import xbmcgui
from jurialmunkey.ftools import cached_property
from jurialmunkey.parser import try_int
from jurialmunkey.window import DIALOG_ID_EXCLUDELIST
from tmdbhelper.lib.addon.plugin import get_condvisibility
from tmdbhelper.lib.monitor.skinsettings import SkinSettings
import tmdbhelper.lib.monitor.utils as monitor_utils


CV_SCROLLING = "Container.Scrolling"

CV_RECOMMENDATIONS_ACTIVE = "Window.IsActive(script-tmdbhelper-recommendations.xml)"

LISTITEM_WINDOW_IDS = (
    12003,  # movieinformation
    12001,  # musicinformation
    10135,  # songinformation
    10146,  # addoninformation
    10600,  # pvrguideinfo
    10700,  # tvchannels
    10702,  # tvguide
)


class PollerWindowState:
    """
    Window state read once for a poll tick and shared by the checks of that tick
    Each value takes the GUI lock when first read so a new instance is made for each tick
    """

    def __init__(self, home_window):
        self.home_window = home_window

    @cached_property
    def dialog_window_id(self):
        return self.get_dialog_window_id()

    @staticmethod
    def get_dialog_window_id():
        return xbmcgui.getCurrentWindowDialogId()

    @cached_property
    def base_window_id(self):
        return self.get_base_window_id()

    @staticmethod
    def get_base_window_id():
        return xbmcgui.getCurrentWindowId()

    @cached_property
    def current_window_id(self):
        return self.get_current_window_id()

    def get_current_window_id(self):
        if self.dialog_window_id in DIALOG_ID_EXCLUDELIST:
            return self.base_window_id
        return self.dialog_window_id

    @cached_property
    def skin_settings(self):
        return self.get_skin_settings()

    @staticmethod
    def get_skin_settings():
        return SkinSettings()

    @cached_property
    def is_scrolling(self):
        return self.get_is_scrolling()

    @staticmethod
    def get_is_scrolling():
        return get_condvisibility(CV_SCROLLING)

    @cached_property
    def is_local_widget_container(self):
        return self.get_is_local_widget_container()

    def get_is_local_widget_container(self):
        return self.skin_settings.is_enabled('UseLocalWidgetContainer')

    @cached_property
    def widget_window(self):
        return self.get_widget_window()

    def get_widget_window(self):
        if not self.is_local_widget_container:
            return self.home_window
        return xbmcgui.Window(self.current_window_id)

    @cached_property
    def widget_container(self):
        return self.get_widget_container()

    def get_widget_container(self):
        try:
            return try_int(self.widget_window.getProperty('TMDbHelper.WidgetContainer'))
        except RuntimeError:  # Window closed between reading its id and fetching it
            return

    @cached_property
    def is_listitem_window(self):
        return self.get_is_listitem_window()

    def get_is_listitem_window(self):
        if self.current_window_id in LISTITEM_WINDOW_IDS:
            return True
        if self.base_window_id in LISTITEM_WINDOW_IDS:
            return True
        return False

    @cached_property
    def is_listitem_container(self):
        return self.get_is_listitem_container()

    def get_is_listitem_container(self):
        """ Read ListItem rather than a container position. The check that needs the GUI lock comes last """
        if self.skin_settings.is_enabled('ForceWidgetContainer'):
            return False
        if self.is_local_widget_container and self.widget_container:
            return False
        if not self.is_listitem_window:
            return False
        return not get_condvisibility(CV_RECOMMENDATIONS_ACTIVE)


class PollerWindowStateGetters:
    """
    Item info getters that read the window state of the poll tick in place of asking Kodi again
    Subclasses provide window_state
    """

    def get_cur_window(self):
        return self.window_state.current_window_id

    def get_cur_base_window(self):
        return self.window_state.base_window_id

    def get_widget_id(self):
        return self.window_state.widget_container

    def get_container_item(self):
        return monitor_utils.get_container_item(self.container, self.window_state.is_listitem_container)

    def get_skin_settings(self):
        return self.window_state.skin_settings
