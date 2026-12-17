import os
import re
import shutil
import logging
import sys
from math import trunc
from configparser import ConfigParser, ParsingError
from gettext import gettext as _, pgettext as C_

import gi
gi.require_version('Gdk', '4.0')
from gi.repository import Gdk, Gio, GLib, Pango

from gdms import APP_ID
from gdms import env
from gdms import gresource
from gdms.cmd import Command, CommandList
from gdms.enums import PackageType, BackgroundType
from gdms.utils import GSettings
from gdms.themes import shell_themes

logger = logging.getLogger(__name__)


main_settings          = GSettings.new_delayed(APP_ID)
accessibility_settings = GSettings.new_delayed(APP_ID + '.accessibility')
appearance_settings    = GSettings.new_delayed(APP_ID + '.appearance')
font_settings          = GSettings.new_delayed(APP_ID + '.fonts')
login_screen_settings  = GSettings.new_delayed(APP_ID + '.misc')
night_light_settings   = GSettings.new_delayed(APP_ID + '.night-light')
mouse_settings         = GSettings.new_delayed(APP_ID + '.mouse')
pointing_settings      = GSettings.new_delayed(APP_ID + '.pointing')
power_settings         = GSettings.new_delayed(APP_ID + '.power')
touchpad_settings      = GSettings.new_delayed(APP_ID + '.touchpad')
sound_settings         = GSettings.new_delayed(APP_ID + '.sound')
top_bar_settings       = GSettings.new_delayed(APP_ID + '.top-bar')


all_settings = (
    main_settings,
    accessibility_settings,
    appearance_settings,
    font_settings,
    login_screen_settings,
    night_light_settings,
    mouse_settings,
    pointing_settings,
    power_settings,
    touchpad_settings,
    sound_settings,
    top_bar_settings,
)


class LogoImageNotFoundError (FileNotFoundError): pass


def _GSettings(schema_id):
    if Gio.SettingsSchemaSource.get_default().lookup(schema_id, recursive=True):
        return GSettings(schema_id)


_commands = CommandList()


def _get_gnome_major_version() -> int | None:
    '''Return the host GNOME Shell major version, if available.'''

    command = Command('gnome-shell', '--version')

    try:
        proc = command.run(capture_output=True, text=True)
    except FileNotFoundError:
        return None

    if proc.returncode != 0:
        return None

    if match := re.search(r'\b(\d+)\b', proc.stdout):
        return int(match.group(1))


def _is_gnome_49_or_newer() -> bool:
    gnome_major_version = _get_gnome_major_version()
    return gnome_major_version is not None and gnome_major_version >= 49


def init():
    '''Initialize the settings module'''
    os.makedirs(env.TEMP_DIR, exist_ok=True)
    if main_settings["never-applied"] and env.PACKAGE_TYPE is not PackageType.Flatpak:
        load_from_session()


def finalize():
    '''Finalize the settings module'''
    shutil.rmtree(path=env.TEMP_DIR, ignore_errors=True)


def load_from_session():
    '''Load user's Gnome settings into the app'''

    if user_settings := _GSettings('org.gnome.shell.extensions.user-theme'):
        appearance_settings['shell-theme'] = user_settings['name']

    if user_settings := _GSettings("org.gnome.desktop.a11y"):
        source_key = "always-show-universal-access-status"
        target_key = "always-show-accessibility-menu"
        accessibility_settings[target_key] = user_settings[source_key]

    if user_settings := _GSettings("org.gnome.desktop.interface"):
        appearance_settings['light-mode'] = user_settings["color-scheme"] == 'prefer-light'
        appearance_settings['accent-color'] = user_settings["accent-color"]
        appearance_settings['icon-theme'] = user_settings["icon-theme"]
        appearance_settings['cursor-theme'] = user_settings["cursor-theme"]

        font_settings['font'] = user_settings["font-name"]
        font_settings['antialiasing'] = user_settings["font-antialiasing"]
        font_settings['hinting'] = user_settings["font-hinting"]
        font_settings['scaling-factor'] = user_settings["text-scaling-factor"]

        pointing_settings['cursor-size'] = user_settings["cursor-size"]

        top_bar_settings['show-date'] = user_settings["clock-show-date"]
        top_bar_settings['show-weekday'] = user_settings["clock-show-weekday"]
        top_bar_settings['time-format'] = user_settings["clock-format"]
        top_bar_settings['show-seconds'] = user_settings["clock-show-seconds"]
        top_bar_settings['show-battery-percentage'] = user_settings["show-battery-percentage"]

    if user_settings := _GSettings("org.gnome.desktop.sound"):
        sound_settings['theme'] = user_settings["theme-name"]
        sound_settings['event-sounds'] = user_settings["event-sounds"]
        sound_settings['feedback-sounds'] = user_settings["input-feedback-sounds"]
        sound_settings['over-amplification'] = user_settings["allow-volume-above-100-percent"]

    if user_settings := _GSettings("org.gnome.desktop.peripherals.mouse"):
        mouse_settings['pointer-acceleration'] = user_settings["accel-profile"]
        mouse_settings['natural-scrolling'] = user_settings["natural-scroll"]
        mouse_settings['speed'] = user_settings["speed"]

    if user_settings := _GSettings("org.gnome.desktop.peripherals.touchpad"):
        touchpad_settings['tap-to-click'] = user_settings["tap-to-click"]
        touchpad_settings['natural-scrolling'] = user_settings["natural-scroll"]
        touchpad_settings['two-finger-scrolling'] = user_settings["two-finger-scrolling-enabled"]
        touchpad_settings['disable-while-typing'] = user_settings["disable-while-typing"]
        touchpad_settings['speed'] = user_settings["speed"]
        if user_settings["send-events"] == 'enabled':
            touchpad_settings['enable'] = True
            touchpad_settings['disable-on-external-mouse'] = False
        elif user_settings["send-events"] == 'disabled':
            touchpad_settings['enable'] = False
            touchpad_settings['disable-on-external-mouse'] = False
        elif user_settings["send-events"] == 'disabled-on-external-mouse':
            touchpad_settings['enable'] = True
            touchpad_settings['disable-on-external-mouse'] = True

    if user_settings := _GSettings("org.gnome.settings-daemon.plugins.power"):
        power_settings['power-button-action'] = user_settings['power-button-action']
        power_settings['auto-power-saver'] = user_settings['power-saver-profile-on-low-battery']
        power_settings['dim-screen'] = user_settings['idle-dim']
        power_settings['suspend-on-ac'] = user_settings['sleep-inactive-ac-type'] == 'suspend'
        power_settings['suspend-on-ac-delay'] = user_settings['sleep-inactive-ac-timeout'] / 60
        power_settings['suspend-on-battery'] = user_settings['sleep-inactive-battery-type'] == 'suspend'
        power_settings['suspend-on-battery-delay'] = user_settings['sleep-inactive-battery-timeout'] / 60

    if user_settings := _GSettings("org.gnome.desktop.session"):
        if user_settings['idle-delay']:
            power_settings['blank-screen'] = True
            power_settings['idle-delay'] = user_settings['idle-delay'] / 60
        else:
            power_settings['blank-screen'] = False

    if user_settings := _GSettings("org.gnome.settings-daemon.plugins.color"):
        night_light_settings['enabled'] = user_settings["night-light-enabled"]
        night_light_settings['schedule-automatic'] = user_settings["night-light-schedule-automatic"]
        night_light_settings['temperature'] = user_settings["night-light-temperature"]

        def hour_minute(decimal_time):
            hour = trunc(decimal_time)
            minute = round((decimal_time % 1) * 60)
            if minute == 60:
                hour += 1
                minute = 0
            return hour, minute

        start_time = user_settings["night-light-schedule-from"]
        start_hour, start_minute = hour_minute(start_time)
        night_light_settings['start-hour'] = start_hour
        night_light_settings['start-minute'] = start_minute

        end_time = user_settings["night-light-schedule-to"]
        end_hour, end_minute = hour_minute(end_time)
        night_light_settings['end-hour'] = end_hour
        night_light_settings['end-minute'] = end_minute

    if user_settings := _GSettings("org.gnome.login-screen"):
        login_screen_settings['enable-welcome-message'] = user_settings["banner-message-enable"]
        login_screen_settings['welcome-message'] = user_settings["banner-message-text"]
        login_screen_settings['logo'] = user_settings["logo"]
        login_screen_settings['enable-logo'] = bool(user_settings["logo"])
        login_screen_settings['disable-restart-buttons'] = user_settings["disable-restart-buttons"]
        login_screen_settings['disable-user-list'] = user_settings["disable-user-list"]
        login_screen_settings['enable-fingerprint-authentication'] = (
            user_settings["enable-fingerprint-authentication"]
        )
        login_screen_settings['allowed-failures'] = user_settings["allowed-failures"]

    if user_settings := _GSettings("org.gnome.desktop.notifications"):
        login_screen_settings['show-notifications-on-lockscreen'] = user_settings["show-in-lock-screen"]

    if user_settings := _GSettings("org.gnome.desktop.screensaver"):
        login_screen_settings['allow-user-switching'] = user_settings["user-switch-enabled"]


