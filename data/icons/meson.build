hicolor_dir = get_option('datadir') / 'icons/hicolor'

if not get_option('debug')
  install_data('io.github.heyshiivam556.GdmSettingsCustom.svg',
    install_dir: hicolor_dir/'scalable/apps',
  )
else
  install_data('io.github.heyshiivam556.GdmSettingsCustom.Devel.svg',
    install_dir: hicolor_dir/'scalable/apps',
         rename: 'io.github.heyshiivam556.GdmSettingsCustom.svg'
  )
endif

install_data('io.github.heyshiivam556.GdmSettingsCustom-symbolic.svg',
  install_dir: hicolor_dir/'symbolic/apps',
)
