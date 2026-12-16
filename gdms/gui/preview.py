'''Live lockscreen & login preview widget using Cairo and cached thumbnails'''

import math
import os
import logging

import cairo
from gi.repository import Gdk, Gtk

from gdms.enums import BackgroundType
from gdms import image_utils
from gdms.settings import appearance_settings, login_screen_settings, top_bar_settings, _parse_font_props

logger = logging.getLogger(__name__)

_ACCENT_RGB = {
    'blue': (0.208, 0.518, 0.894),
    'teal': (0.129, 0.565, 0.643),
    'green': (0.227, 0.580, 0.290),
    'yellow': (0.784, 0.545, 0.000),
    'orange': (0.902, 0.380, 0.000),
    'red': (0.878, 0.106, 0.141),
    'pink': (0.835, 0.380, 0.600),
    'purple': (0.569, 0.255, 0.675),
    'slate': (0.435, 0.514, 0.588),
}


def _parse_rgba(color_str: str, fallback=(0.133, 0.133, 0.149, 1.0)) -> tuple[float, float, float, float]:
    rgba = Gdk.RGBA()
    if color_str and rgba.parse(color_str):
        return (rgba.red, rgba.green, rgba.blue, rgba.alpha)
    return fallback


def _rounded_rect_path(cr: cairo.Context, x: float, y: float, w: float, h: float, radius: float) -> None:
    r = max(0.0, min(radius, min(w, h) / 2.0))
    if r <= 0:
        cr.rectangle(x, y, w, h)
        return
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