_DESKTOP_PICTURE_OPTIONS_MAP = {
    'zoom': 'zoom',
    'scaled': 'scaled',
    'stretched': 'stretched',
    'centered': 'centered',
    'wallpaper': 'repeat',
    'spanned': 'zoom',
}


def _get_host_gsetting(schema_id: str, key: str):
    '''Read a GSettings key from the host session (using flatpak-spawn inside Flatpak).'''
    if env.PACKAGE_TYPE is not PackageType.Flatpak:
        if user_settings := _GSettings(schema_id):
            return user_settings[key]
        return None

    try:
        proc = Command('gsettings', 'get', schema_id, key).run(capture_output=True, text=True)
    except FileNotFoundError:
        return None

    if proc.returncode != 0:
        return None

    raw = proc.stdout.strip()
    if not raw:
        return None
    try:
        return GLib.Variant.parse(None, raw, None, None).unpack()
    except Exception:
        logger.debug(f'Failed to parse host gsetting {schema_id} {key}: {raw!r}', exc_info=True)
        return None


def _set_host_gsetting(schema_id: str, key: str, value) -> bool:
    '''Write a GSettings key on the host session (using flatpak-spawn inside Flatpak).'''
    if env.PACKAGE_TYPE is not PackageType.Flatpak:
        if user_settings := _GSettings(schema_id):
            user_settings[key] = value
            return True
        return False

    if isinstance(value, bool):
        serialized = 'true' if value else 'false'
    elif isinstance(value, int):
        serialized = str(value)
    else:
        serialized = GLib.Variant.new_string(str(value)).print_(False)

    try:
        proc = Command('gsettings', 'set', schema_id, key, serialized).run(capture_output=True, text=True)
        return proc.returncode == 0
    except FileNotFoundError:
        return False


def _read_host_text_file(path: str) -> str | None:
    for candidate in (path, env.HOST_ROOT + path if env.HOST_ROOT and path.startswith('/') else ''):
        if candidate and os.path.isfile(candidate):
            with open(candidate, 'r', encoding='utf-8') as f:
                return f.read()
    if env.PACKAGE_TYPE is PackageType.Flatpak and path:
        proc = Command('cat', path).run(capture_output=True)
        if proc.success:
            return proc.stdout.decode('utf-8', errors='replace')
    return None


def _resolve_wallpaper_for_sandbox(image_path: str) -> str:
    if not image_path:
        return ''
    if os.path.isfile(image_path):
        return image_path
    if env.HOST_ROOT and image_path.startswith('/'):
        host_path = env.HOST_ROOT + image_path
        if os.path.isfile(host_path):
            return host_path

    if env.PACKAGE_TYPE is PackageType.Flatpak:
        if Command('test', '-f', image_path).run().success:
            proc = Command('cat', image_path).run(capture_output=True)
            if proc.success and proc.stdout:
                ext = os.path.splitext(image_path)[1] or '.img'
                cache_dir = os.path.join(GLib.get_user_data_dir(), 'gdm-settings-custom')
                os.makedirs(cache_dir, exist_ok=True)
                local_copy = os.path.join(cache_dir, f'synced-wallpaper{ext}')
                with open(local_copy, 'wb') as f:
                    f.write(proc.stdout)
                return local_copy
    return ''


def _uri_to_local_path(uri: str) -> str:
    if not uri:
        return ''
    if uri.startswith('file://'):
        path = Gio.File.new_for_uri(uri).get_path() or ''
    else:
        path = uri

    if path.lower().endswith('.xml'):
        xml_text = _read_host_text_file(path)
        if xml_text:
            try:
                import xml.etree.ElementTree as ET
                root = ET.fromstring(xml_text)
                for tag in ('./static/file', './/static/file', './/from', './/file'):
                    elem = root.find(tag)
                    if elem is not None and elem.text:
                        resolved = _resolve_wallpaper_for_sandbox(elem.text.strip())
                        if resolved:
                            return resolved
            except Exception:
                logger.debug(f'Could not extract image path from XML wallpaper {path}', exc_info=True)
        return ''

    return _resolve_wallpaper_for_sandbox(path)


