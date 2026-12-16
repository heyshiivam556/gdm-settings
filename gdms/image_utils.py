'''Image processing helpers for GDM background preparation (blur, brightness, vignette, stretch, scale)'''

import os
import shutil
import logging
import xml.etree.ElementTree as ET

logger = logging.getLogger(__name__)

try:
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def get_primary_monitor_size() -> tuple[int, int]:
    '''Return the primary monitor physical pixel size (width, height), or (1920, 1080).'''

    try:
        import gi
        gi.require_version('Gdk', '4.0')
        from gi.repository import Gdk

        if display := Gdk.Display.get_default():
            monitors = display.get_monitors()
            if monitors.get_n_items() > 0:
                monitor = monitors.get_item(0)
                geom = monitor.get_geometry()
                scale = monitor.get_scale_factor() or 1
                if geom.width > 0 and geom.height > 0:
                    return (geom.width * scale, geom.height * scale)
    except Exception:
        logger.debug('Could not query Gdk monitor geometry', exc_info=True)

    config_home = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    monitors_xml = os.path.join(config_home, 'monitors.xml')
    if os.path.isfile(monitors_xml):
        try:
            tree = ET.parse(monitors_xml)
            for logical in tree.findall('.//logicalmonitor'):
                mode = logical.find('./monitor/mode')
                if mode is None:
                    continue
                width_el = mode.find('width')
                height_el = mode.find('height')
                if width_el is not None and height_el is not None:
                    w = int(width_el.text)
                    h = int(height_el.text)
                    if w > 0 and h > 0:
                        return (w, h)
        except Exception:
            logger.debug('Could not parse monitors.xml', exc_info=True)

    return (1920, 1080)


def _stretched_dimensions(width: int, height: int, target_size: tuple[int, int]) -> tuple[int, int]:
    '''Compute dimensions that match target_size aspect ratio without downscaling detail.'''
    target_w, target_h = target_size
    if target_w <= 0 or target_h <= 0:
        return (width, height)

    target_ratio = target_w / target_h
    current_ratio = width / height

    if current_ratio > target_ratio:
        return (width, max(1, round(width / target_ratio)))
    return (max(1, round(height * target_ratio)), height)


def _blur_radius(width: int, height: int, blur_level: int) -> float:
    '''Compute resolution-normalized Gaussian blur radius for blur_level in 1..100.'''
    clamped = max(1, min(100, int(blur_level)))
    return max(1.0, (clamped / 100.0) * (max(width, height) * 0.035))


def _build_vignette_mask_pil(size: tuple[int, int], strength_percent: int) -> 'Image.Image':
    '''Create a smooth radial alpha mask for edge darkening at low cost.'''
    strength = max(0.0, min(1.0, strength_percent / 100.0)) * 0.85
    grid_size = 128
    half = (grid_size - 1) / 2.0
    max_dist_sq = 2.0
    alpha_bytes = bytearray(grid_size * grid_size)

    idx = 0
    for y in range(grid_size):
        dy = (y - half) / half
        dy_sq = dy * dy
        for x in range(grid_size):
            dx = (x - half) / half
            dist_norm = (dx * dx + dy_sq) / max_dist_sq
            # Smooth quadratic falloff from transparent center to darkened corners
            alpha = int(round(255 * strength * (dist_norm ** 1.4)))
            alpha_bytes[idx] = max(0, min(255, alpha))
            idx += 1

    small_mask = Image.frombytes('L', (grid_size, grid_size), bytes(alpha_bytes))
    return small_mask.resize(size, Image.Resampling.BILINEAR)


