from gi.repository import Gio, Gtk

from gdms.settings import login_screen_settings
from gdms.gui.widgets import ImageChooserButton

from .common import PageContent


class LoginScreenPageContent (PageContent):
    __gtype_name__ = 'LoginScreenPageContent'

    def __init__ (self, window, **props):
        super().__init__(**props)

        self.window = window

        self.builder = Gtk.Builder.new_from_resource('/app/ui/login-screen-page.ui')

        self.set_child(self.builder.get_object('content_box'))

        self.disable_restart_buttons_row = self.builder.get_object('disable_restart_buttons_row')
        self.disable_user_list_row = self.builder.get_object('disable_user_list_row')
        self.enable_fingerprint_authentication_row = (
            self.builder.get_object('enable_fingerprint_authentication_row')
        )
        self.welcome_message_row = self.builder.get_object('welcome_message_row')
        self.welcome_message_entryrow = self.builder.get_object('welcome_message_entryrow')
        self.enlarge_welcome_message_row = self.builder.get_object('enlarge_welcome_message_row')
        self.logo_actionrow = self.builder.get_object('logo_actionrow')
        self.logo_switch = self.builder.get_object('logo_switch')
        self.custom_avatar_size_switch = self.builder.get_object('custom_avatar_size_switch')
        self.avatar_size_scale = self.builder.get_object('avatar_size_scale')
        self.avatar_shape_comborow = self.builder.get_object('avatar_shape_comborow')
        self.avatar_ring_switch = self.builder.get_object('avatar_ring_switch')
        self.avatar_ring_accent_row = self.builder.get_object('avatar_ring_accent_row')
        self.avatar_ring_color_row = self.builder.get_object('avatar_ring_color_row')
        self.avatar_ring_color_button = self.builder.get_object('avatar_ring_color_button')
        self.avatar_ring_width_buttons = {
            1: self.builder.get_object('avatar_ring_1px_btn'),
            2: self.builder.get_object('avatar_ring_2px_btn'),
            3: self.builder.get_object('avatar_ring_3px_btn'),
            4: self.builder.get_object('avatar_ring_4px_btn'),
        }

        self.username_style_switch = self.builder.get_object('username_style_switch')
        self.username_custom_font_switch = self.builder.get_object('username_custom_font_switch')
        self.username_font_button = self.builder.get_object('username_font_button')
        self.username_font_weight_comborow = self.builder.get_object('username_font_weight_comborow')
        self.username_font_style_comborow = self.builder.get_object('username_font_style_comborow')
        self.username_color_button = self.builder.get_object('username_color_button')
        self.username_scale = self.builder.get_object('username_scale')

        self.prompt_style_switch = self.builder.get_object('prompt_style_switch')
        self.prompt_radius_scale = self.builder.get_object('prompt_radius_scale')
        self.prompt_opacity_scale = self.builder.get_object('prompt_opacity_scale')

        self.hide_caps_lock_row = self.builder.get_object('hide_caps_lock_row')
        self.caps_lock_color_expanderrow = self.builder.get_object('caps_lock_color_expanderrow')
        self.caps_lock_color_switch = self.builder.get_object('caps_lock_color_switch')
        self.caps_lock_color_button = self.builder.get_object('caps_lock_color_button')

        self.lock_clock_switch = self.builder.get_object('lock_clock_switch')
        self.lock_clock_custom_font_switch = self.builder.get_object('lock_clock_custom_font_switch')
        self.lock_clock_font_button = self.builder.get_object('lock_clock_font_button')
        self.lock_clock_size_scale = self.builder.get_object('lock_clock_size_scale')
        self.lock_clock_weight_comborow = self.builder.get_object('lock_clock_weight_comborow')
        self.lock_clock_font_style_comborow = self.builder.get_object('lock_clock_font_style_comborow')
        self.lock_clock_color_button = self.builder.get_object('lock_clock_color_button')
        self.hide_unlock_hint_row = self.builder.get_object('hide_unlock_hint_row')

        self.show_notifications_lockscreen_row = self.builder.get_object('show_notifications_lockscreen_row')
        self.allow_user_switching_row = self.builder.get_object('allow_user_switching_row')
        self.allowed_failures_spinrow = self.builder.get_object('allowed_failures_spinrow')

        self.avatar_size_scale.set_range(64, 240)
        self.avatar_size_scale.set_increments(8, 16)
        self.username_scale.set_range(0.8, 2.0)
        self.username_scale.set_increments(0.05, 0.2)
        self.prompt_radius_scale.set_range(0, 32)
        self.prompt_radius_scale.set_increments(2, 4)
        self.prompt_opacity_scale.set_range(20, 100)
        self.prompt_opacity_scale.set_increments(5, 10)
        self.lock_clock_size_scale.set_range(50, 200)
        self.lock_clock_size_scale.set_increments(5, 10)

        # Add logo button
        self.logo_button = ImageChooserButton(valign='center')
        self.logo_actionrow.add_suffix(self.logo_button)
        self.logo_actionrow.set_activatable_widget(self.logo_button)

        self.avatar_ring_accent_row.connect('notify::active', self._update_sensitivity)
        self.hide_caps_lock_row.connect('notify::active', self._update_sensitivity)

        self.bind_to_gsettings()
        self._connect_font_auto_enable()
        self._update_sensitivity()

    def _connect_font_auto_enable(self):
        def on_font_picked(btn, pspec, switch):
            if not getattr(login_screen_settings, '_ignore_prop_changed', False):
                switch.set_active(True)

        self.username_font_button.connect('notify::font-desc', on_font_picked, self.username_custom_font_switch)
        self.lock_clock_font_button.connect('notify::font-desc', on_font_picked, self.lock_clock_custom_font_switch)

    def _update_sensitivity(self, *args):
        self.avatar_ring_color_row.set_sensitive(not self.avatar_ring_accent_row.get_active())
        self.caps_lock_color_expanderrow.set_sensitive(not self.hide_caps_lock_row.get_active())

    def bind_to_gsettings (self):
        login_screen_settings.bind('disable-restart-buttons', self.disable_restart_buttons_row, 'active')
        login_screen_settings.bind('disable-user-list', self.disable_user_list_row, 'active')
        login_screen_settings.bind('enable-fingerprint-authentication',
            self.enable_fingerprint_authentication_row, 'active')
        login_screen_settings.bind('enable-welcome-message', self.welcome_message_row, 'active')
        login_screen_settings.bind('enlarge-welcome-message', self.enlarge_welcome_message_row, 'active')
        login_screen_settings.bind('welcome-message', self.welcome_message_entryrow, 'text')
        login_screen_settings.bind('enable-logo', self.logo_switch, 'active')
        login_screen_settings.bind('logo', self.logo_button, 'filename')
        login_screen_settings.bind('custom-avatar-size', self.custom_avatar_size_switch, 'active')
        login_screen_settings.bind('avatar-size', self.avatar_size_scale.props.adjustment, 'value')
        login_screen_settings.bind_via_list('avatar-shape', self.avatar_shape_comborow, 'selected',
                                            ['circle', 'squircle', 'square'], strict=False)
        login_screen_settings.bind('avatar-ring-enabled', self.avatar_ring_switch, 'active')
        login_screen_settings.bind('avatar-ring-use-accent', self.avatar_ring_accent_row, 'active')
        login_screen_settings.bind_to_colorbutton('avatar-ring-color', self.avatar_ring_color_button)
        self._bind_ring_width_buttons()
        login_screen_settings.bind('username-custom-style', self.username_style_switch, 'active')
        login_screen_settings.bind('username-custom-font', self.username_custom_font_switch, 'active')
        font_flags = Gio.SettingsBindFlags.DEFAULT | Gio.SettingsBindFlags.NO_SENSITIVITY
        login_screen_settings.bind_to_fontbutton('username-font', self.username_font_button, font_flags)
        login_screen_settings.bind_via_list('username-font-weight', self.username_font_weight_comborow, 'selected',
                                            ['auto', 'light', 'normal', 'medium', 'bold', 'extrabold'], strict=False)
        login_screen_settings.bind_via_list('username-font-style', self.username_font_style_comborow, 'selected',
                                            ['auto', 'normal', 'italic', 'oblique'], strict=False)
        login_screen_settings.bind_to_colorbutton('username-color', self.username_color_button)
        login_screen_settings.bind('username-scale', self.username_scale.props.adjustment, 'value')
        login_screen_settings.bind('prompt-custom-style', self.prompt_style_switch, 'active')
        login_screen_settings.bind('prompt-radius', self.prompt_radius_scale.props.adjustment, 'value')
        login_screen_settings.bind('prompt-opacity', self.prompt_opacity_scale.props.adjustment, 'value')
        login_screen_settings.bind('hide-caps-lock-warning', self.hide_caps_lock_row, 'active')
        login_screen_settings.bind('caps-lock-custom-color', self.caps_lock_color_switch, 'active')
        login_screen_settings.bind_to_colorbutton('caps-lock-color', self.caps_lock_color_button)
        login_screen_settings.bind('lock-clock-custom', self.lock_clock_switch, 'active')
        login_screen_settings.bind('lock-clock-custom-font', self.lock_clock_custom_font_switch, 'active')
        login_screen_settings.bind_to_fontbutton('lock-clock-font', self.lock_clock_font_button, font_flags)
        login_screen_settings.bind('lock-clock-size', self.lock_clock_size_scale.props.adjustment, 'value')
        login_screen_settings.bind_via_list('lock-clock-weight', self.lock_clock_weight_comborow, 'selected',
                                            ['light', 'normal', 'bold', 'extrabold'], strict=False)
        login_screen_settings.bind_via_list('lock-clock-font-style', self.lock_clock_font_style_comborow, 'selected',
                                            ['normal', 'italic', 'oblique'], strict=False)
        login_screen_settings.bind_to_colorbutton('lock-clock-color', self.lock_clock_color_button)
        login_screen_settings.bind('hide-unlock-hint', self.hide_unlock_hint_row, 'active')
        login_screen_settings.bind('show-notifications-on-lockscreen',
                                   self.show_notifications_lockscreen_row, 'active')
        login_screen_settings.bind('allow-user-switching', self.allow_user_switching_row, 'active')
        login_screen_settings.bind('allowed-failures', self.allowed_failures_spinrow, 'value')

    def _bind_ring_width_buttons(self):
        self._syncing_ring_width = False

        def sync_from_settings(*args):
            if self._syncing_ring_width:
                return
            self._syncing_ring_width = True
            width = max(1, min(4, int(login_screen_settings['avatar-ring-width'])))
            self.avatar_ring_width_buttons[width].set_active(True)
            self._syncing_ring_width = False

        def on_btn_toggled(btn, width):
            if self._syncing_ring_width or not btn.get_active():
                return
            self._syncing_ring_width = True
            login_screen_settings['avatar-ring-width'] = width
            self._syncing_ring_width = False

        for width, btn in self.avatar_ring_width_buttons.items():
            btn.connect('toggled', on_btn_toggled, width)

        login_screen_settings.connect('changed::avatar-ring-width', sync_from_settings)
        sync_from_settings()