def load_desktop_background_settings() -> bool:
    '''Sync background wallpaper, sizing mode, and fill color from the user desktop session.'''

    picture_options = _get_host_gsetting('org.gnome.desktop.background', 'picture-options')
    if picture_options is None:
        return False

    primary_color = _get_host_gsetting('org.gnome.desktop.background', 'primary-color')

    if primary_color:
        appearance_settings['bg-fill-color'] = primary_color
        appearance_settings['background-color'] = primary_color

    if picture_options == 'none':
        appearance_settings['background-type'] = 'color'
        return True

    color_scheme = _get_host_gsetting('org.gnome.desktop.interface', 'color-scheme')
    prefer_dark = color_scheme == 'prefer-dark'

    uri_dark = _get_host_gsetting('org.gnome.desktop.background', 'picture-uri-dark') or ''
    uri_light = _get_host_gsetting('org.gnome.desktop.background', 'picture-uri') or ''
    uri = (uri_dark if prefer_dark else uri_light) or uri_light or uri_dark

    image_path = _uri_to_local_path(uri)
    if not image_path or not os.path.isfile(image_path):
        return False

    appearance_settings['background-type'] = 'image'
    appearance_settings['background-image'] = image_path
    appearance_settings['bg-adjustment'] = _DESKTOP_PICTURE_OPTIONS_MAP.get(picture_options, 'zoom')
    appearance_settings['bg-position'] = 'center'
    appearance_settings['bg-scale'] = 100
    return True


def load_from_file(filename=None):
    config_parser = ConfigParser()

    try:
        if filename:
            logger.info(_("Importing from file '{filename}'").format(filename=filename))
            config_parser.read(filename)
        else:
            logger.info(_('Importing from standard input'))
            config_parser.read_file(sys.stdin)
    except ParsingError:
        logger.error(_('Failed to parse import file'))
        raise
    except UnicodeDecodeError:
        logger.error(_('Failed to read import file. Not encoded in UTF-8'))
        raise

    for settings in all_settings:
        section_name = settings.props.schema_id
        if section_name not in config_parser:
            logger.warn(_("Imported file does not have section '{section_name}'"
                          ).format(section_name=section_name))
            continue
        for key in settings:
            if key not in config_parser[section_name]:
                logger.warn(_("Imported file does not have key '{key_name}' in section '{section_name}'"
                              ).format(key_name=key, section_name=section_name))
                continue
            key_type = type(settings[key])
            if key_type == bool:
                settings[key] = config_parser.getboolean(section_name, key)
            else:
                settings[key] = key_type(config_parser[section_name][key])


def save_to_file(filename=None):
    config_parser = ConfigParser()

    for settings in all_settings:
        section_name = settings.props.schema_id
        config_parser[section_name] = {}
        for key in settings:
            config_parser[section_name][key] = str(settings[key]).replace('\n', '\n\t')

    if filename:
        logger.info(_("Exporting to file '{filename}'").format(filename=filename))
        try:
            with open(filename, 'w') as outfile:
                config_parser.write(outfile)
        except PermissionError:
            logger.error(_("Cannot write to file '{filename}'. Permission denied"
                           ).format(filename=filename))
            raise
        except IsADirectoryError:
            logger.error(_("Cannot write to file '{filename}'. A directory with "
                            "the same name already exists"
                           ).format(filename=filename))
            raise
    else:
        logger.info(_('Exporting to standard output'))
        config_parser.write(sys.stdout)


def drop_unapplied_changes():
    '''Forget about changes that have not been applied yet'''
    for settings in all_settings:
        settings.revert()


def _rgba_with_alpha_boost(color_str: str, alpha_delta: float = 0.0) -> str:
    rgba = Gdk.RGBA()
    if rgba.parse(color_str):
        r = round(rgba.red * 255)
        g = round(rgba.green * 255)
        b = round(rgba.blue * 255)
        a = round(max(0.0, min(1.0, rgba.alpha + alpha_delta)), 3)
        return f"rgba({r}, {g}, {b}, {a})"
    return color_str


def _parse_font_props(font_str: str) -> tuple[str | None, str, int]:
    '''Extract (family, css_style, numeric_weight) from a Pango font string.'''
    if not font_str:
        return (None, 'normal', 400)
    fd = Pango.FontDescription.from_string(font_str)
    return (fd.get_family(), fd.get_style().value_nick, int(fd.get_weight()))