def process_pil_image(
    img: 'Image.Image',
    *,
    adjustment: str = 'zoom',
    blur_enabled: bool = False,
    blur_level: int = 25,
    brightness_percent: int = 100,
    vignette_enabled: bool = False,
    vignette_strength: int = 40,
    scale_percent: int = 100,
    target_size: tuple[int, int] = (1920, 1080),
) -> 'Image.Image':
    '''Apply configured wallpaper effects and sizing transforms to a PIL Image.'''
    img = img.convert('RGBA' if 'A' in img.getbands() else 'RGB')

    if blur_enabled:
        radius = _blur_radius(img.width, img.height, blur_level)
        img = img.filter(ImageFilter.GaussianBlur(radius=radius))

    if brightness_percent < 100:
        factor = max(0.3, min(1.0, brightness_percent / 100.0))
        img = ImageEnhance.Brightness(img).enhance(factor)

    if vignette_enabled:
        mask = _build_vignette_mask_pil(img.size, vignette_strength)
        dark_overlay = Image.new(img.mode, img.size, (0, 0, 0, 255) if img.mode == 'RGBA' else (0, 0, 0))
        img = Image.composite(dark_overlay, img, mask)

    if adjustment == 'stretched':
        new_w, new_h = _stretched_dimensions(img.width, img.height, target_size)
        if (new_w, new_h) != (img.width, img.height):
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    if scale_percent != 100:
        factor = scale_percent / 100.0
        if adjustment in ('centered', 'repeat'):
            new_w = max(1, round(img.width * factor))
            new_h = max(1, round(img.height * factor))
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        elif scale_percent > 100:
            crop_w = max(1, round(img.width / factor))
            crop_h = max(1, round(img.height / factor))
            left = (img.width - crop_w) // 2
            top = (img.height - crop_h) // 2
            img = img.crop((left, top, left + crop_w, top + crop_h))
        else:
            canvas_w = max(img.width, round(img.width / factor))
            canvas_h = max(img.height, round(img.height / factor))
            canvas = Image.new('RGBA', (canvas_w, canvas_h), (0, 0, 0, 0))
            offset = ((canvas_w - img.width) // 2, (canvas_h - img.height) // 2)
            rgba = img if img.mode == 'RGBA' else img.convert('RGBA')
            canvas.paste(rgba, offset, rgba)
            img = canvas

    return img


def _prepare_with_pil(src_path: str, dst_path: str, **kwargs) -> None:
    with Image.open(src_path) as opened:
        img = ImageOps.exif_transpose(opened)
        processed = process_pil_image(img, **kwargs)
    processed.save(dst_path, format='PNG', compress_level=3)


def _apply_pixbuf_brightness_vignette(pixbuf, brightness_percent: int, vignette_enabled: bool, vignette_strength: int):
    import math
    import cairo
    import gi
    gi.require_version('Gdk', '4.0')
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import Gdk, GdkPixbuf

    w, h = pixbuf.get_width(), pixbuf.get_height()
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surface)
    Gdk.cairo_set_source_pixbuf(cr, pixbuf, 0, 0)
    cr.paint()

    if brightness_percent < 100:
        darkness = max(0.0, min(0.7, 1.0 - (brightness_percent / 100.0)))
        cr.set_source_rgba(0, 0, 0, darkness)
        cr.paint()

    if vignette_enabled:
        strength = max(0.0, min(1.0, vignette_strength / 100.0)) * 0.85
        cx, cy = w / 2.0, h / 2.0
        radius = math.hypot(cx, cy)
        pat = cairo.RadialGradient(cx, cy, radius * 0.25, cx, cy, radius)
        pat.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
        pat.add_color_stop_rgba(1.0, 0, 0, 0, strength)
        cr.set_source(pat)
        cr.paint()

    return Gdk.pixbuf_get_from_surface(surface, 0, 0, w, h)