class LockscreenPreview(Gtk.DrawingArea):
    '''Compact real-time preview of wallpaper, glass panel, top bar, and avatar styling.'''

    __gtype_name__ = 'LockscreenPreview'

    def __init__(self, **props):
        super().__init__(**props)
        self._mon_w, self._mon_h = image_utils.get_primary_monitor_size()
        aspect = (self._mon_w / self._mon_h) if self._mon_h > 0 else (16 / 9)
        preview_h = 200
        preview_w = max(240, min(420, round(preview_h * aspect)))
        self.set_content_width(preview_w)
        self.set_content_height(preview_h)
        self.set_hexpand(False)
        self.set_halign(Gtk.Align.CENTER)
        self.set_valign(Gtk.Align.CENTER)
        self.set_draw_func(self._on_draw)

        self._thumb_cache_key = None
        self._thumb_pil = None
        self._processed_cache_key = None
        self._processed_surface = None

        for gset in (appearance_settings, login_screen_settings, top_bar_settings):
            gset.connect('changed', self._on_setting_changed)

    def _on_setting_changed(self, *args):
        self.queue_draw()

    def _get_base_thumbnail(self, image_path: str):
        if not image_path or not os.path.isfile(image_path):
            return None

        try:
            mtime = os.path.getmtime(image_path)
        except OSError:
            return None

        key = (image_path, mtime)
        if key == self._thumb_cache_key and self._thumb_pil is not None:
            return self._thumb_pil

        if image_utils.HAS_PIL:
            try:
                from PIL import Image, ImageOps
                with Image.open(image_path) as opened:
                    img = ImageOps.exif_transpose(opened)
                    img.thumbnail((480, 270), Image.Resampling.BILINEAR)
                    self._thumb_pil = ('pil', img.convert('RGBA' if 'A' in img.getbands() else 'RGB'))
                    self._thumb_cache_key = key
                    return self._thumb_pil
            except Exception:
                logger.debug('Preview Pillow load failed for %s; falling back to GdkPixbuf', image_path, exc_info=True)

        try:
            from gi.repository import GdkPixbuf
            pixbuf = GdkPixbuf.Pixbuf.new_from_file_at_scale(image_path, 480, 270, True)
            oriented = pixbuf.apply_embedded_orientation()
            if oriented is not None:
                pixbuf = oriented
            self._thumb_pil = ('pixbuf', pixbuf)
            self._thumb_cache_key = key
            return self._thumb_pil
        except Exception:
            logger.debug('Preview GdkPixbuf load failed for %s', image_path, exc_info=True)

        return None

    def _get_processed_surface(self, image_path: str, preview_w: int, preview_h: int) -> cairo.ImageSurface | None:
        cached = self._get_base_thumbnail(image_path)
        if cached is None:
            return None

        adj = appearance_settings['bg-adjustment']
        blur_enabled = appearance_settings['bg-blur']
        blur_level = appearance_settings['bg-blur-level']
        brightness = appearance_settings['bg-brightness']
        vignette = appearance_settings['bg-vignette']
        vignette_strength = appearance_settings['bg-vignette-strength']
        scale_percent = appearance_settings['bg-scale']

        proc_key = (
            self._thumb_cache_key,
            adj,
            blur_enabled,
            blur_level,
            brightness,
            vignette,
            vignette_strength,
            scale_percent,
            round(preview_w),
            round(preview_h),
        )
        if proc_key == self._processed_cache_key and self._processed_surface is not None:
            return self._processed_surface

        kind, obj = cached
        if kind == 'pil':
            processed = image_utils.process_pil_image(
                obj,
                adjustment=adj,
                blur_enabled=blur_enabled,
                blur_level=blur_level,
                brightness_percent=brightness,
                vignette_enabled=vignette,
                vignette_strength=vignette_strength,
                scale_percent=scale_percent,
                target_size=(max(1, round(preview_w)), max(1, round(preview_h))),
            )
            rgba = processed.convert('RGBA')
            r, g, b, a = rgba.split()
            from PIL import Image
            bgra = Image.merge('RGBA', (b, g, r, a)).tobytes()
            surface = cairo.ImageSurface.create_for_data(
                bytearray(bgra),
                cairo.FORMAT_ARGB32,
                rgba.width,
                rgba.height,
            )
        else:
            from gi.repository import GdkPixbuf
            pixbuf = obj
            if blur_enabled:
                ow, oh = pixbuf.get_width(), pixbuf.get_height()
                rad = image_utils._blur_radius(ow, oh, blur_level)
                df = max(2.0, rad * 0.9)
                sw, sh = max(4, round(ow / df)), max(4, round(oh / df))
                small = pixbuf.scale_simple(sw, sh, GdkPixbuf.InterpType.BILINEAR)
                if small is not None:
                    up = small.scale_simple(ow, oh, GdkPixbuf.InterpType.BILINEAR)
                    if up is not None:
                        pixbuf = up
            if brightness < 100 or vignette:
                pixbuf = image_utils._apply_pixbuf_brightness_vignette(pixbuf, brightness, vignette, vignette_strength)
            surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, pixbuf.get_width(), pixbuf.get_height())
            tmp_cr = cairo.Context(surface)
            Gdk.cairo_set_source_pixbuf(tmp_cr, pixbuf, 0, 0)
            tmp_cr.paint()

        self._processed_cache_key = proc_key
        self._processed_surface = surface
        return surface

    def _draw_background(self, cr: cairo.Context, width: float, height: float) -> None:
        bg_type = BackgroundType[appearance_settings['background-type']]

        if bg_type is BackgroundType.color:
            r, g, b, a = _parse_rgba(appearance_settings['background-color'])
            cr.set_source_rgba(r, g, b, a)
            cr.paint()
            return

        if bg_type is BackgroundType.default:
            cr.set_source_rgb(0.133, 0.133, 0.149)
            cr.paint()
            return

        # BackgroundType.image
        fill_r, fill_g, fill_b, fill_a = _parse_rgba(appearance_settings['bg-fill-color'])
        cr.set_source_rgba(fill_r, fill_g, fill_b, fill_a)
        cr.paint()

        image_path = appearance_settings['background-image']
        surface = self._get_processed_surface(image_path, width, height)
        if surface is None:
            return

        img_w = surface.get_width()
        img_h = surface.get_height()
        if img_w <= 0 or img_h <= 0:
            return

        adj = appearance_settings['bg-adjustment']
        pos = appearance_settings['bg-position']

        if adj == 'repeat':
            # Scale down repeat tiles proportionally relative to monitor width
            tile_scale = width / max(1.0, float(self._mon_w))
            pat = cairo.SurfacePattern(surface)
            pat.set_extend(cairo.EXTEND_REPEAT)
            mat = cairo.Matrix()
            mat.scale(1.0 / max(0.05, tile_scale), 1.0 / max(0.05, tile_scale))
            pat.set_matrix(mat)
            cr.set_source(pat)
            cr.paint()
            return

        if adj in ('zoom', 'stretched'):
            scale = max(width / img_w, height / img_h)
        elif adj == 'scaled':
            scale = min(width / img_w, height / img_h)
        else:  # centered
            scale = width / max(1.0, float(self._mon_w))

        draw_w = img_w * scale
        draw_h = img_h * scale

        if pos == 'left':
            dx, dy = 0.0, (height - draw_h) / 2.0
        elif pos == 'right':
            dx, dy = width - draw_w, (height - draw_h) / 2.0
        elif pos == 'top':
            dx, dy = (width - draw_w) / 2.0, 0.0
        elif pos == 'bottom':
            dx, dy = (width - draw_w) / 2.0, height - draw_h
        else:
            dx, dy = (width - draw_w) / 2.0, (height - draw_h) / 2.0

        cr.save()
        cr.translate(dx, dy)
        cr.scale(scale, scale)
        cr.set_source_surface(surface, 0, 0)
        cr.paint()
        cr.restore()

    def _draw_top_bar(self, cr: cairo.Context, width: float) -> None:
        if top_bar_settings['hide-on-lockscreen']:
            return

        bar_h = 18.0
        if top_bar_settings['transparent-on-lockscreen']:
            cr.set_source_rgba(0, 0, 0, 0)
        elif top_bar_settings['change-background-color']:
            r, g, b, a = _parse_rgba(top_bar_settings['background-color'], (0, 0, 0, 1))
            cr.set_source_rgba(r, g, b, a)
        else:
            cr.set_source_rgba(0, 0, 0, 0.4)
        cr.rectangle(0, 0, width, bar_h)
        cr.fill()

        if top_bar_settings['change-text-color']:
            tr, tg, tb, ta = _parse_rgba(top_bar_settings['text-color'], (1, 1, 1, 1))
        else:
            tr, tg, tb, ta = (1.0, 1.0, 1.0, 0.92)
        cr.set_source_rgba(tr, tg, tb, ta)
        cr.select_font_face('Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(9.0)
        text = '12:00'
        ext = cr.text_extents(text)
        cr.move_to((width - ext.width) / 2.0, 12.5)
        cr.show_text(text)

    def _on_draw(self, area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int) -> None:
        if width <= 0 or height <= 0:
            return

        cr.save()
        _rounded_rect_path(cr, 0, 0, width, height, 12)
        cr.clip()

        self._draw_background(cr, width, height)
        self._draw_top_bar(cr, width)

        # Mini Avatar metrics (computed first so outer card can scale with avatar)
        avatar_px = (
            max(64, min(240, int(login_screen_settings['avatar-size'])))
            if login_screen_settings['custom-avatar-size']
            else 160
        )
        avatar_extra = max(0, avatar_px - 160)
        avatar_draw = max(20.0, min(58.0, avatar_px * 0.23))

        # Mini Login Card / Outer Panel
        card_w = min(width * 0.72, 184.0 + avatar_extra * 0.25)
        card_h = min(height * 0.78, height * 0.64 + avatar_extra * 0.22)
        card_x = (width - card_w) / 2.0
        card_y = (height - card_h) / 2.0 + 7.0
        card_enabled = appearance_settings['login-card-enabled']
        card_style = appearance_settings['login-card-style']

        if card_enabled and card_style in ('outer', 'both'):
            cr_r, cr_g, cr_b, cr_a = _parse_rgba(appearance_settings['login-card-color'], (1, 1, 1, 0.08))
            radius = appearance_settings['login-card-radius'] * 0.45
            _rounded_rect_path(cr, card_x, card_y, card_w, card_h, radius)
            cr.set_source_rgba(cr_r, cr_g, cr_b, cr_a)
            cr.fill_preserve()
            if appearance_settings['login-card-border']:
                cr.set_source_rgba(1, 1, 1, 0.18)
                cr.set_line_width(1.0)
                cr.stroke()
            else:
                cr.new_path()

        ax = (width - avatar_draw) / 2.0
        ay = card_y + 14.0

        shape = login_screen_settings['avatar-shape']
        if shape == 'circle':
            avatar_radius = avatar_draw / 2.0
        elif shape == 'squircle':
            avatar_radius = max(4.0, avatar_draw * 0.22)
        else:
            avatar_radius = 0.0

        _rounded_rect_path(cr, ax, ay, avatar_draw, avatar_draw, avatar_radius)
        cr.set_source_rgba(1, 1, 1, 0.18)
        cr.fill_preserve()

        if login_screen_settings['avatar-ring-enabled']:
            if login_screen_settings['avatar-ring-use-accent']:
                accent = appearance_settings['accent-color']
                rr, rg, rb = _ACCENT_RGB.get(accent, (0.208, 0.518, 0.894))
                ra = 1.0
            else:
                rr, rg, rb, ra = _parse_rgba(login_screen_settings['avatar-ring-color'], (1, 1, 1, 1))
            cr.set_source_rgba(rr, rg, rb, ra)
            ring_w = max(1, min(4, int(login_screen_settings['avatar-ring-width'])))
            cr.set_line_width(max(1.0, ring_w * 0.75))
            cr.stroke()
        else:
            cr.new_path()

        # Mini user silhouette inside avatar
        cr.set_source_rgba(1, 1, 1, 0.72)
        cr.arc(width / 2.0, ay + avatar_draw * 0.38, avatar_draw * 0.16, 0, 2 * math.pi)
        cr.fill()
        cr.arc(width / 2.0, ay + avatar_draw * 0.82, avatar_draw * 0.28, math.pi, 2 * math.pi)
        cr.fill()

        # Username
        name_y = ay + avatar_draw + 16.0
        font_family = 'Sans'
        font_slant = cairo.FONT_SLANT_NORMAL
        font_weight = cairo.FONT_WEIGHT_BOLD
        if login_screen_settings['username-custom-style']:
            ur, ug, ub, ua = _parse_rgba(login_screen_settings['username-color'], (0.98, 0.98, 0.98, 1))
            u_scale = login_screen_settings['username-scale']
            use_custom_font = login_screen_settings['username-custom-font']
            fd_family, fd_style, fd_weight = (
                _parse_font_props(login_screen_settings['username-font'])
                if use_custom_font
                else (None, 'normal', 400)
            )
            if use_custom_font and fd_family:
                font_family = fd_family
            u_style = login_screen_settings['username-font-style']
            resolved_style = fd_style if (u_style == 'auto' and use_custom_font) else u_style
            if resolved_style == 'italic':
                font_slant = cairo.FONT_SLANT_ITALIC
            elif resolved_style == 'oblique':
                font_slant = cairo.FONT_SLANT_OBLIQUE
            u_weight = login_screen_settings['username-font-weight']
            if u_weight in ('light', 'normal'):
                font_weight = cairo.FONT_WEIGHT_NORMAL
            elif u_weight == 'auto' and use_custom_font and fd_weight < 600:
                font_weight = cairo.FONT_WEIGHT_NORMAL
        else:
            ur, ug, ub, ua = (0.98, 0.98, 0.98, 0.95)
            u_scale = 1.0
        cr.set_source_rgba(ur, ug, ub, ua)
        cr.select_font_face(font_family, font_slant, font_weight)
        cr.set_font_size(10.0 * max(0.8, min(1.5, u_scale)))
        uname = 'User'
        ext = cr.text_extents(uname)
        cr.move_to((width - ext.width) / 2.0, name_y)
        cr.show_text(uname)

        # Password pill / inner box
        entry_w = min(card_w - 28.0, 140.0)
        entry_h = 16.0
        entry_x = (width - entry_w) / 2.0
        entry_y = min(height - 26.0, name_y + 10.0)
        if card_enabled and card_style in ('inner', 'both'):
            ir, ig, ib, ia = _parse_rgba(appearance_settings['login-card-color'], (1, 1, 1, 0.08))
            entry_radius = min(appearance_settings['login-card-radius'], 24) * 0.4
            _rounded_rect_path(cr, entry_x, entry_y, entry_w, entry_h, entry_radius)
            cr.set_source_rgba(ir, ig, ib, ia)
            cr.fill_preserve()
            if appearance_settings['login-card-border']:
                cr.set_source_rgba(1, 1, 1, 0.18)
                cr.set_line_width(1.0)
                cr.stroke()
            else:
                cr.new_path()
        else:
            if login_screen_settings['prompt-custom-style']:
                entry_radius = login_screen_settings['prompt-radius'] * 0.4
                entry_alpha = login_screen_settings['prompt-opacity'] / 100.0 * 0.5
            else:
                entry_radius = 4.0
                entry_alpha = 0.28
            _rounded_rect_path(cr, entry_x, entry_y, entry_w, entry_h, entry_radius)
            cr.set_source_rgba(1, 1, 1, entry_alpha)
            cr.fill()

        cr.restore()

        # Outer frame border
        _rounded_rect_path(cr, 0.5, 0.5, width - 1, height - 1, 12)
        cr.set_source_rgba(1, 1, 1, 0.14)
        cr.set_line_width(1.0)
        cr.stroke()