def get_css() -> str:
    '''Get CSS for current settings (to append to theme's 'gnome-shell.css' resource)'''

    css = "\n\n/* 'GDM Settings Custom' App Provided CSS */\n"

    ### Background ###
    background_type = BackgroundType[appearance_settings['background-type']]
    background_image = appearance_settings['background-image']
    adjustment_strat = appearance_settings['bg-adjustment']
    bg_position = appearance_settings['bg-position']
    bg_scale = appearance_settings['bg-scale']
    bg_fill_color = appearance_settings['bg-fill-color']
    if background_type is BackgroundType.image and background_image:
        css += "\n"
        css += ".login-dialog { background: transparent; }\n"
        css += "#lockDialogGroup {\n"
        css += "  background-image: url('resource:///org/gnome/shell/theme/background');\n"
        if adjustment_strat == 'zoom':
            if bg_scale < 100:
                css += f"  background-color: {bg_fill_color};\n"
            css += f"  background-position: {bg_position};\n"
            css += "  background-size: cover;\n"
            css += "  background-repeat: no-repeat;\n"
        elif adjustment_strat == 'scaled':
            css += f"  background-color: {bg_fill_color};\n"
            css += f"  background-position: {bg_position};\n"
            css += "  background-size: contain;\n"
            css += "  background-repeat: no-repeat;\n"
        elif adjustment_strat == 'stretched':
            if bg_scale < 100:
                css += f"  background-color: {bg_fill_color};\n"
            css += "  background-position: center;\n"
            css += "  background-size: cover;\n"
            css += "  background-repeat: no-repeat;\n"
        elif adjustment_strat == 'centered':
            css += f"  background-color: {bg_fill_color};\n"
            css += f"  background-position: {bg_position};\n"
            css += "  background-size: auto;\n"
            css += "  background-repeat: no-repeat;\n"
        else: # adjustment_strat == 'repeat':
            css += f"  background-color: {bg_fill_color};\n"
            css += "  background-position: 0 0;\n"
            css += "  background-size: auto;\n"
            css += "  background-repeat: repeat;\n"
        css += "}\n"
    elif background_type is BackgroundType.color:
        background_color = appearance_settings['background-color']
        css += "\n"
        css += ".login-dialog { background: transparent; }\n"
        css += "#lockDialogGroup { background-color: " + background_color + "; }\n"

    ### Top Bar ###
    def select_elem(elem:str='') -> str:
        if elem:
            return f"#panel .{elem}, #panel.login-screen .{elem}, #panel.unlock-screen .{elem}"
        else:
            return f"#panel, #panel.login-screen, #panel.unlock-screen"

    disable_arrows = top_bar_settings['disable-arrows']
    disable_rounded_corners = top_bar_settings['disable-rounded-corners']
    change_text_color = top_bar_settings['change-text-color']
    text_color = top_bar_settings['text-color']
    change_background_color = top_bar_settings['change-background-color']
    background_color = top_bar_settings['background-color']

    # Arrows
    if disable_arrows:
        css += "\n"
        css += select_elem("popup-menu-arrow") + " { width: 0px; }\n"
    # Rounded Corners
    if disable_rounded_corners:
        css += "\n"
        css +=  select_elem("panel-corner")
        css +=  " {\n"
        css += f"  -panel-corner-opacity: 0;\n"
        css +=  "}\n"
    # Text Color
    if change_text_color:
        css += "\n"
        css +=  select_elem('panel-button') + ",\n"
        css +=  select_elem('panel-button.clock-display') + " {\n"
        css += f"  color: {text_color};\n"
        css +=  "}\n"
    # Background Color
    if change_background_color:
        css += "\n"
        css +=  select_elem()
        css +=  " {\n"
        css += f"  background-color: {background_color};\n"
        css +=  "}\n"
        if not disable_rounded_corners:
            css += "\n"
            css +=  select_elem("panel-corner")
            css +=  " {\n"
            css += f"  -panel-corner-opacity: 1;\n"
            css += f"  -panel-corner-background-color: {background_color};\n"
            css +=  "}\n"

    if top_bar_settings['hide-on-lockscreen']:
        css += "\n"
        css += "#panel.login-screen,\n"
        css += "#panel.unlock-screen {\n"
        css += "  height: 0px;\n"
        css += "  background-color: transparent;\n"
        css += "  color: transparent;\n"
        css += "  font-size: 0px;\n"
        css += "}\n"
        css += "#panel.login-screen .panel-button,\n"
        css += "#panel.unlock-screen .panel-button {\n"
        css += "  height: 0px;\n"
        css += "  padding: 0px;\n"
        css += "  border-width: 0px;\n"
        css += "  color: transparent;\n"
        css += "}\n"
    elif top_bar_settings['transparent-on-lockscreen']:
        css += "\n"
        css += "#panel.login-screen,\n"
        css += "#panel.unlock-screen {\n"
        css += "  background-color: transparent;\n"
        css += "  box-shadow: none;\n"
        css += "}\n"

    # Translucent Login Card / Inner Boxes
    if appearance_settings['login-card-enabled']:
        card_style = appearance_settings['login-card-style']
        card_color = appearance_settings['login-card-color']
        card_hover = _rgba_with_alpha_boost(card_color, 0.08)
        card_active = _rgba_with_alpha_boost(card_color, 0.14)
        card_radius = max(0, min(48, int(appearance_settings['login-card-radius'])))
        card_border = '1px solid rgba(255, 255, 255, 0.18)' if appearance_settings['login-card-border'] else 'none'

        if card_style in ('outer', 'both'):
            avatar_extra = (
                max(0, min(240, int(login_screen_settings['avatar-size'])) - 160)
                if login_screen_settings['custom-avatar-size']
                else 0
            )
            outer_padding = 24 + round(avatar_extra * 0.15)
            outer_width_em = round(30.0 + avatar_extra * 0.08, 2)
            outer_max_height = 550 + avatar_extra + 48
            css += "\n"
            css += ".login-dialog .login-dialog-prompt-layout,\n"
            css += ".unlock-dialog .login-dialog-prompt-layout {\n"
            css += f"  width: {outer_width_em}em;\n"
            css += f"  max-height: {outer_max_height}px;\n"
            css += "}\n"
            css += ".login-dialog-prompt-layout,\n"
            css += ".login-dialog-user-list-view {\n"
            css += f"  background-color: {card_color};\n"
            css += f"  border: {card_border};\n"
            css += f"  border-radius: {card_radius}px;\n"
            css += f"  padding: {outer_padding}px;\n"
            css += "}\n"

        if card_style in ('inner', 'both'):
            inner_radius = min(card_radius, 24)
            standalone_buttons = (
                ".login-dialog .login-dialog-button.cancel-button",
                ".unlock-dialog .login-dialog-button.cancel-button",
                ".login-dialog .login-dialog-button.a11y-button",
                ".unlock-dialog .login-dialog-button.a11y-button",
                ".login-dialog .login-dialog-button.switch-user-button",
                ".unlock-dialog .login-dialog-button.switch-user-button",
                ".login-dialog .login-dialog-button.login-dialog-auth-menu-button",
                ".unlock-dialog .login-dialog-button.login-dialog-auth-menu-button",
                ".login-dialog .login-dialog-button.login-dialog-session-list-button",
                ".unlock-dialog .login-dialog-button.login-dialog-session-list-button",
            )
            css += "\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item,\n"
            css += ".login-dialog-not-listed-button,\n"
            css += ".login-dialog .login-dialog-prompt-entry,\n"
            css += ".unlock-dialog .login-dialog-prompt-entry,\n"
            css += ".login-dialog .login-button,\n"
            css += ".unlock-dialog .login-button {\n"
            css += f"  background-color: {card_color};\n"
            css += f"  border: {card_border};\n"
            css += f"  border-radius: {inner_radius}px;\n"
            css += "}\n"
            css += ",\n".join(standalone_buttons) + " {\n"
            css += f"  background-color: {card_color};\n"
            css += f"  border: {card_border};\n"
            css += "  border-radius: 999px;\n"
            css += "}\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:hover,\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:focus,\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:selected,\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:focus:hover,\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:selected:hover,\n"
            css += ".login-dialog-not-listed-button:hover,\n"
            css += ".login-dialog-not-listed-button:focus,\n"
            css += ".login-dialog-not-listed-button:focus:hover,\n"
            css += ".login-dialog .login-dialog-prompt-entry:hover,\n"
            css += ".unlock-dialog .login-dialog-prompt-entry:hover,\n"
            css += ".login-dialog .login-dialog-prompt-entry:focus,\n"
            css += ".unlock-dialog .login-dialog-prompt-entry:focus,\n"
            css += ".login-dialog .login-button:hover,\n"
            css += ".unlock-dialog .login-button:hover,\n"
            css += ".login-dialog .login-button:focus,\n"
            css += ".unlock-dialog .login-button:focus,\n"
            css += ",\n".join(f"{sel}:hover,\n{sel}:focus" for sel in standalone_buttons) + " {\n"
            css += f"  background-color: {card_hover};\n"
            css += "}\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:active,\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:active:hover,\n"
            css += ".login-dialog-user-list-view .login-dialog-user-list .login-dialog-user-list-item:active:focus,\n"
            css += ".login-dialog-not-listed-button:active,\n"
            css += ".login-dialog .login-button:active,\n"
            css += ".unlock-dialog .login-button:active,\n"
            css += ",\n".join(f"{sel}:active" for sel in standalone_buttons) + " {\n"
            css += f"  background-color: {card_active};\n"
            css += "}\n"
            css += ".login-dialog .login-dialog-button.next-button,\n"
            css += ".unlock-dialog .login-dialog-button.next-button,\n"
            css += ".login-dialog .login-dialog-button.next-button:hover,\n"
            css += ".unlock-dialog .login-dialog-button.next-button:hover,\n"
            css += ".login-dialog .login-dialog-button.next-button:focus,\n"
            css += ".unlock-dialog .login-dialog-button.next-button:focus,\n"
            css += ".login-dialog .login-dialog-button.next-button:active,\n"
            css += ".unlock-dialog .login-dialog-button.next-button:active {\n"
            css += "  background-color: transparent !important;\n"
            css += "  border: none;\n"
            css += "  box-shadow: none;\n"
            css += "  padding: 0;\n"
            css += "}\n"

    # Large Welcome Message
    if (login_screen_settings['enable-welcome-message']
    and login_screen_settings['enlarge-welcome-message']):
        css += "\n"
        css += ".login-dialog-banner {\n"
        css += "  font-size: 1.5em;\n"
        css += "  font-weight: bold;\n"
        css += "}\n"

    # Profile Picture Size
    if login_screen_settings['custom-avatar-size']:
        avatar_size = max(64, min(240, int(login_screen_settings['avatar-size'])))
        icon_padding = round(avatar_size * 30 / 160)
        css += "\n"
        css += ".login-dialog .user-widget.vertical .user-icon,\n"
        css += ".unlock-dialog .user-widget.vertical .user-icon {\n"
        css += f"  icon-size: {avatar_size}px;\n"
        css += "}\n"
        css += ".login-dialog .user-widget.vertical .user-icon StIcon,\n"
        css += ".unlock-dialog .user-widget.vertical .user-icon StIcon {\n"
        css += f"  padding: {icon_padding}px;\n"
        css += "}\n"
        if avatar_size > 160:
            css += ".login-dialog .login-dialog-prompt-layout,\n"
            css += ".unlock-dialog .login-dialog-prompt-layout {\n"
            css += f"  max-height: {550 + (avatar_size - 160) + 48}px;\n"
            css += "}\n"

    # Profile Picture Shape
    avatar_shape = login_screen_settings['avatar-shape']
    if avatar_shape == 'squircle':
        css += "\n"
        css += ".login-dialog .user-widget .user-icon,\n"
        css += ".unlock-dialog .user-widget .user-icon {\n"
        css += "  border-radius: 24px;\n"
        css += "}\n"
        css += ".login-dialog-user-list-item .user-icon {\n"
        css += "  border-radius: 14px;\n"
        css += "}\n"
    elif avatar_shape == 'square':
        css += "\n"
        css += ".user-icon {\n"
        css += "  border-radius: 0px;\n"
        css += "}\n"

    # Profile Picture Ring / Border
    if login_screen_settings['avatar-ring-enabled']:
        ring_width = max(1, min(4, int(login_screen_settings['avatar-ring-width'])))
        ring_color = (
            '-st-accent-color'
            if login_screen_settings['avatar-ring-use-accent']
            else login_screen_settings['avatar-ring-color']
        )
        css += "\n"
        css += ".login-dialog .user-widget .user-icon,\n"
        css += ".unlock-dialog .user-widget .user-icon {\n"
        css += f"  border: {ring_width}px solid {ring_color};\n"
        css += "}\n"

    # Username Styling
    if login_screen_settings['username-custom-style']:
        username_scale = max(0.8, min(2.0, float(login_screen_settings['username-scale'])))
        username_color = login_screen_settings['username-color']
        weight_map = {'light': 300, 'normal': 400, 'medium': 500, 'bold': 700, 'extrabold': 800}

        extra_font_rules = ""
        use_custom_font = login_screen_settings['username-custom-font']
        fd_family, fd_style, fd_weight = (
            _parse_font_props(login_screen_settings['username-font'])
            if use_custom_font
            else (None, 'normal', 400)
        )
        if use_custom_font and fd_family:
            safe_family = fd_family.replace('"', '\\"')
            extra_font_rules += f'  font-family: "{safe_family}";\n'

        u_weight = login_screen_settings['username-font-weight']
        if u_weight != 'auto':
            extra_font_rules += f"  font-weight: {weight_map.get(u_weight, 700)};\n"
        elif use_custom_font:
            extra_font_rules += f"  font-weight: {fd_weight};\n"

        u_style = login_screen_settings['username-font-style']
        if u_style != 'auto':
            extra_font_rules += f"  font-style: {u_style};\n"
        elif use_custom_font:
            extra_font_rules += f"  font-style: {fd_style};\n"

        css += "\n"
        css += ".login-dialog .user-widget.vertical .user-widget-label,\n"
        css += ".unlock-dialog .user-widget.vertical .user-widget-label {\n"
        css += f"  font-size: {round(1.818 * username_scale, 3)}em;\n"
        css += f"  color: {username_color};\n"
        css += extra_font_rules
        css += "}\n"
        css += ".login-dialog .user-widget.horizontal .user-widget-label,\n"
        css += ".unlock-dialog .user-widget.horizontal .user-widget-label {\n"
        css += f"  font-size: {round(1.364 * username_scale, 3)}em;\n"
        css += f"  color: {username_color};\n"
        css += extra_font_rules
        css += "}\n"

    # Password Entry & Buttons
    if login_screen_settings['prompt-custom-style']:
        prompt_radius = max(0, min(32, int(login_screen_settings['prompt-radius'])))
        prompt_alpha = round(max(20, min(100, int(login_screen_settings['prompt-opacity']))) / 100.0, 2)
        btn_alpha = round(prompt_alpha * 0.16, 2)
        css += "\n"
        css += ".login-dialog .login-dialog-prompt-entry,\n"
        css += ".unlock-dialog .login-dialog-prompt-entry {\n"
        css += f"  border-radius: {prompt_radius}px;\n"
        css += f"  background-color: rgba(64, 64, 69, {prompt_alpha});\n"
        css += "}\n"
        css += ".login-dialog .login-button,\n"
        css += ".unlock-dialog .login-button {\n"
        css += f"  border-radius: {prompt_radius}px;\n"
        css += f"  background-color: rgba(250, 250, 251, {btn_alpha});\n"
        css += "}\n"

    # Caps Lock Warning
    if login_screen_settings['hide-caps-lock-warning']:
        css += "\n"
        css += ".caps-lock-warning-label {\n"
        css += "  color: transparent;\n"
        css += "  font-size: 0px;\n"
        css += "  padding: 0px;\n"
        css += "}\n"
    elif login_screen_settings['caps-lock-custom-color']:
        caps_color = login_screen_settings['caps-lock-color']
        css += "\n"
        css += ".caps-lock-warning-label {\n"
        css += f"  color: {caps_color};\n"
        css += "}\n"

    # Lockscreen Clock Styling
    if login_screen_settings['lock-clock-custom']:
        clock_size = max(50, min(200, int(login_screen_settings['lock-clock-size'])))
        weight_map = {'light': 300, 'normal': 400, 'bold': 700, 'extrabold': 800}
        clock_weight = weight_map.get(login_screen_settings['lock-clock-weight'], 800)
        clock_style = login_screen_settings['lock-clock-font-style']
        clock_color = login_screen_settings['lock-clock-color']
        clock_font_family = ""
        if login_screen_settings['lock-clock-custom-font']:
            c_family, _, _ = _parse_font_props(login_screen_settings['lock-clock-font'])
            if c_family:
                safe_c_family = c_family.replace('"', '\\"')
                clock_font_family = f'  font-family: "{safe_c_family}";\n'
        css += "\n"
        css += ".unlock-dialog-clock {\n"
        css += f"  color: {clock_color};\n"
        css += clock_font_family
        css += f"  font-style: {clock_style};\n"
        css += "}\n"
        css += ".unlock-dialog-clock .unlock-dialog-clock-time {\n"
        css += f"  font-size: {round(6.546 * clock_size / 100.0, 3)}em;\n"
        css += f"  font-weight: {clock_weight};\n"
        css += "}\n"
        css += ".unlock-dialog-clock .unlock-dialog-clock-date {\n"
        css += f"  font-size: {round(1.818 * clock_size / 100.0, 3)}em;\n"
        css += "}\n"

    if login_screen_settings['hide-unlock-hint']:
        css += "\n"
        css += ".unlock-dialog-clock .unlock-dialog-clock-hint {\n"
        css += "  height: 0px;\n"
        css += "  width: 0px;\n"
        css += "  margin: 0px;\n"
        css += "  padding: 0px;\n"
        css += "  font-size: 0px;\n"
        css += "  color: transparent;\n"
        css += "  background-color: transparent;\n"
        css += "}\n"

    # Custom Shell CSS Override
    if appearance_settings['custom-css-enabled'] and appearance_settings['custom-css'].strip():
        css += "\n/* Custom User CSS */\n"
        css += appearance_settings['custom-css'].strip() + "\n"

    return css