def _prepare_with_pixbuf(
    src_path: str,
    dst_path: str,
    *,
    adjustment: str,
    blur_enabled: bool,
    blur_level: int,
    brightness_percent: int,
    vignette_enabled: bool,
    vignette_strength: int,
    scale_percent: int,
    target_size: tuple[int, int],
) -> None:
    import gi
    gi.require_version('GdkPixbuf', '2.0')
    from gi.repository import GdkPixbuf

    pixbuf = GdkPixbuf.Pixbuf.new_from_file(src_path)
    oriented = pixbuf.apply_embedded_orientation()
    if oriented is not None:
        pixbuf = oriented

    if blur_enabled:
        orig_w, orig_h = pixbuf.get_width(), pixbuf.get_height()
        radius = _blur_radius(orig_w, orig_h, blur_level)
        down_factor = max(2.0, radius * 0.9)
        small_w = max(4, round(orig_w / down_factor))
        small_h = max(4, round(orig_h / down_factor))
        small = pixbuf.scale_simple(small_w, small_h, GdkPixbuf.InterpType.BILINEAR)
        if small is not None:
            upscaled = small.scale_simple(orig_w, orig_h, GdkPixbuf.InterpType.BILINEAR)
            if upscaled is not None:
                pixbuf = upscaled

    if brightness_percent < 100 or vignette_enabled:
        pixbuf = _apply_pixbuf_brightness_vignette(pixbuf, brightness_percent, vignette_enabled, vignette_strength)

    if adjustment == 'stretched':
        new_w, new_h = _stretched_dimensions(pixbuf.get_width(), pixbuf.get_height(), target_size)
        if (new_w, new_h) != (pixbuf.get_width(), pixbuf.get_height()):
            stretched = pixbuf.scale_simple(new_w, new_h, GdkPixbuf.InterpType.BILINEAR)
            if stretched is not None:
                pixbuf = stretched

    if scale_percent != 100:
        w, h = pixbuf.get_width(), pixbuf.get_height()
        factor = scale_percent / 100.0
        if adjustment in ('centered', 'repeat'):
            new_w = max(1, round(w * factor))
            new_h = max(1, round(h * factor))
            scaled = pixbuf.scale_simple(new_w, new_h, GdkPixbuf.InterpType.BILINEAR)
            if scaled is not None:
                pixbuf = scaled
        elif scale_percent > 100:
            crop_w = max(1, round(w / factor))
            crop_h = max(1, round(h / factor))
            left = (w - crop_w) // 2
            top = (h - crop_h) // 2
            pixbuf = pixbuf.new_subpixbuf(left, top, crop_w, crop_h).copy()
        else:
            canvas_w = max(w, round(w / factor))
            canvas_h = max(h, round(h / factor))
            canvas = GdkPixbuf.Pixbuf.new(GdkPixbuf.Colorspace.RGB, True, 8, canvas_w, canvas_h)
            canvas.fill(0x00000000)
            offset_x = (canvas_w - w) // 2
            offset_y = (canvas_h - h) // 2
            if not pixbuf.get_has_alpha():
                pixbuf = pixbuf.add_alpha(False, 0, 0, 0)
            pixbuf.composite(
                canvas,
                offset_x,
                offset_y,
                w,
                h,
                offset_x,
                offset_y,
                1.0,
                1.0,
                GdkPixbuf.InterpType.NEAREST,
                255,
            )
            pixbuf = canvas

    pixbuf.savev(dst_path, 'png', [], [])


def prepare_background_image(
    src_path: str,
    dst_path: str,
    *,
    adjustment: str = 'zoom',
    blur_enabled: bool = False,
    blur_level: int = 25,
    brightness_percent: int = 100,
    vignette_enabled: bool = False,
    vignette_strength: int = 40,
    scale_percent: int = 100,
    target_size: tuple[int, int] | None = None,
) -> None:
    '''Prepare a background image for GDM GResource compilation.

    Copies the original file directly when no pixel transformation is requested.
    Otherwise applies blur, brightness, vignette, stretch, and/or scaling via
    Pillow (with GdkPixbuf/Cairo fallback for vector formats or minimal systems).
    '''
    scale_percent = max(50, min(200, int(scale_percent)))
    brightness_percent = max(30, min(100, int(brightness_percent)))
    needs_processing = (
        bool(blur_enabled)
        or brightness_percent < 100
        or bool(vignette_enabled)
        or adjustment == 'stretched'
        or scale_percent != 100
    )

    if not needs_processing:
        shutil.copy(src_path, dst_path)
        return

    resolved_target = target_size or get_primary_monitor_size()
    kwargs = {
        'adjustment': adjustment,
        'blur_enabled': bool(blur_enabled),
        'blur_level': int(blur_level),
        'brightness_percent': brightness_percent,
        'vignette_enabled': bool(vignette_enabled),
        'vignette_strength': int(vignette_strength),
        'scale_percent': scale_percent,
        'target_size': resolved_target,
    }

    if HAS_PIL:
        try:
            _prepare_with_pil(src_path, dst_path, **kwargs)
            return
        except Exception:
            logger.debug('Pillow failed to process %s; falling back to GdkPixbuf', src_path, exc_info=True)

    _prepare_with_pixbuf(src_path, dst_path, **kwargs)
