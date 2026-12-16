from gettext import gettext as _

from gi.repository import Adw
from gi.repository import Gio
from gi.repository import GLib
from gi.repository import Gtk
from gi.repository import GObject

from gdms.enums import BackgroundType
from gdms.utils import GProperty
from gdms.themes import shell_themes, icon_themes, cursor_themes
from gdms import settings
from gdms.settings import appearance_settings
from gdms.gui.preview import LockscreenPreview  # noqa: F401 (registers GType for Gtk.Builder)
from gdms.gui.widgets import ImageChooserButton

from .common import PageContent


class AppearancePageContent (PageContent):
    __gtype_name__ = 'AppearancePageContent'

    def __init__ (self, window, **props):
        super().__init__(**props)

        self.window = window

        self.builder = Gtk.Builder.new_from_resource('/app/ui/appearance-page.ui')

        self.set_child(self.builder.get_object('content_box'))

        self.accent_selector = self.builder.get_object('accent_selector')
        self.light_mode_switch = self.builder.get_object('light_mode_switch')

        self.shell_theme_comborow = self.builder.get_object('shell_theme_comborow')
        self.icon_theme_comborow = self.builder.get_object('icon_theme_comborow')
        self.cursor_theme_comborow = self.builder.get_object('cursor_theme_comborow')

        self.match_desktop_button = self.builder.get_object('match_desktop_button')
        self.background_type_comborow = self.builder.get_object('background_type_comborow')
        self.bg_img_adj_comborow = self.builder.get_object('bg_img_adj_comborow')
        self.bg_position_comborow = self.builder.get_object('bg_position_comborow')
        self.bg_scale_row = self.builder.get_object('bg_scale_row')
        self.bg_scale = self.builder.get_object('bg_scale')
        self.bg_fill_color_row = self.builder.get_object('bg_fill_color_row')
        self.bg_fill_color_button = self.builder.get_object('bg_fill_color_button')
        self.bg_blur_switch = self.builder.get_object('bg_blur_switch')
        self.bg_blur_level_scale = self.builder.get_object('bg_blur_level_scale')
        self.bg_brightness_scale = self.builder.get_object('bg_brightness_scale')
        self.bg_vignette_switch = self.builder.get_object('bg_vignette_switch')
        self.bg_vignette_strength_scale = self.builder.get_object('bg_vignette_strength_scale')
        self.background_image_actionrow = self.builder.get_object('background_image_actionrow')
        self.background_color_actionrow = self.builder.get_object('background_color_actionrow')
        self.background_color_button = self.builder.get_object('background_color_button')

        self.login_card_switch = self.builder.get_object('login_card_switch')
        self.login_card_style_comborow = self.builder.get_object('login_card_style_comborow')
        self.login_card_color_button = self.builder.get_object('login_card_color_button')
        self.login_card_border_row = self.builder.get_object('login_card_border_row')
        self.login_card_radius_scale = self.builder.get_object('login_card_radius_scale')

        self.custom_css_switch = self.builder.get_object('custom_css_switch')
        self.load_custom_css_button = self.builder.get_object('load_custom_css_button')
        self.custom_css_textview = self.builder.get_object('custom_css_textview')

        self.bg_adjustments = ['zoom', 'scaled', 'stretched', 'centered', 'repeat']
        self.bg_positions = ['center', 'top', 'bottom', 'left', 'right']

        # Ranges must be configured before binding to GSettings
        self.bg_scale.set_range(50, 200)
        self.bg_scale.set_increments(5, 10)
        self.bg_blur_level_scale.set_range(1, 100)
        self.bg_blur_level_scale.set_increments(1, 10)
        self.bg_brightness_scale.set_range(30, 100)
        self.bg_brightness_scale.set_increments(5, 10)
        self.bg_vignette_strength_scale.set_range(10, 100)
        self.bg_vignette_strength_scale.set_increments(5, 10)
        self.login_card_radius_scale.set_range(0, 48)
        self.login_card_radius_scale.set_increments(2, 8)

        # Add background image button
        self.background_image_button = ImageChooserButton(valign='center')
        self.background_image_actionrow.add_suffix(self.background_image_button)
        self.background_image_actionrow.set_activatable_widget(self.background_image_button)

        self.match_desktop_button.connect('clicked', self.on_match_desktop_clicked)
        self.load_custom_css_button.connect('clicked', self.on_load_custom_css_clicked)
        self.background_type_comborow.connect('notify::selected', self.on_background_type_changed)
        self.bg_img_adj_comborow.connect('notify::selected', self.on_background_options_changed)
        self.bg_scale.props.adjustment.connect('value-changed', self.on_background_options_changed)

        self.load_theme_lists()
        self.bind_to_gsettings()
        self.update_background_visibility()


    def on_match_desktop_clicked (self, button):
        if settings.load_desktop_background_settings():
            message = _('Synced wallpaper and sizing from desktop settings')
        else:
            message = _('Could not read desktop wallpaper settings')
        toast = Adw.Toast(timeout=2, priority='high', title=message)
        self.window.toast_overlay.add_toast(toast)


    def on_load_custom_css_clicked (self, button):
        filters = Gio.ListStore()
        css_filter = Gtk.FileFilter(name=_('CSS Files'))
        css_filter.add_suffix('css')
        filters.append(css_filter)
        all_filter = Gtk.FileFilter(name=_('All Files'))
        all_filter.add_pattern('*')
        filters.append(all_filter)

        dialog = Gtk.FileDialog(
            modal=True,
            title=_('Choose CSS File'),
            filters=filters,
            default_filter=css_filter,
            accept_label=_('Load'),
        )
        dialog.open(parent=self.window, callback=self._on_css_file_chosen)


    def _on_css_file_chosen (self, dialog, result):
        try:
            gfile = dialog.open_finish(result)
            path = gfile.get_path()
            if path:
                with open(path, 'r', encoding='utf-8') as f:
                    self.custom_css_textview.get_buffer().set_text(f.read())
        except GLib.Error as err:
            if not err.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                raise
        except Exception:
            toast = Adw.Toast(timeout=2, priority='high', title=_('Failed to read CSS file'))
            self.window.toast_overlay.add_toast(toast)


    def on_background_type_changed (self, comborow, prop):
        self.update_background_visibility()


    def on_background_options_changed (self, *args):
        self.update_background_visibility()


    def update_background_visibility (self):
        background_type = BackgroundType(self.background_type_comborow.get_selected())
        is_image = background_type is BackgroundType.image
        is_color = background_type is BackgroundType.color

        self.background_image_actionrow.set_visible(is_image)
        self.background_color_actionrow.set_visible(is_color)

        adj_idx = self.bg_img_adj_comborow.get_selected()
        adj = self.bg_adjustments[adj_idx] if 0 <= adj_idx < len(self.bg_adjustments) else 'zoom'
        scale_val = self.bg_scale.get_value()

        self.bg_position_comborow.set_visible(is_image and adj in ('zoom', 'scaled', 'centered'))
        self.bg_fill_color_row.set_visible(
            is_image and (adj in ('scaled', 'centered', 'repeat') or scale_val < 100)
        )


    def load_theme_lists(self):
        def load_list(comborow, lyst):
            comborow.set_model(Gtk.StringList.new(lyst.names))

        load_list(self.shell_theme_comborow, shell_themes)
        load_list(self.icon_theme_comborow, icon_themes)
        load_list(self.cursor_theme_comborow, cursor_themes)


    def bind_to_gsettings (self):
        appearance_settings.bind('accent-color', self.accent_selector, 'selected')
        appearance_settings.bind('light-mode', self.light_mode_switch, 'active')
        appearance_settings.bind_via_list('shell-theme', self.shell_theme_comborow, 'selected',
                                          shell_themes.theme_ids, strict=False)
        appearance_settings.bind_via_list('icon-theme', self.icon_theme_comborow, 'selected',
                                          icon_themes.theme_ids, strict=False)
        appearance_settings.bind_via_list('cursor-theme', self.cursor_theme_comborow, 'selected',
                                          cursor_themes.theme_ids, strict=False)
        appearance_settings.bind_via_enum('background-type', self.background_type_comborow,
                                          'selected', BackgroundType)
        appearance_settings.bind_via_list('bg-adjustment', self.bg_img_adj_comborow, 'selected',
                                          self.bg_adjustments, strict=False)
        appearance_settings.bind_via_list('bg-position', self.bg_position_comborow, 'selected',
                                          self.bg_positions, strict=False)
        appearance_settings.bind('bg-scale', self.bg_scale.props.adjustment, 'value')
        appearance_settings.bind_to_colorbutton('bg-fill-color', self.bg_fill_color_button)
        appearance_settings.bind('bg-blur', self.bg_blur_switch, 'active')
        appearance_settings.bind('bg-blur-level', self.bg_blur_level_scale.props.adjustment, 'value')
        appearance_settings.bind('bg-brightness', self.bg_brightness_scale.props.adjustment, 'value')
        appearance_settings.bind('bg-vignette', self.bg_vignette_switch, 'active')
        appearance_settings.bind('bg-vignette-strength', self.bg_vignette_strength_scale.props.adjustment, 'value')
        appearance_settings.bind('background-image', self.background_image_button, 'filename')
        appearance_settings.bind_to_colorbutton('background-color', self.background_color_button)
        appearance_settings.bind('login-card-enabled', self.login_card_switch, 'active')
        appearance_settings.bind_via_list('login-card-style', self.login_card_style_comborow, 'selected',
                                          ['inner', 'outer', 'both'], strict=False)
        appearance_settings.bind_to_colorbutton('login-card-color', self.login_card_color_button)
        appearance_settings.bind('login-card-border', self.login_card_border_row, 'active')
        appearance_settings.bind('login-card-radius', self.login_card_radius_scale.props.adjustment, 'value')
        appearance_settings.bind('custom-css-enabled', self.custom_css_switch, 'active')
        appearance_settings.bind('custom-css', self.custom_css_textview.get_buffer(), 'text')