def _backup_default_shell_theme ():
    '''back up the default shell theme (if needed)'''

    logger.info(_("Backing up default shell theme …"))

    if gresource.is_unmodified(gresource.ShellGresourceFile):
        _commands.add(f"cp {gresource.ShellGresourceFile} {gresource.DefaultGresourceFile}")

    os.makedirs(env.TEMP_DIR, exist_ok=True)

    gresource.extract_default_theme(f'{env.TEMP_DIR}/default-pure')

    _commands.add(f"rm -rf {gresource.ThemesDir}/default-pure")
    _commands.add(f"mkdir -p {gresource.ThemesDir}")
    _commands.add(f"cp -r {env.TEMP_DIR}/default-pure -t {gresource.ThemesDir}")


def _gresource_apply():
    ''' Apply settings that require modification of 'gnome-shell-theme.gresource' file '''


    # If needed, back up the default shell theme

    pure_theme_not_exists = 'default-pure' not in shell_themes.theme_ids
    shell_gresource_is_stock = gresource.is_unmodified(gresource.ShellGresourceFile)

    if shell_gresource_is_stock or pure_theme_not_exists:
        _backup_default_shell_theme()


    # Apply shell theme settings

    theme_id = appearance_settings['shell-theme']
    theme_path = shell_themes.get_path(theme_id)
    shelldir   = os.path.join(theme_path, 'gnome-shell') if theme_path else None

    background_type = BackgroundType[appearance_settings['background-type']]
    background_image = None
    background_options = None
    if background_type is BackgroundType.image:
        background_image = appearance_settings['background-image']
        background_options = {
            'adjustment': appearance_settings['bg-adjustment'],
            'blur_enabled': appearance_settings['bg-blur'],
            'blur_level': appearance_settings['bg-blur-level'],
            'brightness_percent': appearance_settings['bg-brightness'],
            'vignette_enabled': appearance_settings['bg-vignette'],
            'vignette_strength': appearance_settings['bg-vignette-strength'],
            'scale_percent': appearance_settings['bg-scale'],
        }

    compiled_file = gresource.compile(shelldir,
          additional_css=get_css(),
        background_image=background_image,
      background_options=background_options,
    )


    # We need to copy the compiled gresource file instead of moving it because the
    # copy gets correct SELinux context/label where applicable and prevents breakage
    # of GDM in such situations.
    _commands.add(f"install -m644 {compiled_file} {gresource.ShellGresourceFile}")

    if gresource.UbuntuGdmGresourceFile:
        name_of_alternative = os.path.basename(gresource.UbuntuGdmGresourceFile)
        _commands.add('update-alternatives --quiet --install'
                      f' {gresource.UbuntuGdmGresourceFile}'
                      f' {name_of_alternative}'
                      f' {gresource.ShellGresourceFile}'
                      ' 0')

        _commands.add('update-alternatives --quiet --set'
                      f' {name_of_alternative}'
                      f' {gresource.ShellGresourceFile}')


