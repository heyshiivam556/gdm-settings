from gettext import gettext as _, pgettext as C_

from gi.repository import Adw

from gdms import VERSION
from gdms import debug_info


mazhar_hussain = C_("Name of Developer", "Mazhar Hussain") + " <realmazharhussain@gmail.com>"
shivam_kumar   = C_("Name of Developer", "Shivam Kumar (@heyshiivam556)") + " https://github.com/heyshiivam556"
thales_binda   = C_("Name of Artist",    "Thales Bindá") +   " <thales.i.o.b@gmail.com>"


def about_window(win):
    abt = Adw.AboutWindow.new_from_appdata("/app/info.xml", VERSION.split(".")[0] + ".0")
    abt.set_properties(
        artists = [thales_binda],
        comments = _("Modified fork of GDM Settings with extended lockscreen and login customization."),
        copyright = _("Copyright 2021-2023 Mazhar Hussain\nModified 2026 Shivam Kumar (@heyshiivam556)"),
        debug_info = debug_info.as_markdown(),
        debug_info_filename = 'gdm-settings-custom-debug-info.md',
        developers = [shivam_kumar, mazhar_hussain],
        documenters = [shivam_kumar, mazhar_hussain],
        transient_for = win,
        version = VERSION,

        # Translators: Do not translate this string. Put your info here in the form
        # 'name <email>' including < and > but not quotes.
        translator_credits = _("translator-credits"),
    )
    return abt
