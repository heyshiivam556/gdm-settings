Name:           gdm-settings-custom
Version:        5.1.0
Release:        1%{?dist}
Summary:        Extended lockscreen and login screen customization app for GNOME

License:        AGPL-3.0-or-later
URL:            https://github.com/heyshiivam556/gdm-settings
Source0:        https://github.com/heyshiivam556/gdm-settings/archive/refs/tags/v%{version}.tar.gz
BuildArch:      noarch

BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  blueprint-compiler
BuildRequires:  gettext
BuildRequires:  python3-devel
BuildRequires:  python3-gobject-devel
BuildRequires:  pkgconfig(gtk4) >= 4.10
BuildRequires:  pkgconfig(libadwaita-1) >= 1.4
BuildRequires:  desktop-file-utils
BuildRequires:  libappstream-glib

Requires:       python3
Requires:       python3-gobject
Requires:       python3-cairo
Requires:       gtk4 >= 4.10
Requires:       libadwaita >= 1.4
Requires:       gdm
Requires:       polkit
Recommends:     python3-pillow

%description
GDM Settings Custom is a modified fork of GDM Settings (originally created by
Mazhar Hussain) maintained by Shivam Kumar (@heyshiivam556). It adds a live
display-ratio lockscreen preview, desktop wallpaper sync and 5 sizing modes,
wallpaper blur/dimming/vignette, translucent glass login cards and inner boxes,
avatar size/shape/ring customization, username and lockscreen clock font
pickers, top bar lockscreen toggles, privacy controls, and custom shell CSS.

%prep
%autosetup -n gdm-settings-%{version}

%build
%meson
%meson_build

%check
%meson_test

%install
%meson_install
%find_lang %{name}

%files -f %{name}.lang
%license LICENSE
%doc README.md NEWS
%{_bindir}/%{name}
%{python3_sitelib}/gdms/
%{_datadir}/%{name}/
%{_datadir}/applications/io.github.heyshiivam556.GdmSettingsCustom.desktop
%{_datadir}/dbus-1/services/io.github.heyshiivam556.GdmSettingsCustom.service
%{_datadir}/glib-2.0/schemas/io.github.heyshiivam556.GdmSettingsCustom*.gschema.xml
%{_datadir}/icons/hicolor/scalable/apps/io.github.heyshiivam556.GdmSettingsCustom.svg
%{_datadir}/icons/hicolor/symbolic/apps/io.github.heyshiivam556.GdmSettingsCustom-symbolic.svg
%{_datadir}/metainfo/io.github.heyshiivam556.GdmSettingsCustom.metainfo.xml

%changelog
* Thu Dec 17 2026 Shivam Kumar (@heyshiivam556) - 5.1.0-1
- Initial release of GDM Settings Custom v5.1.0