class AccentButton (Gtk.ToggleButton):
    __gtype_name__ = 'AccentButton'
    accent: str = GProperty(str, construct_only=True)

    def __init__(self, accent: str, **props):
        super().__init__(accent = accent, **props)
        self.add_css_class('accent')
        self.add_css_class(accent)


class AccentSelector (Gtk.Box):
    __gtype_name__ = 'AccentSelector'

    accents = {
        'blue' : _('Blue'),
        'teal' : _('Teal'),
        'green' : _('Green'),
        'yellow' : _('Yellow'),
        'orange' : _('Orange'),
        'red' : _('Red'),
        'pink' : _('Pink'),
        'purple' : _('Purple'),
        'slate' : _('Slate'),
    }

    selected: str = GProperty(str, default="blue")
    compact: str = GProperty(bool, default=False)

    def __init__(self, **props):
        super().__init__(**props)
        self.props.halign = Gtk.Align.CENTER
        self.props.valign = Gtk.Align.CENTER

        self.connect("notify::compact", self.on_notify_compact)

        # Add children
        for accent, tooltip in self.accents.items():
            self.append(AccentButton(accent, tooltip_text = tooltip))

        # Set up toggle group
        group = self.get_first_child()
        child = group.get_next_sibling()
        while isinstance(child, AccentButton):
            child.props.group = group
            child = child.get_next_sibling()

        # Connect signals
        child = self.get_first_child()
        while isinstance(child, AccentButton):
            child.connect("toggled", lambda x: x.props.active and self.on_accent_selected(x))
            child = child.get_next_sibling()

        # Update UI when 'selected' property is changed programatically
        self.connect("notify::selected", self.on_notify_selected)
        self.on_notify_selected()

    def on_accent_selected(self, btn: AccentButton):
        self.selected = btn.accent

    def on_notify_compact(self, x=None, y=None):
        if self.compact:
            self.add_css_class("compact")
        else:
            self.remove_css_class("compact")

    def on_notify_selected(self, x=None, y=None):
        child = self.get_first_child()
        while isinstance(child, AccentButton):
            child.props.active = child.accent == self.selected
            child = child.get_next_sibling()