def _dconf_apply():
    ''' Apply settings that are applied through 'dconf' '''

    gdm_conf_dir = "/etc/dconf/db/gdm.d"
    gdm_profile_dir = "/etc/dconf/profile"
    gdm_profile_path = f"{gdm_profile_dir}/gdm"

    temp_profile_path = f"{env.TEMP_DIR}/gdm-profile"
    with open(temp_profile_path, "w+") as temp_profile_file:
        gdm_profile_contents  = "user-db:user\n"
        gdm_profile_contents += "system-db:gdm\n"
        gdm_profile_contents += "file-db:/usr/share/gdm/greeter-dconf-defaults\n"
        temp_profile_file.write(gdm_profile_contents)

    temp_conf_path = f"{env.TEMP_DIR}/95-gdm-settings"
    with open(temp_conf_path, "w+") as temp_conf_file:

        font = font_settings['font']
        hinting = font_settings['hinting']
        icon_theme = appearance_settings['icon-theme']
        time_format = top_bar_settings['time-format']
        cursor_size = pointing_settings['cursor-size']
        cursor_theme = appearance_settings['cursor-theme']
        accent_color = appearance_settings['accent-color']
        color_scheme = "prefer-light" if appearance_settings['light-mode'] else "default"
        show_date = str(top_bar_settings['show-date']).lower()
        show_seconds = str(top_bar_settings['show-seconds']).lower()
        show_weekday = str(top_bar_settings['show-weekday']).lower()
        antialiasing = font_settings['antialiasing']
        scaling_factor = font_settings['scaling-factor']
        show_battery_percentage = str(top_bar_settings['show-battery-percentage']).lower()

        gdm_conf_contents  =  "#-------- Interface ---------\n"
        gdm_conf_contents +=  "[org/gnome/desktop/interface]\n"
        gdm_conf_contents +=  "#----------------------------\n"
        gdm_conf_contents += f"accent-color='{accent_color}'\n"
        gdm_conf_contents += f"color-scheme='{color_scheme}'\n"
        gdm_conf_contents += f"cursor-theme='{cursor_theme}'\n"
        gdm_conf_contents += f"cursor-size={cursor_size}\n"
        gdm_conf_contents += f"icon-theme='{icon_theme}'\n"
        gdm_conf_contents += f"show-battery-percentage={show_battery_percentage}\n"
        gdm_conf_contents += f"clock-show-date={show_date}\n"
        gdm_conf_contents += f"clock-show-seconds={show_seconds}\n"
        gdm_conf_contents += f"clock-show-weekday={show_weekday}\n"
        gdm_conf_contents += f"clock-format='{time_format}'\n"
        gdm_conf_contents += f"font-name='{font}'\n"
        gdm_conf_contents += f"font-antialiasing='{antialiasing}'\n"
        gdm_conf_contents += f"font-hinting='{hinting}'\n"
        gdm_conf_contents += f"text-scaling-factor={scaling_factor}\n"
        gdm_conf_contents +=  "\n"

        accessibility_menu = str(accessibility_settings['always-show-accessibility-menu']).lower()

        gdm_conf_contents +=  "#---- Accessibility ----\n"
        gdm_conf_contents +=  "[org/gnome/desktop/a11y]\n"
        gdm_conf_contents +=  "#------------------------\n"
        gdm_conf_contents += f"always-show-universal-access-status={accessibility_menu}\n"
        gdm_conf_contents +=  "\n"

        sound_theme = sound_settings['theme']
        event_sounds = str(sound_settings['event-sounds']).lower()
        feedback_sounds = str(sound_settings['feedback-sounds']).lower()
        over_amplification = str(sound_settings['over-amplification']).lower()

        gdm_conf_contents +=  "#-------- Sound ---------\n"
        gdm_conf_contents +=  "[org/gnome/desktop/sound]\n"
        gdm_conf_contents +=  "#------------------------\n"
        gdm_conf_contents += f"theme-name='{sound_theme}'\n"
        gdm_conf_contents += f"event-sounds={event_sounds}\n"
        gdm_conf_contents += f"input-feedback-sounds={feedback_sounds}\n"
        gdm_conf_contents += f"allow-volume-above-100-percent={over_amplification}\n"
        gdm_conf_contents +=  "\n"

        pointer_acceleration = mouse_settings['pointer-acceleration']
        natural_scrolling = str(mouse_settings['natural-scrolling']).lower()
        mouse_speed = mouse_settings['speed']

        gdm_conf_contents +=  "#-------------- Mouse ---------------\n"
        gdm_conf_contents +=  "[org/gnome/desktop/peripherals/mouse]\n"
        gdm_conf_contents +=  "#------------------------------------\n"
        gdm_conf_contents += f"accel-profile='{pointer_acceleration}'\n"
        gdm_conf_contents += f"natural-scroll={natural_scrolling}\n"
        gdm_conf_contents += f"speed={mouse_speed}\n"
        gdm_conf_contents +=  "\n"

        touchpad_speed = touchpad_settings['speed']
        tap_to_click = str(touchpad_settings['tap-to-click']).lower()
        natural_scrolling = str(touchpad_settings['natural-scrolling']).lower()
        two_finger_scrolling = str(touchpad_settings['two-finger-scrolling']).lower()
        disable_while_typing = str(touchpad_settings['disable-while-typing']).lower()
        enable_touchpad = touchpad_settings['enable']
        disable_on_external_mouse = touchpad_settings['disable-on-external-mouse']

        gdm_conf_contents +=  "#-------------- Touchpad ---------------\n"
        gdm_conf_contents +=  "[org/gnome/desktop/peripherals/touchpad]\n"
        gdm_conf_contents +=  "#---------------------------------------\n"
        gdm_conf_contents += f"speed={touchpad_speed}\n"
        gdm_conf_contents += f"tap-to-click={tap_to_click}\n"
        gdm_conf_contents += f"natural-scroll={natural_scrolling}\n"
        gdm_conf_contents += f"two-finger-scrolling-enabled={two_finger_scrolling}\n"
        gdm_conf_contents += f"disable-while-typing={disable_while_typing}\n"
        if not enable_touchpad:
            gdm_conf_contents += f"send-events='disabled'\n"
        elif disable_on_external_mouse:
             gdm_conf_contents += f"send-events='disabled-on-external-mouse'\n"
        else:
             gdm_conf_contents += f"send-events='enabled'\n"


        gdm_conf_contents +=  "\n"

        power_button_action = power_settings['power-button-action']
        auto_power_saver = str(power_settings['auto-power-saver']).lower()
        dim_screen = str(power_settings['dim-screen']).lower()
        idle_delay = int(power_settings['idle-delay'] * 60) if power_settings['blank-screen'] else 0
        sleep_type_on_ac = 'suspend' if power_settings['suspend-on-ac'] else 'nothing'
        suspend_on_ac_delay = int(power_settings['suspend-on-ac-delay'] * 60)
        sleep_type_on_battery = 'suspend' if power_settings['suspend-on-battery'] else 'nothing'
        suspend_on_battery_delay = int(power_settings['suspend-on-battery-delay'] * 60)

        gdm_conf_contents +=  "#---------------- Power -----------------\n"
        gdm_conf_contents +=  "[org/gnome/settings-daemon/plugins/power]\n"
        gdm_conf_contents +=  "#----------------------------------------\n"
        gdm_conf_contents += f"power-button-action='{power_button_action}'\n"
        gdm_conf_contents += f"power-saver-profile-on-low-battery={auto_power_saver}\n"
        gdm_conf_contents += f"dim-screen={dim_screen}\n"
        gdm_conf_contents += f"sleep-inactive-ac-type='{sleep_type_on_ac}'\n"
        gdm_conf_contents += f"sleep-inactive-ac-timeout={suspend_on_ac_delay}\n"
        gdm_conf_contents += f"sleep-inactive-battery-type='{sleep_type_on_battery}'\n"
        gdm_conf_contents += f"sleep-inactive-battery-timeout={suspend_on_battery_delay}\n"
        gdm_conf_contents +=  "\n"
        gdm_conf_contents +=  "#--------------- Session ----------------\n"
        gdm_conf_contents +=  "[org/gnome/desktop/session]\n"
        gdm_conf_contents +=  "#----------------------------------------\n"
        gdm_conf_contents += f"idle-delay={idle_delay}\n"
        gdm_conf_contents +=  "\n"

        enabled = str(night_light_settings['enabled']).lower()
        temperature = round(night_light_settings['temperature'])
        schedule_automatic = str(night_light_settings['schedule-automatic']).lower()
        schedule_from  = night_light_settings['start-hour']
        schedule_from += night_light_settings['start-minute'] / 60
        schedule_to  = night_light_settings['end-hour']
        schedule_to += night_light_settings['end-minute'] / 60

        gdm_conf_contents +=  "#------------- Night Light --------------\n"
        gdm_conf_contents +=  "[org/gnome/settings-daemon/plugins/color]\n"
        gdm_conf_contents +=  "#----------------------------------------\n"
        gdm_conf_contents += f"night-light-enabled={enabled}\n"
        gdm_conf_contents += f"night-light-temperature=uint32 {temperature}\n"
        gdm_conf_contents += f"night-light-schedule-automatic={schedule_automatic}\n"
        gdm_conf_contents += f"night-light-schedule-from={schedule_from}\n"
        gdm_conf_contents += f"night-light-schedule-to={schedule_to}\n"
        gdm_conf_contents +=  "\n"

        enable_logo = login_screen_settings['enable-logo']
        logo = '/etc/gdm-logo' if enable_logo else ''
        logo_file = login_screen_settings['logo'].removeprefix(env.HOST_ROOT)
        enable_welcome_message = str(login_screen_settings['enable-welcome-message']).lower()
        welcome_message = login_screen_settings['welcome-message'].replace("'", r"\'")
        disable_restart_buttons = str(login_screen_settings['disable-restart-buttons']).lower()
        disable_user_list = str(login_screen_settings['disable-user-list']).lower()
        enable_fingerprint_authentication = (
            str(login_screen_settings['enable-fingerprint-authentication']).lower()
        )
        allowed_failures = int(login_screen_settings['allowed-failures'])
        show_notifications = str(login_screen_settings['show-notifications-on-lockscreen']).lower()
        allow_user_switching = str(login_screen_settings['allow-user-switching']).lower()

        gdm_conf_contents +=  "#----- Login Screen ----\n"
        gdm_conf_contents +=  "[org/gnome/login-screen]\n"
        gdm_conf_contents +=  "#-----------------------\n"
        gdm_conf_contents += f"logo='{logo}'\n"
        gdm_conf_contents += f"banner-message-enable={enable_welcome_message}\n"
        gdm_conf_contents += f"banner-message-text='{welcome_message}'\n"
        gdm_conf_contents += f"disable-restart-buttons={disable_restart_buttons}\n"
        gdm_conf_contents += f"disable-user-list={disable_user_list}\n"
        gdm_conf_contents += (
            f"enable-fingerprint-authentication={enable_fingerprint_authentication}\n"
        )
        gdm_conf_contents += f"allowed-failures={allowed_failures}\n"
        gdm_conf_contents +=  "\n"
        gdm_conf_contents +=  "#---- Notifications ----\n"
        gdm_conf_contents +=  "[org/gnome/desktop/notifications]\n"
        gdm_conf_contents +=  "#-----------------------\n"
        gdm_conf_contents += f"show-in-lock-screen={show_notifications}\n"
        gdm_conf_contents +=  "\n"
        gdm_conf_contents +=  "#----- Screensaver -----\n"
        gdm_conf_contents +=  "[org/gnome/desktop/screensaver]\n"
        gdm_conf_contents +=  "#-----------------------\n"
        gdm_conf_contents += f"user-switch-enabled={allow_user_switching}\n"
        
        temp_conf_file.write(gdm_conf_contents)

    if enable_logo and logo_file:
        if not os.path.exists(logo_file):
            raise LogoImageNotFoundError(2, 'No such file', logo_file)

        logo_temp = os.path.join(env.TEMP_DIR, 'logo.temp')
        shutil.copy(logo_file, logo_temp)
        _commands.add(f"install -m644 '{logo_temp}' -T '{logo}'")

    overriding_files = get_overriding_files()
    if overriding_files:
        _commands.add('rm', *overriding_files)

    _commands.add(f"install -Dm644 '{temp_conf_path}' -t '{gdm_conf_dir}'")
    _commands.add(f"install -Dm644 '{temp_profile_path}' -T '{gdm_profile_path}'")
    _commands.add("dconf update")


