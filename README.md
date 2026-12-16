<p align="center">
  <img src="data/icons/io.github.heyshiivam556.GdmSettingsCustom.svg" alt="GDM Settings Custom Icon" width="100" height="100">
</p>

<h1 align="center">GDM Settings Custom</h1>

<div align="center">
  <p><strong>An enhanced fork of GDM Settings with deep lockscreen and login screen customization for GNOME.</strong></p>
  <p>Built with Python, GTK4, and Libadwaita · Maintained by <strong>Shivam Kumar (<a href="https://github.com/heyshiivam556">@heyshiivam556</a>)</strong></p>
  <p>
    <a href="LICENSE"><img alt="License: AGPL-3.0-or-later" src="https://img.shields.io/badge/License-AGPL--3.0--or--later-blue.svg"></a>
    <img alt="Version: 5.1.0" src="https://img.shields.io/badge/Version-5.1.0-green.svg">
    <img alt="App ID" src="https://img.shields.io/badge/App%20ID-io.github.heyshiivam556.GdmSettingsCustom-informational">
  </p>
</div>

---

## About This Fork

**GDM Settings Custom** is a modified public fork of [**GDM Settings**](https://github.com/gdm-settings/gdm-settings) (originally created by **Mazhar Hussain**, with icons by **Thales Bindá**), extended and maintained by **Shivam Kumar (`@heyshiivam556`)**.

It uses a distinct App ID (`io.github.heyshiivam556.GdmSettingsCustom`) and binary (`gdm-settings-custom`) so it can coexist cleanly without conflicting with upstream installations.

---

## Features Added in GDM Settings Custom (`v5.1.0`)

### Appearance & Wallpaper Effects
- **Live Lockscreen Preview**: Real-time Cairo preview sized to your display's actual aspect ratio, reflecting wallpaper adjustments, blur, brightness, vignette, glass card styles, top bar, avatar sizing/rings, and username fonts before you click **Apply**.
- **Match Desktop Wallpaper (Sync)**: One-click sync of your current GNOME desktop wallpaper (`picture-uri` / `picture-uri-dark`, including XML wallpapers), sizing mode (`picture-options`), and fill color.
- **5 Image Adjustment Modes + Positioning & Scale**:
  - `Zoom (Fill)`, `Fit (Scaled)`, `Stretch` (matched to primary monitor aspect ratio), `Center`, and `Repeat (Tile)`
  - **Image Position** (`Center`, `Top`, `Bottom`, `Left`, `Right`)
  - **Image Scale (`50%–200%`)** to fine-tune wallpaper sizing so desktop and lockscreen match cleanly
  - **Fill Color** for letterboxed/centered backgrounds
- **Wallpaper Blur Toggle & Level Slider (`1–100`)**: Resolution-normalized Gaussian blur baked cleanly into the compiled GResource (with `GdkPixbuf` fallback when Pillow is unavailable).
- **Brightness (`30%–100%`) & Edge Vignette (`10%–100%`)**: Dim bright wallpapers and darken corners for legible lockscreen text.
- **Translucent Glass Panel**: Style **Inner Elements** (user list cards, password entry, standalone buttons—keeping the submit arrow clean), **Outer Panel** (auto-expanding with larger avatars), or **Both**, with customizable alpha tint, subtle border, and corner radius (`0–48 px`).
- **Advanced Custom Shell CSS**: Built-in CSS editor with `.css` file loader appended directly to the generated GDM shell theme.

### Login Screen, Avatar & Lockscreen Clock
- **Profile Picture Customization**:
  - **Custom Size (`64–240 px`)** on the password/unlock screen (auto-expands prompt layout height and outer panel size cleanly)
  - **Avatar Shape**: `Circle`, `Rounded Square`, or `Square`
  - **Ring Border**: Toggleable ring using GNOME's system **Accent Color** or a custom color, with **1px / 2px / 3px / 4px** preset widths
- **User & Prompt Styling**:
  - **System Font Picker** (`Gtk.FontDialogButton`), **Font Weight**, **Font Style** (`Normal`, `Italic`, `Oblique`), **Font Scale**, and **Text Color** for the username
  - **Password Box & Login Buttons**: Customizable corner radius and background opacity
  - **Caps Lock Warning**: Custom warning color or hide toggle
- **Lockscreen Clock Styling**:
  - **Size (`50%–200%`)**, **System Font Picker**, **Font Weight**, **Font Style**, **Color**, and **Hide Unlock Hint** toggle
- **Privacy & Security (`dconf`)**:
  - **Show Notifications on Lock Screen** (`org.gnome.desktop.notifications`)
  - **Allow User Switching** (`org.gnome.desktop.screensaver`)
  - **Allowed Password Failures (`1–20`)** (`org.gnome.login-screen`)

### Top Bar
- **Transparent Top Bar on Login & Lock Screen**
- **Hide Top Bar on Login & Lock Screen**

---

## Screenshots

| Live Preview & Accent Color | Wallpaper Blur, Vignette & Desktop Sync |
| :---: | :---: |
| ![Live Preview and Accent Color](screenshots/appearance-preview.png) | ![Wallpaper Adjustments and Effects](screenshots/appearance-background.png) |

| Translucent Glass Panel & Custom CSS | Profile Picture Size, Shape & Accent Ring |
| :---: | :---: |
| ![Translucent Glass Panel](screenshots/appearance-glass-css.png) | ![Profile Picture Customization](screenshots/login-profile-picture.png) |

| User & Prompt Styling | Lockscreen Clock & Privacy Controls |
| :---: | :---: |
| ![User and Prompt Styling](screenshots/login-user-prompt.png) | ![Lockscreen Clock and Privacy Controls](screenshots/login-clock-privacy.png) |

---

## Installation

### 1. Flatpak Bundle (Any Linux Distro — Recommended)
Download `io.github.heyshiivam556.GdmSettingsCustom.flatpak` from the [Releases page](https://github.com/heyshiivam556/gdm-settings/releases) (automatically built on every release tag via GitHub Actions) and install it:
```bash
flatpak install --user ./io.github.heyshiivam556.GdmSettingsCustom.flatpak
flatpak run io.github.heyshiivam556.GdmSettingsCustom
```

### 2. One-Command Installer (Fedora, Ubuntu/Debian, Arch, openSUSE)
```bash
git clone https://github.com/heyshiivam556/gdm-settings.git
cd gdm-settings
./install.sh
```
This installs build/runtime dependencies, compiles and tests the project, and installs `gdm-settings-custom` into `/usr/local`. To remove it later:
```bash
./uninstall.sh
```

### 3. Arch Linux (`PKGBUILD` / AUR)
```bash
cd packaging/arch
makepkg -si
```

### 4. Fedora RPM / COPR (`spec`)
A ready-to-use RPM spec file is included at [packaging/fedora/gdm-settings-custom.spec](packaging/fedora/gdm-settings-custom.spec) for `rpmbuild` or publishing to Fedora COPR.

### 5. Run Temporarily Without Installing
```bash
./enter_temp_install.sh -c gdm-settings-custom
```

---

## License & Credits

- **License**: [GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later)](LICENSE)
- **Original Author**: Mazhar Hussain (`GDM Settings`)
- **Icon Artist**: Thales Bindá
- **Fork Author & Maintainer (`GDM Settings Custom`)**: **Shivam Kumar ([`@heyshiivam556`](https://github.com/heyshiivam556))**

In accordance with AGPL-3.0, all original copyright and license notices are preserved, modifications are documented, and full source code is publicly available in this repository.
