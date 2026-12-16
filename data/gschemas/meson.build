gschema_files = [
  'io.github.heyshiivam556.GdmSettingsCustom.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.accessibility.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.appearance.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.fonts.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.misc.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.mouse.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.night-light.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.pointing.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.power.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.sound.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.tools.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.top-bar.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.touchpad.gschema.xml',
  'io.github.heyshiivam556.GdmSettingsCustom.window-state.gschema.xml',
]
install_data(gschema_files,
  install_dir: get_option('datadir') / 'glib-2.0/schemas',
)

compile_schemas = find_program('glib-compile-schemas', required: false)
if compile_schemas.found()
  test(
    'Validate schema files',
    compile_schemas,
    args: ['--strict', '--dry-run', meson.current_source_dir()]
  )
endif