def apply() -> bool:
    ''' Apply all settings '''

    _gresource_apply()
    _dconf_apply()

    result = _commands.run()

    if result:
        # When we change GDM shell theme it becomes the default theme but for the users
        # who didn't want to change shell theme for their session, we need to set it to a
        # pure/original version of the default shell theme
        # Note: We don't want to change user's shell theme if user set it explicitly to
        # default in order to match their GDM theme
        if user_settings := _GSettings('org.gnome.shell.extensions.user-theme'):
            if (user_settings['name'] == ''
            and main_settings["never-applied"]):
                user_settings['name'] = 'default-pure'

        _set_host_gsetting(
            'org.gnome.desktop.notifications',
            'show-in-lock-screen',
            login_screen_settings['show-notifications-on-lockscreen'],
        )
        _set_host_gsetting(
            'org.gnome.desktop.screensaver',
            'user-switch-enabled',
            login_screen_settings['allow-user-switching'],
        )

        main_settings["never-applied"] = False

        '''Save settings to GSettings of this app'''
        for settings in all_settings:
            settings.apply()

    return result


def apply_user_display_settings() -> bool:
    ''' Apply user's current display settings '''

    user_monitors_xml = os.path.join(env.XDG_CONFIG_HOME, 'monitors.xml')

    if not os.path.isfile(user_monitors_xml):
        raise FileNotFoundError(2, 'No such file or directory', user_monitors_xml)

    with open(user_monitors_xml) as monitors_xml:
        if monitors_xml.read() == '':
            raise FileNotFoundError(2, 'File is empty', user_monitors_xml)

    temp_monitors_xml = os.path.join(env.TEMP_DIR, 'monitors.xml')
    shutil.copyfile(user_monitors_xml, temp_monitors_xml)
    os.chmod(temp_monitors_xml, 0o644)

    _commands.add(['machinectl', 'shell', f'{gresource.GdmUsername}@', '/usr/bin/env',
                     'gsettings', 'set', 'org.gnome.mutter', 'experimental-features',
                     '"[\'scale-monitor-framebuffer\']"',
                     '&>/dev/null',
                   ])

    if _is_gnome_49_or_newer():
        _commands.add(['install', '-Dm644', temp_monitors_xml, '/etc/xdg/monitors.xml'])
    else:
        _commands.add(['install', '-Dm644',
                         '-o', gresource.GdmUsername,
                         temp_monitors_xml,
                         f'~{gresource.GdmUsername}/.config/monitors.xml',
                       ])

    return _commands.run()


