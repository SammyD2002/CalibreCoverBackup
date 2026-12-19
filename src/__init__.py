#from calibre.customize import Plugin
from calibre.customize import InterfaceActionBase
from calibre.utils.config import prefs
from calibre_plugins.cover_backup.config import prefs as plugin_prefs
#from calibre.library import db,current_library_path
class DemoPlugin(InterfaceActionBase):
    name = 'Cover Backup Plugin'  # Name of the plugin
    description = 'Creates and restores backups of book cover images.'
    supported_platforms = ['windows', 'osx', 'linux']  # Platforms this plugin will run on
    author = 'Samuel Fincher'  # The author of this plugin
    version = (0, 1, 0)  # The version number of this plugin
    minimum_calibre_version = (0, 7, 53)
    actual_plugin = 'calibre_plugins.cover_backup.interface:CoverBackupPlugin'

    # Properties that return classes from data_structs.
    @property
    def book_info(self):
        return self.__class__.book_info
    @property
    def session_base(self):
        return self.__class__.session_base

    @property
    def BackupTask(self):
        return self.__class__.BackupTask

    def BackupStatus(self):
        return self.__class__.BackupStatus

    def cli_main(self,args):
        from .cli import do_cli
        do_cli(args,prefs,plugin_prefs)
    def is_customizable(self):
        """
        This method must return True to enable customization via
        Preferences->Plugins
        """
        return True

    def config_widget(self):
        """
        Implement this method and :meth:`save_settings` in your plugin to
        use a custom configuration dialog.

        This method, if implemented, must return a QWidget. The widget can have
        an optional method validate() that takes no arguments and is called
        immediately after the user clicks OK. Changes are applied if and only
        if the method returns True.

        If for some reason you cannot perform the configuration at this time,
        return a tuple of two strings (message, details), these will be
        displayed as a warning dialog to the user and the process will be
        aborted.

        The base class implementation of this method raises NotImplementedError
        so by default no user configuration is possible.
        """
        # It is important to put this import statement here rather than at the
        # top of the module as importing the config class will also cause the
        # GUI libraries to be loaded, which we do not want when using calibre
        # from the command line
        from calibre_plugins.cover_backup.config import ConfigWidget

        return ConfigWidget()

    def save_settings(self, config_widget):
        """
        Save the settings specified by the user with config_widget.

        :param config_widget: The widget returned by :meth:`config_widget`.
        """
        config_widget.save_settings()

        # Apply the changes
        ac = self.actual_plugin_
        if ac is not None:
            ac.apply_settings()
