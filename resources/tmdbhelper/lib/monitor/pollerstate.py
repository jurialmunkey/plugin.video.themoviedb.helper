import xbmcgui
from jurialmunkey.ftools import cached_property
from jurialmunkey.parser import try_int
from jurialmunkey.window import DIALOG_ID_EXCLUDELIST
from tmdbhelper.lib.addon.plugin import get_condvisibility
from tmdbhelper.lib.monitor.utils import CV_USE_LOCAL_CONTAINER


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
    def is_local_widget_container(self):
        return self.get_is_local_widget_container()

    @staticmethod
    def get_is_local_widget_container():
        return get_condvisibility(CV_USE_LOCAL_CONTAINER)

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