def reset() -> bool:
    if gresource.UbuntuGdmGresourceFile:
        _commands.add(['update-alternatives',  '--quiet',  '--remove',
                          os.path.basename(gresource.UbuntuGdmGresourceFile),
                          gresource.ShellGresourceFile,
                       ])

    if os.path.exists(gresource.DefaultGresourceFile):
        _commands.add(['mv', '-f', gresource.DefaultGresourceFile, gresource.ShellGresourceFile])

    _commands.add("rm -f /etc/dconf/profile/gdm")
    _commands.add("rm -f /etc/dconf/db/gdm.d/95-gdm-settings")
    _commands.add("dconf update")

    if _commands.run():

        for settings in all_settings:
            for key in settings.props.settings_schema.list_keys():
                settings.reset(key)
            settings.apply()

        return True

    return False


def get_overriding_files():
    gdm_conf_dir = "/etc/dconf/db/gdm.d"
    our_config = os.path.join(gdm_conf_dir, '95-gdm-settings')
    overriding_files = []

    if os.path.isdir (env.HOST_ROOT + gdm_conf_dir):
        files = set()
        for dirpath, dirnames, filenames in os.walk(env.HOST_ROOT + gdm_conf_dir):
            for filename in filenames:
                files.add(os.path.join(dirpath.removeprefix(env.HOST_ROOT), filename))
        files.add(our_config)

        sorted_files = sorted (files)
        index_of_next_file = sorted_files.index(our_config) + 1
        overriding_files = sorted_files[index_of_next_file:]

    return overriding_files
