# Clés i18n sans traduction dans fr.json / en.json

Généré automatiquement — 1578 appels t()/tf() du code actuel référençaient à l'origine une clé
absente de `i18n_defaults/fr.json`. 357 ont depuis été récupérées avec certitude depuis plusieurs versions antérieures du code — il en reste
**1221**. Le fallback d'i18n.py (`t()`) affiche un repère court (`⚠ ...`) au lieu du texte pour
celles-ci, mais AUCUN texte n'a été inventé pour les remplir : certaines de ces clés sont des
messages d'état (Tor, Gunicorn, export de clés...) où deviner le texte risquerait d'afficher une
fausse confirmation ou une fausse erreur.

Pour corriger : ouvrir `i18n_defaults/fr.json`, ajouter chaque clé ci-dessous avec son vrai texte
français (le contexte de code — ligne, variable, icône — est indiqué pour aider à deviner le sens),
puis copier/traduire dans `en.json`.

## ai_engine/assist_dialogs.py (32 clé(s))

- `ai_engine.py:2080:24` — ai_engine/assist_dialogs.py:28
  ```
  self.set_title(t("ai_engine.py:2080:24"))
  ```
- `ai_engine.py:2111:41` — ai_engine/assist_dialogs.py:61
  ```
  box_logs.append(Gtk.Label(label=t("ai_engine.py:2111:41"), xalign=0, css_classes=["dim-label"]))
  ```
- `ai_engine.py:2143:32` — ai_engine/assist_dialogs.py:104
  ```
  self.chat.add_message(welcome, sender="ai", label=t("ai_engine.py:2143:32"))
  ```
- `ai_engine.py:2177:89` — ai_engine/assist_dialogs.py:143
  ```
  GLib.idle_add(lambda: (self.chat.add_message(result, sender="ai", label=t("ai_engine.py:2177:89"),
  ```
- `ai_engine.py:2181:109` — ai_engine/assist_dialogs.py:147
  ```
  GLib.idle_add(lambda: (self.chat.add_message("❌ Échec de l'analyse IA.", sender="ai", label=t("ai_engine.py:2181:109")), False)[1])
  ```
- `ai_engine.py:2181:109` — ai_engine/assist_dialogs.py:152
  ```
  GLib.idle_add(lambda: (self.chat.add_message(error_msg, sender="ai", label=t("ai_engine.py:2181:109")), False)[1])
  ```
- `ai_engine.py:2791:35` — ai_engine/assist_dialogs.py:555
  ```
  title = t("ai_engine.py:2791:35")
  ```

## ai_engine/chat_view.py (12 clé(s))

- `ai_engine.py:459:39` — ai_engine/chat_view.py:62
  ```
  self.btn_mic.set_tooltip_text(t("ai_engine.py:459:39"))
  ```
- `ai_engine.py:465:46` — ai_engine/chat_view.py:68
  ```
  self.btn_mic_finish.set_tooltip_text(t("ai_engine.py:465:46"))
  ```
- `ai_engine.py:472:46` — ai_engine/chat_view.py:75
  ```
  self.btn_mic_cancel.set_tooltip_text(t("ai_engine.py:472:46"))
  ```
- `ai_engine.py:509:40` — ai_engine/chat_view.py:112
  ```
  self.btn_send.set_tooltip_text(t("ai_engine.py:509:40"))
  ```
- `ai_engine.py:619:39` — ai_engine/chat_view.py:222
  ```
  self.btn_mic.set_tooltip_text(t("ai_engine.py:619:39"))
  ```
- `ai_engine.py:636:43` — ai_engine/chat_view.py:239
  ```
  self.btn_mic.set_tooltip_text(t("ai_engine.py:636:43"))
  ```
- `ai_engine.py:640:43` — ai_engine/chat_view.py:243
  ```
  self.btn_mic.set_tooltip_text(t("ai_engine.py:640:43"))
  ```
- `ai_engine.py:754:54` — ai_engine/chat_view.py:357
  ```
  self.add_message(message, sender="ai", label=t("ai_engine.py:754:54"))
  ```
- `ai_engine.py:829:56` — ai_engine/chat_view.py:432
  ```
  self.add_message(error, sender="ai", label=t("ai_engine.py:829:56"))
  ```
- `ai_engine.py:831:98` — ai_engine/chat_view.py:434
  ```
  self.add_message("⚠️ Aucune transcription obtenue (texte vide).", sender="ai", label=t("ai_engine.py:831:98"))
  ```

## ai_engine/explain_dialogs.py (23 clé(s))

- `ai_engine.py:1346:25` — ai_engine/explain_dialogs.py:26
  ```
  self.set_title(tf("ai_engine.py:1346:25", block['name']))
  ```
- `ai_engine.py:1386:37` — ai_engine/explain_dialogs.py:69
  ```
  lbl_type = Gtk.Label(label=tf("ai_engine.py:1386:37", block['type'].upper()), css_classes=["badge-function"], margin_end=10)
  ```
- `ai_engine.py:1392:49` — ai_engine/explain_dialogs.py:76
  ```
  self.switch_auto_apply.set_tooltip_text(t("ai_engine.py:1392:49"))
  ```
- `ai_engine.py:1393:36` — ai_engine/explain_dialogs.py:77
  ```
  lbl_auto = Gtk.Label(label=t("ai_engine.py:1393:36"), css_classes=["dim-label"])
  ```
- `ai_engine.py:1406:37` — ai_engine/explain_dialogs.py:89
  ```
  lbl_whole = Gtk.Label(label=t("ai_engine.py:1406:37"), css_classes=["dim-label"])
  ```
- `ai_engine.py:1425:41` — ai_engine/explain_dialogs.py:125
  ```
  notebook.append_page(box_orig, tab_label_box("document-open-symbolic", t("ai_engine.py:1425:41")))
  ```
- `ai_engine.py:1464:26` — ai_engine/explain_dialogs.py:142
  ```
  buf_new.set_text(t("ai_engine.py:1464:26"))
  ```
- `ai_engine.py:1470:39` — ai_engine/explain_dialogs.py:148
  ```
  btn_reject.set_tooltip_text(t("ai_engine.py:1470:39"))
  ```
- `ai_engine.py:1473:39` — ai_engine/explain_dialogs.py:151
  ```
  btn_accept.set_tooltip_text(t("ai_engine.py:1473:39"))
  ```
- `ai_engine.py:1448:40` — ai_engine/explain_dialogs.py:156
  ```
  notebook.append_page(box_new, tab_label_box("applications-development-symbolic", t("ai_engine.py:1448:40")))
  ```
- `ai_engine.py:1496:111` — ai_engine/explain_dialogs.py:171
  ```
  self.chat.add_message("Décrivez la modification voulue ci-dessous, puis envoyez.", sender="ai", label=t("ai_engine.py:1496:111"))
  ```
- `ai_engine.py:1712:36` — ai_engine/explain_dialogs.py:398
  ```
  lbl_info = Gtk.Label(label=t("ai_engine.py:1712:36"), css_classes=["dim-label"])
  ```
- `ai_engine.py:1727:41` — ai_engine/explain_dialogs.py:411
  ```
  box_code.append(Gtk.Label(label=t("ai_engine.py:1727:41"), xalign=0, css_classes=["dim-label"]))
  ```
- `ai_engine.py:1803:85` — ai_engine/explain_dialogs.py:499
  ```
  GLib.idle_add(lambda: (self.chat.add_message(result, sender="ai", label=t("ai_engine.py:1803:85"),
  ```
- `ai_engine.py:1807:109` — ai_engine/explain_dialogs.py:503
  ```
  GLib.idle_add(lambda: (self.chat.add_message("❌ Échec de l'explication IA.", sender="ai", label=t("ai_engine.py:1807:109")), False)[1])
  ```
- `ai_engine.py:1684:25` — ai_engine/explain_dialogs.py:522
  ```
  self.set_title(tf("ai_engine.py:1684:25", block['name']))
  ```

## ai_engine/file_generator.py (12 clé(s))

- `ai_engine.py:3444:18` — ai_engine/file_generator.py:39
  ```
  title = tf("ai_engine.py:3444:18", Path(current_file_path).name if current_file_path else 'fichier')
  ```

## ai_engine/project_generator.py (24 clé(s))

- `ai_engine.py:2963:24` — ai_engine/project_generator.py:62
  ```
  self.set_title(t("ai_engine.py:2963:24"))
  ```
- `ai_engine.py:2999:37` — ai_engine/project_generator.py:102
  ```
  lbl_title = Gtk.Label(label=t("ai_engine.py:2999:37"), xalign=0)
  ```
- `ai_engine.py:3004:36` — ai_engine/project_generator.py:107
  ```
  lbl_dest = Gtk.Label(label=t("ai_engine.py:3004:36"), xalign=1)
  ```
- `ai_engine.py:3007:46` — ai_engine/project_generator.py:110
  ```
  self.entry_dest.set_placeholder_text(t("ai_engine.py:3007:46"))
  ```
- `ai_engine.py:3012:37` — ai_engine/project_generator.py:115
  ```
  btn_browse.set_tooltip_text(t("ai_engine.py:3012:37"))
  ```
- `ai_engine.py:3032:32` — ai_engine/project_generator.py:145
  ```
  sender="ai", label=t("ai_engine.py:3032:32"),
  ```
- `ai_engine.py:3042:37` — ai_engine/project_generator.py:155
  ```
  lbl_files = Gtk.Label(label=t("ai_engine.py:3042:37"), xalign=0)
  ```
- `ai_engine.py:3062:47` — ai_engine/project_generator.py:171
  ```
  self._preview_label = Gtk.Label(label=t("ai_engine.py:3062:47"), xalign=0)
  ```
- `ai_engine.py:3092:43` — ai_engine/project_generator.py:199
  ```
  self._lbl_count = Gtk.Label(label=t("ai_engine.py:3092:43"))
  ```
- `ai_engine.py:3098:40` — ai_engine/project_generator.py:206
  ```
  btn_sel_all.set_tooltip_text(t("ai_engine.py:3098:40"))
  ```
- `ai_engine.py:3103:42` — ai_engine/project_generator.py:212
  ```
  btn_desel_all.set_tooltip_text(t("ai_engine.py:3103:42"))
  ```
- `ai_engine.py:3108:39` — ai_engine/project_generator.py:218
  ```
  btn_cancel.set_tooltip_text(t("ai_engine.py:3108:39"))
  ```
- `ai_engine.py:3112:43` — ai_engine/project_generator.py:222
  ```
  self.btn_write = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=t("ai_engine.py:3112:43"))
  ```
- `ai_engine.py:3295:35` — ai_engine/project_generator.py:420
  ```
  self._lbl_count.set_label(t("ai_engine.py:3295:35"))
  ```
- `ai_engine.py:3298:39` — ai_engine/project_generator.py:423
  ```
  self._preview_label.set_label(t("ai_engine.py:3298:39"))
  ```
- `ai_engine.py:3304:36` — ai_engine/project_generator.py:428
  ```
  self._lbl_count.set_label(tf("ai_engine.py:3304:36", len(files)))
  ```
- `ai_engine.py:3386:36` — ai_engine/project_generator.py:513
  ```
  sender="ai", label=t("ai_engine.py:3386:36"),
  ```
- `ai_engine.py:3393:87` — ai_engine/project_generator.py:520
  ```
  self.chat.add_message("⚠️ Aucun fichier sélectionné.", sender="ai", label=t("ai_engine.py:3393:87"))
  ```
- `ai_engine.py:3421:68` — ai_engine/project_generator.py:565
  ```
  self.chat.add_message("\n".join(lines), sender="ai", label=t("ai_engine.py:3421:68"))
  ```
- `ai_engine.py:3421:68` — ai_engine/project_generator.py:570
  ```
  self.chat.add_message(f"❌ Échec de l'écriture sur disque : {exc}", sender="ai", label=t("ai_engine.py:3421:68"))
  ```

## ai_engine/setup_dialogs.py (40 clé(s))

- `ai_engine.py:1894:24` — ai_engine/setup_dialogs.py:262
  ```
  self.set_title(t("ai_engine.py:1894:24"))
  ```
- `ai_engine.py:1934:36` — ai_engine/setup_dialogs.py:305
  ```
  btn_bin.set_tooltip_text(t("ai_engine.py:1934:36"))
  ```
- `ai_engine.py:1936:40` — ai_engine/setup_dialogs.py:307
  ```
  box_bin.append(Gtk.Label(label=t("ai_engine.py:1936:40"), xalign=0, width_request=90))
  ```
- `ai_engine.py:1945:43` — ai_engine/setup_dialogs.py:316
  ```
  self.entry_model.set_tooltip_text(t("ai_engine.py:1945:43"))
  ```
- `ai_engine.py:1946:38` — ai_engine/setup_dialogs.py:318
  ```
  btn_model.set_tooltip_text(t("ai_engine.py:1946:38"))
  ```
- `ai_engine.py:1948:42` — ai_engine/setup_dialogs.py:320
  ```
  box_model.append(Gtk.Label(label=t("ai_engine.py:1948:42"), xalign=0, width_request=90))
  ```
- `ai_engine.py:1957:47` — ai_engine/setup_dialogs.py:329
  ```
  self.entry_codec.set_placeholder_text(t("ai_engine.py:1957:47"))
  ```
- `ai_engine.py:1958:38` — ai_engine/setup_dialogs.py:331
  ```
  btn_codec.set_tooltip_text(t("ai_engine.py:1958:38"))
  ```
- `ai_engine.py:1960:42` — ai_engine/setup_dialogs.py:333
  ```
  box_codec.append(Gtk.Label(label=t("ai_engine.py:1960:42"), xalign=0, width_request=90))
  ```
- `ai_engine.py:1969:51` — ai_engine/setup_dialogs.py:342
  ```
  self.entry_voice_dir.set_placeholder_text(t("ai_engine.py:1969:51"))
  ```
- `ai_engine.py:1970:41` — ai_engine/setup_dialogs.py:344
  ```
  btn_voicedir.set_tooltip_text(t("ai_engine.py:1970:41"))
  ```
- `ai_engine.py:1972:45` — ai_engine/setup_dialogs.py:346
  ```
  box_voicedir.append(Gtk.Label(label=t("ai_engine.py:1972:45"), xalign=0, width_request=90))
  ```
- `ai_engine.py:1986:44` — ai_engine/setup_dialogs.py:360
  ```
  box_backend.append(Gtk.Label(label=t("ai_engine.py:1986:44"), xalign=0, width_request=90))
  ```
- `ai_engine.py:1994:47` — ai_engine/setup_dialogs.py:368
  ```
  self.entry_voice.set_placeholder_text(t("ai_engine.py:1994:47"))
  ```
- `ai_engine.py:1995:42` — ai_engine/setup_dialogs.py:369
  ```
  box_voice.append(Gtk.Label(label=t("ai_engine.py:1995:42"), xalign=0, width_request=90))
  ```
- `ai_engine.py:2002:41` — ai_engine/setup_dialogs.py:376
  ```
  box_host.append(Gtk.Label(label=t("ai_engine.py:2002:41"), xalign=0, width_request=90))
  ```
- `ai_engine.py:2009:41` — ai_engine/setup_dialogs.py:383
  ```
  box_port.append(Gtk.Label(label=t("ai_engine.py:2009:41"), xalign=0, width_request=90))
  ```
- `ai_engine.py:2020:39` — ai_engine/setup_dialogs.py:394
  ```
  btn_cancel.set_tooltip_text(t("ai_engine.py:2020:39"))
  ```
- `ai_engine.py:2022:38` — ai_engine/setup_dialogs.py:397
  ```
  btn_start.set_tooltip_text(t("ai_engine.py:2022:38"))
  ```
- `ai_engine.py:2040:39` — ai_engine/setup_dialogs.py:415
  ```
  dialog = Gtk.FileDialog(title=t("ai_engine.py:2040:39"))
  ```

## app/core.py (8 clé(s))

- `app.py:67:28` — app/core.py:320
  ```
  self.win.set_title(t("app.py:67:28"))
  ```
- `app.py:107:47` — app/core.py:377
  ```
  btn_open_gyboard_hdr.set_tooltip_text(t("app.py:107:47"))
  ```
- `app.py:113:47` — app/core.py:383
  ```
  btn_save_gyboard_hdr.set_tooltip_text(t("app.py:113:47"))
  ```
- `app.py:119:49` — app/core.py:389
  ```
  btn_export_gyboard_hdr.set_tooltip_text(t("app.py:119:49"))
  ```
- `app.py:166:37` — app/core.py:416
  ```
  btn_open.set_tooltip_text(t("app.py:166:37"))
  ```
- `app.py:172:36` — app/core.py:435
  ```
  btn_clone.set_tooltip_text(t("app.py:172:36"))
  ```
- `app.py:workdir_banner:title` — app/core.py:476
  ```
  title=t("app.py:workdir_banner:title"),
  ```
- `app.py:workdir_banner:button` — app/core.py:477
  ```
  button_label=t("app.py:workdir_banner:button"),
  ```

## app/gyboard.py (10 clé(s))

- `app.py:1426:32` — app/gyboard.py:29
  ```
  dlg = Gtk.Dialog(title=t("app.py:1426:32"), transient_for=self.win)
  ```
- `app.py:1434:39` — app/gyboard.py:37
  ```
  row_sw.append(Gtk.Label(label=t("app.py:1434:39"), xalign=0))
  ```
- `app.py:1438:41` — app/gyboard.py:41
  ```
  row_pass.append(Gtk.Label(label=t("app.py:1438:41")))
  ```
- `app.py:1471:48` — app/gyboard.py:73
  ```
  file_dialog = Gtk.FileDialog(title=t("app.py:1471:48"), initial_name=f"{self.project_root.name}{gyboard.GYBOARD_EXT}")
  ```
- `app.py:1489:29` — app/gyboard.py:91
  ```
  label = t("app.py:1489:29") if pwd else "en clair"
  ```
- `app.py:1625:44` — app/gyboard.py:101
  ```
  file_dialog = Gtk.FileDialog(title=t("app.py:1625:44"))
  ```
- `app.py:keys:filter_gyboard` — app/gyboard.py:102
  ```
  gyboard_filter = Gtk.FileFilter(); gyboard_filter.set_name(t("app.py:keys:filter_gyboard")); gyboard_filter.add_pattern(f"*{gyboard.GYBOARD_EXT}")
  ```
- `app.py:1660:32` — app/gyboard.py:136
  ```
  dlg = Gtk.Dialog(title=t("app.py:1660:32"), transient_for=self.win)
  ```
- `app.py:1670:37` — app/gyboard.py:140
  ```
  box.append(Gtk.Label(label=tf("app.py:1670:37", gyboard_path.name), xalign=0))
  ```
- `app.py:1666:36` — app/gyboard.py:142
  ```
  row.append(Gtk.Label(label=t("app.py:1666:36")))
  ```

## app/network.py (25 clé(s))

- `app.py:629:35` — app/network.py:28
  ```
  dialog = Gtk.Dialog(title=t("app.py:629:35"), transient_for=self.win)
  ```
- `app.py:663:48` — app/network.py:85
  ```
  ip_selector_box.append(Gtk.Label(label=t("app.py:663:48"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:680:46` — app/network.py:102
  ```
  ip_custom_entry.set_placeholder_text(t("app.py:680:46"))
  ```
- `app.py:686:42` — app/network.py:108
  ```
  btn_refresh_ips.set_tooltip_text(t("app.py:686:42"))
  ```
- `app.py:742:48` — app/network.py:198
  ```
  scheme_port_box.append(Gtk.Label(label=t("app.py:742:48"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:751:48` — app/network.py:207
  ```
  scheme_port_box.append(Gtk.Label(label=t("app.py:751:48"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:755:37` — app/network.py:211
  ```
  port_entry.set_tooltip_text(t("app.py:755:37"))
  ```
- `app.py:762:40` — app/network.py:218
  ```
  url_box.append(Gtk.Label(label=t("app.py:762:40"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:769:38` — app/network.py:219
  ```
  url_label = Gtk.Label(label=tf("app.py:769:38", state['selected_ip']))
  ```
- `app.py:770:39` — app/network.py:226
  ```
  btn_copy_url.set_tooltip_text(t("app.py:770:39"))
  ```
- `app.py:785:44` — app/network.py:235
  ```
  qr_section_title = Gtk.Label(label=t("app.py:785:44"))
  ```
- `app.py:796:32` — app/network.py:246
  ```
  qr_url_frame.set_label(t("app.py:796:32"))
  ```
- `app.py:811:42` — app/network.py:261
  ```
  qr_url_caption = Gtk.Label(label=t("app.py:811:42"))
  ```
- `app.py:817:41` — app/network.py:267
  ```
  btn_export_url.set_tooltip_text(t("app.py:817:41"))
  ```
- `app.py:822:33` — app/network.py:272
  ```
  qr_wifi_frame.set_label(t("app.py:822:33"))
  ```
- `app.py:837:43` — app/network.py:287
  ```
  qr_wifi_caption = Gtk.Label(label=t("app.py:837:43"))
  ```
- `app.py:815:43` — app/network.py:322
  ```
  btn_export_onion.set_tooltip_text(t("app.py:815:43"))
  ```
- `app.py:847:48` — app/network.py:334
  ```
  wifi_detect_row.append(Gtk.Label(label=t("app.py:847:48"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:849:41` — app/network.py:336
  ```
  ssid_entry.set_placeholder_text(t("app.py:849:41"))
  ```
- `app.py:853:42` — app/network.py:340
  ```
  btn_detect_wifi.set_tooltip_text(t("app.py:853:42"))
  ```
- `app.py:858:46` — app/network.py:345
  ```
  wifi_pass_row.append(Gtk.Label(label=t("app.py:858:46"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:860:41` — app/network.py:347
  ```
  pass_entry.set_placeholder_text(t("app.py:860:41"))
  ```
- `app.py:866:46` — app/network.py:353
  ```
  wifi_type_row.append(Gtk.Label(label=t("app.py:866:46"), xalign=0, css_classes=["toolbar-label"]))
  ```
- `app.py:keys:filter_images_png` — app/network.py:628
  ```
  png_filter.set_name(t("app.py:keys:filter_images_png"))
  ```

## app/projects.py (11 clé(s))

- `app.py:1406:29` — app/projects.py:141
  ```
  self.win.set_title(tf("app.py:1406:29", path.name))
  ```
- `app.py:67:28` — app/projects.py:189
  ```
  self.win.set_title(t("app.py:67:28"))
  ```
- `app.py:410:47` — app/projects.py:190
  ```
  self.status_project.set_text(t("app.py:410:47"))
  ```
- `app.py:1500:32` — app/projects.py:371
  ```
  dlg = Gtk.Dialog(title=t("app.py:1500:32"), transient_for=self.win)
  ```
- `app.py:1506:36` — app/projects.py:388
  ```
  box.append(Gtk.Label(label=t("app.py:1506:36"), xalign=0))
  ```
- `app.py:1507:48` — app/projects.py:389
  ```
  entry_url = Gtk.Entry(placeholder_text=t("app.py:1507:48"))
  ```
- `app.py:1513:43` — app/projects.py:395
  ```
  row_branch.append(Gtk.Label(label=t("app.py:1513:43")))
  ```
- `app.py:1545:39` — app/projects.py:428
  ```
  btn_cancel.set_tooltip_text(t("app.py:1545:39"))
  ```
- `app.py:1547:35` — app/projects.py:431
  ```
  btn_ok.set_tooltip_text(t("app.py:1547:35"))
  ```
- `app.py:1562:37` — app/projects.py:462
  ```
  status_lbl.set_text(t("app.py:1562:37"))
  ```
- `app.py:1572:37` — app/projects.py:492
  ```
  GLib.idle_add(_on_error, t("app.py:1572:37")); return
  ```

## app/servers.py (4 clé(s))


## app/shell.py (3 clé(s))

- `app.py:410:47` — app/shell.py:99
  ```
  self.status_project = Gtk.Label(label=t("app.py:410:47"))
  ```
- `app.py:439:48` — app/shell.py:128
  ```
  self.status_encoding = Gtk.Label(label=t("app.py:439:48"))
  ```
- `app.py:1315:30` — app/shell.py:390
  ```
  Gtk.FileDialog(title=t("app.py:1315:30")).select_folder(self.win, None, self._on_project_selected)
  ```

## app/workspace.py (7 clé(s))

- `app/workspace.py:57:27` — app/workspace.py:57
  ```
  self._show_toast(tf("app/workspace.py:57:27", path.name))
  ```
- `app/workspace.py:61:27` — app/workspace.py:61
  ```
  self._show_toast(tf("app/workspace.py:61:27", path.name))
  ```
- `app/workspace.py:66:27` — app/workspace.py:66
  ```
  self._show_toast(tf("app/workspace.py:66:27", path.name))
  ```
- `app/workspace.py:96:38` — app/workspace.py:96
  ```
  return self._show_toast(tf("app/workspace.py:96:38", e))
  ```
- `app/workspace.py:104:38` — app/workspace.py:104
  ```
  return self._show_toast(tf("app/workspace.py:104:38", e))
  ```
- `app/workspace.py:144:31` — app/workspace.py:144
  ```
  self._show_toast(tf("app/workspace.py:144:31", e))
  ```
- `app/workspace.py:154:31` — app/workspace.py:154
  ```
  self._show_toast(tf("app/workspace.py:154:31", e))
  ```

## config.py (2 clé(s))

- `config.py:enable_window_controls:close_label` — config.py:628
  ```
  btn_content.append(Gtk.Label(label=t("config.py:enable_window_controls:close_label")))
  ```
- `config.py:enable_window_controls:close_tooltip` — config.py:631
  ```
  btn.set_tooltip_text(t("config.py:enable_window_controls:close_tooltip"))
  ```

## native_ir.py (4 clé(s))

- `native_ir.py:1079:17` — native_ir.py:1079
  ```
  text = tf("native_ir.py:1079:17", type_name, var, type_name, type_name, count)
  ```
- `native_ir.py:1088:17` — native_ir.py:1088
  ```
  text = tf("native_ir.py:1088:17", var, var) if array else f"delete {var};\n{var} = nullptr;"
  ```
- `native_ir.py:1090:17` — native_ir.py:1090
  ```
  text = tf("native_ir.py:1090:17", var, var)
  ```

## widgets/block_card.py (29 clé(s))

- `widgets/block_card.py:nocode:not_eligible` — widgets/block_card.py:163
  ```
  global_log(t("widgets/block_card.py:nocode:not_eligible"))
  ```
- `widgets/block_card.py:nocode:not_eligible` — widgets/block_card.py:189
  ```
  global_log(t("widgets/block_card.py:nocode:not_eligible"))
  ```
- `widgets/block_card.py:nocode:parse_error` — widgets/block_card.py:203
  ```
  global_log(tf("widgets/block_card.py:nocode:parse_error", str(exc)))
  ```
- `widgets/block_card.py:nocode:not_eligible` — widgets/block_card.py:207
  ```
  global_log(t("widgets/block_card.py:nocode:not_eligible"))
  ```
- `widgets/block_card.py:nocode:title` — widgets/block_card.py:214
  ```
  win.set_title(tf("widgets/block_card.py:nocode:title", self.block.get("name", "")))
  ```
- `widgets/block_card.py:nocode:cancel` — widgets/block_card.py:421
  ```
  btn_cancel.set_tooltip_text(t("widgets/block_card.py:nocode:cancel"))
  ```
- `widgets/block_card.py:nocode:save` — widgets/block_card.py:424
  ```
  btn_save.set_tooltip_text(t("widgets/block_card.py:nocode:save"))
  ```
- `widgets/block_card.py:nocode:rewrite_error` — widgets/block_card.py:434
  ```
  global_log(tf("widgets/block_card.py:nocode:rewrite_error", str(exc)))
  ```
- `widgets/block_card.py:nocode:imports_error` — widgets/block_card.py:465
  ```
  global_log(tf("widgets/block_card.py:nocode:imports_error", str(exc)))
  ```
- `widgets/block_card.py:nocode:not_eligible` — widgets/block_card.py:488
  ```
  global_log(t("widgets/block_card.py:nocode:not_eligible"))
  ```
- `widgets/block_card.py:nocode:title` — widgets/block_card.py:493
  ```
  win.set_title(tf("widgets/block_card.py:nocode:title", self.block.get("name", "")))
  ```
- `widgets/block_card.py:nocode:cancel` — widgets/block_card.py:548
  ```
  btn_cancel.set_tooltip_text(t("widgets/block_card.py:nocode:cancel"))
  ```
- `widgets/block_card.py:nocode:save` — widgets/block_card.py:551
  ```
  btn_save.set_tooltip_text(t("widgets/block_card.py:nocode:save"))
  ```
- `widgets/block_card.py:157:37` — widgets/block_card.py:630
  ```
  btn_ai.set_tooltip_text(t("widgets/block_card.py:157:37"))
  ```
- `widgets/block_card.py:169:42` — widgets/block_card.py:647
  ```
  btn_explain.set_tooltip_text(t("widgets/block_card.py:169:42"))
  ```
- `widgets/block_card.py:172:42` — widgets/block_card.py:662
  ```
  btn_compile.set_tooltip_text(t("widgets/block_card.py:172:42"))
  ```
- `widgets/block_card.py:nocode:tooltip` — widgets/block_card.py:675
  ```
  _tip = t("widgets/block_card.py:nocode:tooltip")
  ```
- `widgets/block_card.py:179:33` — widgets/block_card.py:686
  ```
  btn_up.set_tooltip_text(t("widgets/block_card.py:179:33"))
  ```
- `widgets/block_card.py:184:35` — widgets/block_card.py:691
  ```
  btn_down.set_tooltip_text(t("widgets/block_card.py:184:35"))
  ```

## widgets/block_editor_view.py (36 clé(s))

- `widgets/block_editor_view.py:85:36` — widgets/block_editor_view.py:201
  ```
  search_row.append(Gtk.Label(label=t("widgets/block_editor_view.py:85:36"), css_classes=["toolbar-label"]))
  ```
- `widgets/block_editor_view.py:90:54` — widgets/block_editor_view.py:206
  ```
  self.block_search_entry.set_placeholder_text(t("widgets/block_editor_view.py:90:54"))
  ```
- `widgets/block_editor_view.py:96:39` — widgets/block_editor_view.py:218
  ```
  btn_compiler.set_tooltip_text(t("widgets/block_editor_view.py:96:39"))
  ```
- `widgets/block_editor_view.py:115:34` — widgets/block_editor_view.py:236
  ```
  btn_add.set_tooltip_text(t("widgets/block_editor_view.py:115:34"))
  ```
- `widgets/block_editor_view.py:131:34` — widgets/block_editor_view.py:252
  ```
  btn_run.set_tooltip_text(t("widgets/block_editor_view.py:131:34"))
  ```
- `widgets/block_editor_view.py:136:39` — widgets/block_editor_view.py:258
  ```
  self.btn_css.set_tooltip_text(t("widgets/block_editor_view.py:136:39"))
  ```
- `widgets/block_editor_view.py:142:35` — widgets/block_editor_view.py:280
  ```
  btn_save.set_tooltip_text(t("widgets/block_editor_view.py:142:35"))
  ```
- `widgets/block_editor_view.py:148:38` — widgets/block_editor_view.py:293
  ```
  btn_file_ai.set_tooltip_text(t("widgets/block_editor_view.py:148:38"))
  ```
- `widgets/block_editor_view.py:154:40` — widgets/block_editor_view.py:299
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:154:40"))
  ```
- `widgets/block_editor_view.py:160:47` — widgets/block_editor_view.py:305
  ```
  self.btn_mono_search.set_tooltip_text(t("widgets/block_editor_view.py:160:47"))
  ```
- `widgets/block_editor_view.py:173:54` — widgets/block_editor_view.py:320
  ```
  self._mono_search_entry.set_placeholder_text(t("widgets/block_editor_view.py:173:54"))
  ```
- `widgets/block_editor_view.py:194:33` — widgets/block_editor_view.py:341
  ```
  btn_cs.set_tooltip_text(t("widgets/block_editor_view.py:194:33"))
  ```
- `widgets/block_editor_view.py:201:33` — widgets/block_editor_view.py:348
  ```
  btn_rx.set_tooltip_text(t("widgets/block_editor_view.py:201:33"))
  ```
- `widgets/block_editor_view.py:208:36` — widgets/block_editor_view.py:355
  ```
  btn_close.set_tooltip_text(t("widgets/block_editor_view.py:208:36"))
  ```
- `widgets/block_editor_view.py:271:23` — widgets/block_editor_view.py:472
  ```
  btn.set_tooltip_text(t("widgets/block_editor_view.py:271:23") if not self._compact_mode else "Décompacter")
  ```
- `widgets/block_editor_view.py:367:33` — widgets/block_editor_view.py:625
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:367:33"))
  ```
- `widgets/block_editor_view.py:399:41` — widgets/block_editor_view.py:657
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:399:41"))
  ```
- `widgets/block_editor_view.py:410:37` — widgets/block_editor_view.py:668
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:410:37"))
  ```
- `widgets/block_editor_view.py:436:41` — widgets/block_editor_view.py:697
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:436:41"))
  ```
- `widgets/block_editor_view.py:444:41` — widgets/block_editor_view.py:710
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:444:41"))
  ```
- `widgets/block_editor_view.py:444:41` — widgets/block_editor_view.py:716
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:444:41"))
  ```
- `widgets/block_editor_view.py:446:37` — widgets/block_editor_view.py:718
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:446:37"))
  ```
- `widgets/block_editor_view.py:455:33` — widgets/block_editor_view.py:727
  ```
  self.btn_mono.set_tooltip_text(t("widgets/block_editor_view.py:455:33"))
  ```
- `widgets/block_editor_view.py:778:42` — widgets/block_editor_view.py:1118
  ```
  self.file_label.set_text(t("widgets/block_editor_view.py:778:42"))
  ```
- `widgets/block_editor_view.py:823:41` — widgets/block_editor_view.py:1347
  ```
  name_entry.set_placeholder_text(specs[0][2] or t("widgets/block_editor_view.py:823:41"))
  ```
- `widgets/block_editor_view.py:823:41` — widgets/block_editor_view.py:1353
  ```
  name_entry.set_placeholder_text(specs[idx][2] or t("widgets/block_editor_view.py:823:41"))
  ```
- `widgets/block_editor_view.py:953:35` — widgets/block_editor_view.py:1636
  ```
  self.file_label.set_text(tf("widgets/block_editor_view.py:953:35", path.name))
  ```
- `widgets/block_editor_view.py:1013:39` — widgets/block_editor_view.py:1764
  ```
  self.file_label.set_text(tf("widgets/block_editor_view.py:1013:39", exc))
  ```

## widgets/block_list_shell.py (2 clé(s))

- `widgets/block_list_shell.py:search` — widgets/block_list_shell.py:77
  ```
  self.search_entry.set_placeholder_text(t("widgets/block_list_shell.py:search"))
  ```
- `widgets/block_list_shell.py:add` — widgets/block_list_shell.py:96
  ```
  btn_add.set_tooltip_text(add_tooltip or t("widgets/block_list_shell.py:add"))
  ```

## widgets/c_compiler_dialog.py (16 clé(s))

- `widgets/c_compiler_dialog.py:27:24` — widgets/c_compiler_dialog.py:30
  ```
  self.set_title(t("widgets/c_compiler_dialog.py:27:24"))
  ```
- `widgets/c_compiler_dialog.py:73:38` — widgets/c_compiler_dialog.py:79
  ```
  btn_new_tab.set_tooltip_text(t("widgets/c_compiler_dialog.py:73:38"))
  ```
- `widgets/c_compiler_dialog.py:92:43` — widgets/c_compiler_dialog.py:103
  ```
  editor_header.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:92:43"), css_classes=["heading"], xalign=0))
  ```
- `widgets/c_compiler_dialog.py:95:35` — widgets/c_compiler_dialog.py:105
  ```
  btn_open.set_tooltip_text(t("widgets/c_compiler_dialog.py:95:35"))
  ```
- `widgets/c_compiler_dialog.py:106:40` — widgets/c_compiler_dialog.py:146
  ```
  btn_compile.set_tooltip_text(t("widgets/c_compiler_dialog.py:106:40"))
  ```
- `widgets/c_compiler_dialog.py:110:41` — widgets/c_compiler_dialog.py:151
  ```
  btn_optimize.set_tooltip_text(t("widgets/c_compiler_dialog.py:110:41"))
  ```
- `widgets/c_compiler_dialog.py:120:41` — widgets/c_compiler_dialog.py:161
  ```
  dest_box.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:120:41"), xalign=0))
  ```
- `widgets/c_compiler_dialog.py:123:44` — widgets/c_compiler_dialog.py:164
  ```
  self.entry_folder.set_tooltip_text(t("widgets/c_compiler_dialog.py:123:44"))
  ```
- `widgets/c_compiler_dialog.py:126:41` — widgets/c_compiler_dialog.py:167
  ```
  dest_box.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:126:41"), xalign=0))
  ```
- `widgets/c_compiler_dialog.py:129:46` — widgets/c_compiler_dialog.py:170
  ```
  self.entry_filename.set_tooltip_text(t("widgets/c_compiler_dialog.py:129:46"))
  ```
- `widgets/c_compiler_dialog.py:169:40` — widgets/c_compiler_dialog.py:185
  ```
  page_compiler.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:169:40"), xalign=0))
  ```
- `widgets/c_compiler_dialog.py:183:40` — widgets/c_compiler_dialog.py:206
  ```
  page_ia.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:183:40"), xalign=0, css_classes=["heading"]))
  ```
- `widgets/c_compiler_dialog.py:194:32` — widgets/c_compiler_dialog.py:222
  ```
  sender="ai", label=t("widgets/c_compiler_dialog.py:194:32")
  ```
- `widgets/c_compiler_dialog.py:327:119` — widgets/c_compiler_dialog.py:367
  ```
  self.ai_chat.add_message("✅ Code optimisé généré et appliqué dans l'éditeur.", sender="ai", label=t("widgets/c_compiler_dialog.py:327:119"),
  ```
- `widgets/c_compiler_dialog.py:334:109` — widgets/c_compiler_dialog.py:371
  ```
  self.ai_chat.add_message("❌ Échec de la génération d'optimisation.", sender="ai", label=t("widgets/c_compiler_dialog.py:334:109"))
  ```

## widgets/cache_manager_dialog.py (11 clé(s))

- `widgets/cache_manager_dialog.py:141:32` — widgets/cache_manager_dialog.py:179
  ```
  super().__init__(title=t("widgets/cache_manager_dialog.py:141:32"))
  ```
- `widgets/cache_manager_dialog.py:161:42` — widgets/cache_manager_dialog.py:210
  ```
  btn_clear_all.set_tooltip_text(t("widgets/cache_manager_dialog.py:161:42"))
  ```
- `widgets/cache_manager_dialog.py:164:75` — widgets/cache_manager_dialog.py:213
  ```
  btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); btn_refresh.set_tooltip_text(t("widgets/cache_manager_dialog.py:164:75"))
  ```

## widgets/conf_dialog.py (2 clé(s))

- `widgets/conf_dialog.py:71:37` — widgets/conf_dialog.py:71
  ```
  return self._toast(tf("widgets/conf_dialog.py:71:37", k, e))
  ```
- `widgets/conf_dialog.py:75:33` — widgets/conf_dialog.py:75
  ```
  return self._toast(tf("widgets/conf_dialog.py:75:33", e))
  ```

## widgets/console_log_dialog.py (6 clé(s))

- `widgets/console_log_dialog.py:63:41` — widgets/console_log_dialog.py:63
  ```
  self.btn_pause.set_tooltip_text(t("widgets/console_log_dialog.py:63:41"))
  ```
- `widgets/console_log_dialog.py:66:37` — widgets/console_log_dialog.py:67
  ```
  btn_copy.set_tooltip_text(t("widgets/console_log_dialog.py:66:37"))
  ```
- `widgets/console_log_dialog.py:70:37` — widgets/console_log_dialog.py:72
  ```
  btn_save.set_tooltip_text(t("widgets/console_log_dialog.py:70:37"))
  ```
- `widgets/console_log_dialog.py:75:36` — widgets/console_log_dialog.py:77
  ```
  btn_clear.set_tooltip_text(t("widgets/console_log_dialog.py:75:36"))
  ```
- `widgets/console_log_dialog.py:136:36` — widgets/console_log_dialog.py:137
  ```
  self.lbl_status.set_label(tf("widgets/console_log_dialog.py:136:36", n))
  ```
- `widgets/console_log_dialog.py:150:34` — widgets/console_log_dialog.py:152
  ```
  d = Gtk.FileDialog(title=t("widgets/console_log_dialog.py:150:34"))
  ```

## widgets/control_panel/ai_services.py (23 clé(s))

- `widgets/control_panel.py:972:46` — widgets/control_panel/ai_services.py:18
  ```
  self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:972:46"))
  ```
- `widgets/control_panel.py:973:45` — widgets/control_panel/ai_services.py:19
  ```
  self.llama_status_text.set_text(t("widgets/control_panel.py:973:45"))
  ```
- `widgets/control_panel.py:976:44` — widgets/control_panel/ai_services.py:22
  ```
  self.btn_setup_llama.set_tooltip_text(t("widgets/control_panel.py:976:44"))
  ```
- `widgets/control_panel.py:979:46` — widgets/control_panel/ai_services.py:25
  ```
  self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:979:46"))
  ```
- `widgets/control_panel.py:980:45` — widgets/control_panel/ai_services.py:26
  ```
  self.llama_status_text.set_text(t("widgets/control_panel.py:980:45"))
  ```
- `widgets/control_panel.py:983:44` — widgets/control_panel/ai_services.py:29
  ```
  self.btn_setup_llama.set_tooltip_text(t("widgets/control_panel.py:983:44"))
  ```
- `widgets/control_panel/ai_services.py:52:34` — widgets/control_panel/ai_services.py:52
  ```
  self.show_toast(tf("widgets/control_panel/ai_services.py:52:34", exc))
  ```
- `widgets/control_panel.py:1000:48` — widgets/control_panel/ai_services.py:59
  ```
  self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:1000:48"))
  ```
- `widgets/control_panel.py:1001:47` — widgets/control_panel/ai_services.py:60
  ```
  self.whisper_status_text.set_text(t("widgets/control_panel.py:1001:47"))
  ```
- `widgets/control_panel.py:1004:46` — widgets/control_panel/ai_services.py:63
  ```
  self.btn_setup_whisper.set_tooltip_text(t("widgets/control_panel.py:1004:46"))
  ```
- `widgets/control_panel.py:1007:48` — widgets/control_panel/ai_services.py:66
  ```
  self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:1007:48"))
  ```
- `widgets/control_panel.py:1008:47` — widgets/control_panel/ai_services.py:67
  ```
  self.whisper_status_text.set_text(t("widgets/control_panel.py:1008:47"))
  ```
- `widgets/control_panel.py:1011:46` — widgets/control_panel/ai_services.py:70
  ```
  self.btn_setup_whisper.set_tooltip_text(t("widgets/control_panel.py:1011:46"))
  ```
- `widgets/control_panel/ai_services.py:92:34` — widgets/control_panel/ai_services.py:92
  ```
  self.show_toast(tf("widgets/control_panel/ai_services.py:92:34", exc))
  ```
- `widgets/control_panel.py:1028:49` — widgets/control_panel/ai_services.py:99
  ```
  self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:1028:49"))
  ```
- `widgets/control_panel.py:1029:48` — widgets/control_panel/ai_services.py:100
  ```
  self.crispasr_status_text.set_text(t("widgets/control_panel.py:1029:48"))
  ```
- `widgets/control_panel.py:1032:47` — widgets/control_panel/ai_services.py:103
  ```
  self.btn_setup_crispasr.set_tooltip_text(t("widgets/control_panel.py:1032:47"))
  ```
- `widgets/control_panel.py:1035:49` — widgets/control_panel/ai_services.py:106
  ```
  self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:1035:49"))
  ```
- `widgets/control_panel.py:1036:48` — widgets/control_panel/ai_services.py:107
  ```
  self.crispasr_status_text.set_text(t("widgets/control_panel.py:1036:48"))
  ```
- `widgets/control_panel.py:1039:47` — widgets/control_panel/ai_services.py:110
  ```
  self.btn_setup_crispasr.set_tooltip_text(t("widgets/control_panel.py:1039:47"))
  ```
- `widgets/control_panel/ai_services.py:132:34` — widgets/control_panel/ai_services.py:132
  ```
  self.show_toast(tf("widgets/control_panel/ai_services.py:132:34", exc))
  ```
- `widgets/control_panel/ai_services.py:178:34` — widgets/control_panel/ai_services.py:178
  ```
  self.show_toast(tf("widgets/control_panel/ai_services.py:178:34", port_int))
  ```
- `widgets/control_panel/ai_services.py:214:34` — widgets/control_panel/ai_services.py:214
  ```
  self.show_toast(tf("widgets/control_panel/ai_services.py:214:34", port_int))
  ```

## widgets/control_panel/dashboard.py (1 clé(s))


## widgets/control_panel/db_archives.py (21 clé(s))

- `widgets/control_panel.py:6199:35` — widgets/control_panel/db_archives.py:86
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:6199:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:6205:40` — widgets/control_panel/db_archives.py:91
  ```
  header_info = Gtk.Label(label=tf("widgets/control_panel.py:6205:40", len(stats))); header_info.add_css_class("heading"); content.append(header_info); content.append(Gtk.Separator())
  ```
- `widgets/control_panel.py:6209:52` — widgets/control_panel/db_archives.py:96
  ```
  self.current_table_label = Gtk.Label(label=t("widgets/control_panel.py:6209:52"), xalign=0); self.current_table_label.add_css_class("heading"); details_box.append(self.current_table_label)
  ```
- `widgets/control_panel.py:6213:41` — widgets/control_panel/db_archives.py:100
  ```
  self.btn_csv = Gtk.Button(icon_name="text-x-generic-symbolic", tooltip_text=t("widgets/control_panel.py:6213:41")); self.btn_csv.add_css_class("ctrl-btn"); self.btn_csv.set_sensitive(False); self.btn_
  ```
- `widgets/control_panel.py:6214:43` — widgets/control_panel/db_archives.py:101
  ```
  self.btn_excel = Gtk.Button(icon_name="x-office-spreadsheet-symbolic", tooltip_text=t("widgets/control_panel.py:6214:43")); self.btn_excel.add_css_class("ctrl-btn"); self.btn_excel.set_sensitive(False
  ```
- `widgets/control_panel.py:6218:41` — widgets/control_panel/db_archives.py:105
  ```
  lbl_empty = Gtk.Label(label=t("widgets/control_panel.py:6218:41")); lbl_empty.set_margin_top(20); lbl_empty.add_css_class("dim-label"); self.listbox_tables.append(lbl_empty)
  ```
- `widgets/control_panel.py:6224:44` — widgets/control_panel/db_archives.py:110
  ```
  lbl = Gtk.Label(label=tf("widgets/control_panel.py:6224:44", item['table']), xalign=0); lbl.add_css_class("dim-label")
  ```
- `widgets/control_panel.py:6226:44` — widgets/control_panel/db_archives.py:112
  ```
  lbl = Gtk.Label(label=tf("widgets/control_panel.py:6226:44", item['table'], item['total_rows']), xalign=0); lbl.set_margin_start(8); lbl.set_margin_top(6); lbl.set_margin_bottom(6)
  ```
- `widgets/control_panel.py:6235:47` — widgets/control_panel/db_archives.py:123
  ```
  self.current_table_label.set_text(t("widgets/control_panel.py:6235:47"))
  ```
- `widgets/control_panel.py:6240:48` — widgets/control_panel/db_archives.py:127
  ```
  self.current_table_label.set_text(tf("widgets/control_panel.py:6240:48", item['table']))
  ```
- `widgets/control_panel.py:6242:44` — widgets/control_panel/db_archives.py:129
  ```
  self.current_table_label.set_text(tf("widgets/control_panel.py:6242:44", item['table'], len(item['data']), item['total_rows']))
  ```
- `widgets/control_panel.py:6262:44` — widgets/control_panel/db_archives.py:149
  ```
  dialog = Gtk.FileDialog(title=tf("widgets/control_panel.py:6262:44", self.current_selected_table_data['table']))
  ```
- `widgets/control_panel.py:6287:44` — widgets/control_panel/db_archives.py:174
  ```
  dialog = Gtk.FileDialog(title=tf("widgets/control_panel.py:6287:44", self.current_selected_table_data['table']))
  ```
- `widgets/control_panel/db_archives.py:218:58` — widgets/control_panel/db_archives.py:218
  ```
  if not gy_path.exists(): return self.show_toast(tf("widgets/control_panel/db_archives.py:218:58", gy_path))
  ```
- `widgets/control_panel.py:6345:35` — widgets/control_panel/db_archives.py:239
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:6345:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
  ```
- `widgets/control_panel.py:6350:39` — widgets/control_panel/db_archives.py:246
  ```
  btn_browse.set_tooltip_text(t("widgets/control_panel.py:6350:39"))
  ```
- `widgets/control_panel.py:6351:40` — widgets/control_panel/db_archives.py:247
  ```
  content.append(Gtk.Label(label=t("widgets/control_panel.py:6351:40"), xalign=0)); content.append(box_path)
  ```
- `widgets/control_panel.py:6353:78` — widgets/control_panel/db_archives.py:249
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_save = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=t("widgets/control_panel.py:6353:78")); btn_save.add_css_class("sugge
  ```
- `widgets/control_panel.py:6353:39` — widgets/control_panel/db_archives.py:250
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:6353:39"))
  ```
- `widgets/control_panel.py:6377:30` — widgets/control_panel/db_archives.py:276
  ```
  Gtk.FileDialog(title=t("widgets/control_panel.py:6377:30")).open(self.get_root(), None, self._on_decompress_selected)
  ```

## widgets/control_panel/django_commands.py (53 clé(s))

- `widgets/control_panel.py:1058:87` — widgets/control_panel/django_commands.py:25
  ```
  self.current_session = self.sessions[str(root)]; self.session_label.set_text(tf("widgets/control_panel.py:1058:87", root.name))
  ```
- `widgets/control_panel.py:1161:17` — widgets/control_panel/django_commands.py:129
  ```
  title = t("widgets/control_panel.py:1161:17")
  ```
- `widgets/control_panel.py:1166:36` — widgets/control_panel/django_commands.py:135
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1166:36"), xalign=0, wrap=True))
  ```
- `widgets/control_panel.py:1167:49` — widgets/control_panel/django_commands.py:136
  ```
  entry_apps = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1167:49")); entry_apps.set_hexpand(True)
  ```
- `widgets/control_panel.py:1170:36` — widgets/control_panel/django_commands.py:139
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1170:36"), xalign=0))
  ```
- `widgets/control_panel.py:1174:39` — widgets/control_panel/django_commands.py:144
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1174:39"))
  ```
- `widgets/control_panel.py:1175:35` — widgets/control_panel/django_commands.py:146
  ```
  btn_ok.set_tooltip_text(t("widgets/control_panel.py:1175:35"))
  ```
- `widgets/control_panel.py:1196:19` — widgets/control_panel/django_commands.py:168
  ```
  title=t("widgets/control_panel.py:1196:19"),
  ```
- `widgets/control_panel.py:keys:filter_fixtures` — widgets/control_panel/django_commands.py:174
  ```
  json_filter = Gtk.FileFilter(); json_filter.set_name(t("widgets/control_panel.py:keys:filter_fixtures"))
  ```
- `widgets/control_panel.py:1228:36` — widgets/control_panel/django_commands.py:201
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1228:36"), xalign=0))
  ```
- `widgets/control_panel.py:1229:48` — widgets/control_panel/django_commands.py:202
  ```
  entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1229:48")); entry_app.set_hexpand(True)
  ```
- `widgets/control_panel.py:1231:36` — widgets/control_panel/django_commands.py:204
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1231:36"), xalign=0))
  ```
- `widgets/control_panel.py:1232:48` — widgets/control_panel/django_commands.py:205
  ```
  entry_mig = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1232:48")); entry_mig.set_hexpand(True)
  ```
- `widgets/control_panel.py:1235:39` — widgets/control_panel/django_commands.py:209
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1235:39"))
  ```
- `widgets/control_panel.py:1236:35` — widgets/control_panel/django_commands.py:211
  ```
  btn_ok.set_tooltip_text(t("widgets/control_panel.py:1236:35"))
  ```
- `widgets/control_panel.py:1259:36` — widgets/control_panel/django_commands.py:236
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1259:36"), xalign=0))
  ```
- `widgets/control_panel.py:1260:48` — widgets/control_panel/django_commands.py:237
  ```
  entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1260:48")); entry_app.set_hexpand(True)
  ```
- `widgets/control_panel.py:1262:36` — widgets/control_panel/django_commands.py:239
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1262:36"), xalign=0))
  ```
- `widgets/control_panel.py:1263:50` — widgets/control_panel/django_commands.py:240
  ```
  entry_start = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1263:50")); entry_start.set_hexpand(True)
  ```
- `widgets/control_panel.py:1265:36` — widgets/control_panel/django_commands.py:242
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1265:36"), xalign=0))
  ```
- `widgets/control_panel.py:1266:48` — widgets/control_panel/django_commands.py:243
  ```
  entry_end = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1266:48")); entry_end.set_hexpand(True)
  ```
- `widgets/control_panel.py:1269:39` — widgets/control_panel/django_commands.py:247
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
  ```
- `widgets/control_panel.py:1270:35` — widgets/control_panel/django_commands.py:249
  ```
  btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))
  ```
- `widgets/control_panel.py:1294:18` — widgets/control_panel/django_commands.py:273
  ```
  title = tf("widgets/control_panel.py:1294:18", flag)
  ```
- `widgets/control_panel.py:1298:36` — widgets/control_panel/django_commands.py:278
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1298:36"), xalign=0))
  ```
- `widgets/control_panel.py:1299:48` — widgets/control_panel/django_commands.py:279
  ```
  entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48")); entry_app.set_hexpand(True)
  ```
- `widgets/control_panel.py:1303:40` — widgets/control_panel/django_commands.py:283
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1303:40"), xalign=0))
  ```
- `widgets/control_panel.py:1304:52` — widgets/control_panel/django_commands.py:284
  ```
  entry_mig = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1304:52")); entry_mig.set_hexpand(True)
  ```
- `widgets/control_panel.py:1307:39` — widgets/control_panel/django_commands.py:288
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1307:39"))
  ```
- `widgets/control_panel.py:1308:35` — widgets/control_panel/django_commands.py:290
  ```
  btn_ok.set_tooltip_text(t("widgets/control_panel.py:1308:35"))
  ```
- `widgets/control_panel.py:1329:32` — widgets/control_panel/django_commands.py:312
  ```
  dlg = Gtk.Dialog(title=t("widgets/control_panel.py:1329:32"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:1333:36` — widgets/control_panel/django_commands.py:317
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:1333:36"), xalign=0))
  ```
- `widgets/control_panel.py:1334:44` — widgets/control_panel/django_commands.py:318
  ```
  entry = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1334:44")); entry.set_hexpand(True)
  ```
- `widgets/control_panel.py:1337:39` — widgets/control_panel/django_commands.py:322
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1337:39"))
  ```
- `widgets/control_panel.py:1338:35` — widgets/control_panel/django_commands.py:324
  ```
  btn_ok.set_tooltip_text(t("widgets/control_panel.py:1338:35"))
  ```
- `widgets/control_panel.py:1359:35` — widgets/control_panel/django_commands.py:346
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1359:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
  ```
- `widgets/control_panel.py:1363:37` — widgets/control_panel/django_commands.py:351
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1363:37"), xalign=0), 0, 0, 1, 1)
  ```
- `widgets/control_panel.py:1365:37` — widgets/control_panel/django_commands.py:353
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1365:37"), xalign=0), 0, 1, 1, 1)
  ```
- `widgets/control_panel.py:1366:69` — widgets/control_panel/django_commands.py:354
  ```
  entry_email = Gtk.Entry(); entry_email.set_placeholder_text(t("widgets/control_panel.py:1366:69")); grid.attach(entry_email, 1, 1, 1, 1)
  ```
- `widgets/control_panel.py:1367:37` — widgets/control_panel/django_commands.py:355
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1367:37"), xalign=0), 0, 2, 1, 1)
  ```
- `widgets/control_panel.py:1369:37` — widgets/control_panel/django_commands.py:357
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1369:37"), xalign=0), 0, 3, 1, 1)
  ```
- `widgets/control_panel.py:1373:81` — widgets/control_panel/django_commands.py:361
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_create = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/control_panel.py:1373:81"), css_classes=["suggested-action"])
  ```
- `widgets/control_panel.py:1373:39` — widgets/control_panel/django_commands.py:362
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1373:39"))
  ```
- `widgets/control_panel.py:1389:35` — widgets/control_panel/django_commands.py:379
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1389:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:1399:36` — widgets/control_panel/django_commands.py:390
  ```
  info_lbl = Gtk.Label(label=t("widgets/control_panel.py:1399:36"), xalign=0, margin_bottom=8)
  ```
- `widgets/control_panel.py:1411:39` — widgets/control_panel/django_commands.py:403
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1411:39"))
  ```
- `widgets/control_panel.py:1412:39` — widgets/control_panel/django_commands.py:405
  ```
  btn_create.set_tooltip_text(t("widgets/control_panel.py:1412:39"))
  ```
- `widgets/control_panel/django_commands.py:446:34` — widgets/control_panel/django_commands.py:446
  ```
  self.show_toast(tf("widgets/control_panel/django_commands.py:446:34", app_name))
  ```
- `widgets/control_panel.py:1458:35` — widgets/control_panel/django_commands.py:452
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1458:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:1467:36` — widgets/control_panel/django_commands.py:462
  ```
  info_lbl = Gtk.Label(label=t("widgets/control_panel.py:1467:36"), xalign=0, margin_bottom=8)
  ```
- `widgets/control_panel.py:1478:39` — widgets/control_panel/django_commands.py:474
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1478:39"))
  ```
- `widgets/control_panel.py:1479:39` — widgets/control_panel/django_commands.py:476
  ```
  btn_create.set_tooltip_text(t("widgets/control_panel.py:1479:39"))
  ```
- `widgets/control_panel/django_commands.py:512:34` — widgets/control_panel/django_commands.py:512
  ```
  self.show_toast(tf("widgets/control_panel/django_commands.py:512:34", project_name))
  ```

## widgets/control_panel/nginx_ssh.py (40 clé(s))

- `widgets/control_panel.py:5199:35` — widgets/control_panel/nginx_ssh.py:21
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:5199:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:5213:36` — widgets/control_panel/nginx_ssh.py:35
  ```
  lbl_sec1 = Gtk.Label(label=t("widgets/control_panel.py:5213:36"), css_classes=["control-section-title"], xalign=0, margin_bottom=4)
  ```
- `widgets/control_panel.py:5215:37` — widgets/control_panel/nginx_ssh.py:37
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5215:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5221:37` — widgets/control_panel/nginx_ssh.py:43
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5221:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5223:37` — widgets/control_panel/nginx_ssh.py:45
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5223:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5226:42` — widgets/control_panel/nginx_ssh.py:48
  ```
  row_force.append(Gtk.Label(label=t("widgets/control_panel.py:5226:42"), xalign=0))
  ```
- `widgets/control_panel.py:5229:36` — widgets/control_panel/nginx_ssh.py:51
  ```
  lbl_sec2 = Gtk.Label(label=t("widgets/control_panel.py:5229:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
  ```
- `widgets/control_panel.py:5231:37` — widgets/control_panel/nginx_ssh.py:53
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5231:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5233:41` — widgets/control_panel/nginx_ssh.py:55
  ```
  entry_upstream.set_tooltip_text(t("widgets/control_panel.py:5233:41"))
  ```
- `widgets/control_panel.py:5235:37` — widgets/control_panel/nginx_ssh.py:57
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5235:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5237:37` — widgets/control_panel/nginx_ssh.py:59
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5237:37"), xalign=0), 0, row, 2, 1); row += 1
  ```
- `widgets/control_panel.py:5242:36` — widgets/control_panel/nginx_ssh.py:64
  ```
  lbl_sec3 = Gtk.Label(label=t("widgets/control_panel.py:5242:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
  ```
- `widgets/control_panel.py:5244:37` — widgets/control_panel/nginx_ssh.py:66
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5244:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5246:37` — widgets/control_panel/nginx_ssh.py:68
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5246:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5248:37` — widgets/control_panel/nginx_ssh.py:70
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5248:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5250:37` — widgets/control_panel/nginx_ssh.py:72
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5250:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5252:36` — widgets/control_panel/nginx_ssh.py:74
  ```
  lbl_sec4 = Gtk.Label(label=t("widgets/control_panel.py:5252:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
  ```
- `widgets/control_panel.py:5254:37` — widgets/control_panel/nginx_ssh.py:76
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5254:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5256:37` — widgets/control_panel/nginx_ssh.py:78
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5256:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5260:40` — widgets/control_panel/nginx_ssh.py:82
  ```
  row_sec.append(Gtk.Label(label=t("widgets/control_panel.py:5260:40"))); row_sec.append(sw_headers)
  ```
- `widgets/control_panel.py:5262:40` — widgets/control_panel/nginx_ssh.py:84
  ```
  row_sec.append(Gtk.Label(label=t("widgets/control_panel.py:5262:40"))); row_sec.append(sw_buffer)
  ```
- `widgets/control_panel.py:5264:36` — widgets/control_panel/nginx_ssh.py:86
  ```
  lbl_sec5 = Gtk.Label(label=t("widgets/control_panel.py:5264:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
  ```
- `widgets/control_panel.py:5266:37` — widgets/control_panel/nginx_ssh.py:88
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5266:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5268:37` — widgets/control_panel/nginx_ssh.py:90
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5268:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5270:37` — widgets/control_panel/nginx_ssh.py:92
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5270:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5274:36` — widgets/control_panel/nginx_ssh.py:96
  ```
  info_lbl = Gtk.Label(label=t("widgets/control_panel.py:5274:36"), css_classes=["dim-label"], margin_top=8, xalign=0)
  ```
- `widgets/control_panel.py:5277:39` — widgets/control_panel/nginx_ssh.py:100
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:5277:39"))
  ```
- `widgets/control_panel.py:5278:37` — widgets/control_panel/nginx_ssh.py:102
  ```
  btn_save.set_tooltip_text(t("widgets/control_panel.py:5278:37"))
  ```
- `widgets/control_panel.py:5442:35` — widgets/control_panel/nginx_ssh.py:267
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:5442:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:5453:35` — widgets/control_panel/nginx_ssh.py:279
  ```
  lbl_srv = Gtk.Label(label=t("widgets/control_panel.py:5453:35"), css_classes=["control-section-title"], xalign=0, margin_bottom=4)
  ```
- `widgets/control_panel.py:5455:37` — widgets/control_panel/nginx_ssh.py:281
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5455:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5457:35` — widgets/control_panel/nginx_ssh.py:283
  ```
  lbl_cli = Gtk.Label(label=t("widgets/control_panel.py:5457:35"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
  ```
- `widgets/control_panel.py:5459:37` — widgets/control_panel/nginx_ssh.py:285
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5459:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5461:37` — widgets/control_panel/nginx_ssh.py:287
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5461:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5463:37` — widgets/control_panel/nginx_ssh.py:289
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5463:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5465:37` — widgets/control_panel/nginx_ssh.py:291
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5465:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5471:37` — widgets/control_panel/nginx_ssh.py:297
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5471:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:5472:125` — widgets/control_panel/nginx_ssh.py:298
  ```
  entry_key = Gtk.Entry(); entry_key.set_text(cfg.get("ssh_client_key", "~/.ssh/id_rsa")); entry_key.set_tooltip_text(t("widgets/control_panel.py:5472:125")); grid.attach(entry_key, 1, row, 1, 1); row +
  ```
- `widgets/control_panel.py:5475:39` — widgets/control_panel/nginx_ssh.py:302
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:5475:39"))
  ```
- `widgets/control_panel.py:5476:37` — widgets/control_panel/nginx_ssh.py:304
  ```
  btn_save.set_tooltip_text(t("widgets/control_panel.py:5476:37"))
  ```

## widgets/control_panel/panel.py (98 clé(s))

- `widgets/control_panel.py:306:46` — widgets/control_panel/panel.py:228
  ```
  self.session_label = Gtk.Label(label=t("widgets/control_panel.py:306:46")); self.session_label.add_css_class("control-section-title"); self.session_label.set_xalign(0); self.append(self.session_label)
  ```
- `widgets/control_panel.py:320:32` — widgets/control_panel/panel.py:242
  ```
  lbl1 = Gtk.Label(label=t("widgets/control_panel.py:320:32")); lbl1.add_css_class("control-section-title"); lbl1.set_xalign(0); self.append(lbl1)
  ```
- `widgets/control_panel.py:322:47` — widgets/control_panel/panel.py:244
  ```
  self.dev_port_label = Gtk.Label(label=t("widgets/control_panel.py:322:47")); self.dev_port_label.add_css_class("ctrl-btn-small"); self.dev_port_label.set_xalign(0); self.append(self.dev_port_label)
  ```
- `widgets/control_panel.py:tor:prepare_env_btn_tip` — widgets/control_panel/panel.py:253
  ```
  btn_prepare_env_top.set_tooltip_text(t("widgets/control_panel.py:tor:prepare_env_btn_tip"))
  ```
- `widgets/control_panel.py:325:52` — widgets/control_panel/panel.py:258
  ```
  self.gunicorn_port_label = Gtk.Label(label=t("widgets/control_panel.py:325:52")); self.gunicorn_port_label.add_css_class("ctrl-btn-small"); self.gunicorn_port_label.set_xalign(0); self.append(self.gun
  ```
- `widgets/control_panel.py:331:1` — widgets/control_panel/panel.py:267
  ```
  btn_gunicorn_tor.set_tooltip_text(t("widgets/control_panel.py:331:1"))
  ```
- `widgets/control_panel.py:django:gunicorn_tor_stop_tip` — widgets/control_panel/panel.py:272
  ```
  btn_gunicorn_tor_stop.set_tooltip_text(t("widgets/control_panel.py:django:gunicorn_tor_stop_tip"))
  ```
- `widgets/control_panel.py:django:relay_start_tip` — widgets/control_panel/panel.py:285
  ```
  btn_relay_direct.set_tooltip_text(t("widgets/control_panel.py:django:relay_start_tip"))
  ```
- `widgets/control_panel.py:django:relay_stop_tip` — widgets/control_panel/panel.py:290
  ```
  btn_relay_direct_stop.set_tooltip_text(t("widgets/control_panel.py:django:relay_stop_tip"))
  ```
- `widgets/control_panel.py:329:32` — widgets/control_panel/panel.py:298
  ```
  lbl2 = Gtk.Label(label=t("widgets/control_panel.py:329:32")); lbl2.add_css_class("control-section-title"); lbl2.set_xalign(0); self.append(lbl2)
  ```
- `widgets/control_panel.py:332:34` — widgets/control_panel/panel.py:301
  ```
  lbl_mm = Gtk.Label(label=t("widgets/control_panel.py:332:34")); lbl_mm.add_css_class("dim-label"); lbl_mm.set_xalign(0); lbl_mm.set_margin_top(4); self.append(lbl_mm)
  ```
- `widgets/control_panel.py:348:35` — widgets/control_panel/panel.py:317
  ```
  lbl_mig = Gtk.Label(label=t("widgets/control_panel.py:348:35")); lbl_mig.add_css_class("dim-label"); lbl_mig.set_xalign(0); lbl_mig.set_margin_top(6); self.append(lbl_mig)
  ```
- `widgets/control_panel.py:365:37` — widgets/control_panel/panel.py:334
  ```
  lbl_other = Gtk.Label(label=t("widgets/control_panel.py:365:37")); lbl_other.add_css_class("dim-label"); lbl_other.set_xalign(0); lbl_other.set_margin_top(6); self.append(lbl_other)
  ```
- `widgets/control_panel.py:395:38` — widgets/control_panel/panel.py:364
  ```
  lbl_backup = Gtk.Label(label=t("widgets/control_panel.py:395:38")); lbl_backup.add_css_class("dim-label"); lbl_backup.set_xalign(0); lbl_backup.set_margin_top(6); self.append(lbl_backup)
  ```
- `widgets/control_panel.py:413:34` — widgets/control_panel/panel.py:382
  ```
  lbl_db = Gtk.Label(label=t("widgets/control_panel.py:413:34")); lbl_db.add_css_class("control-section-title"); lbl_db.set_xalign(0); self.append(lbl_db)
  ```
- `widgets/control_panel.py:458:41` — widgets/control_panel/panel.py:417
  ```
  lbl_db_django = Gtk.Label(label=t("widgets/control_panel.py:458:41")); lbl_db_django.add_css_class("control-section-title"); lbl_db_django.set_xalign(0); lbl_db_django.set_margin_top(8); self.append(l
  ```
- `widgets/control_panel.py:460:111` — widgets/control_panel/panel.py:419
  ```
  btn_db_stats.add_css_class("ctrl-btn"); btn_db_stats.set_hexpand(True); btn_db_stats.set_tooltip_text(t("widgets/control_panel.py:460:111"))
  ```
- `widgets/control_panel.py:467:35` — widgets/control_panel/panel.py:426
  ```
  lbl_ssl = Gtk.Label(label=t("widgets/control_panel.py:467:35")); lbl_ssl.add_css_class("control-section-title"); lbl_ssl.set_xalign(0); self.append(lbl_ssl)
  ```
- `widgets/control_panel.py:473:38` — widgets/control_panel/panel.py:432
  ```
  btn_gen_ssl.set_tooltip_text(t("widgets/control_panel.py:473:38"))
  ```
- `widgets/control_panel.py:ssl:disable_btn_tip` — widgets/control_panel/panel.py:438
  ```
  btn_disable_ssl.set_tooltip_text(t("widgets/control_panel.py:ssl:disable_btn_tip"))
  ```
- `widgets/control_panel.py:ssl:reenable_btn_tip` — widgets/control_panel/panel.py:444
  ```
  btn_reenable_ssl.set_tooltip_text(t("widgets/control_panel.py:ssl:reenable_btn_tip"))
  ```
- `widgets/control_panel.py:480:34` — widgets/control_panel/panel.py:451
  ```
  lbl_pg = Gtk.Label(label=t("widgets/control_panel.py:480:34")); lbl_pg.add_css_class("control-section-title"); lbl_pg.set_xalign(0); self.append(lbl_pg)
  ```
- `widgets/control_panel.py:482:37` — widgets/control_panel/panel.py:454
  ```
  btn_init.set_tooltip_text(t("widgets/control_panel.py:482:37"))
  ```
- `widgets/control_panel.py:483:39` — widgets/control_panel/panel.py:456
  ```
  btn_create.set_tooltip_text(t("widgets/control_panel.py:483:39"))
  ```
- `widgets/control_panel.py:490:40` — widgets/control_panel/panel.py:463
  ```
  btn_pg_backup.set_tooltip_text(t("widgets/control_panel.py:490:40"))
  ```
- `widgets/control_panel.py:496:41` — widgets/control_panel/panel.py:469
  ```
  btn_pg_restore.set_tooltip_text(t("widgets/control_panel.py:496:41"))
  ```
- `widgets/control_panel.py:505:50` — widgets/control_panel/panel.py:478
  ```
  pg_backup_dir_row.append(Gtk.Label(label=t("widgets/control_panel.py:505:50")))
  ```
- `widgets/control_panel.py:511:51` — widgets/control_panel/panel.py:484
  ```
  self.entry_pg_backup_dir.set_tooltip_text(t("widgets/control_panel.py:511:51"))
  ```
- `widgets/control_panel.py:515:44` — widgets/control_panel/panel.py:488
  ```
  btn_pg_backup_dir.set_tooltip_text(t("widgets/control_panel.py:515:44"))
  ```
- `widgets/control_panel.py:529:44` — widgets/control_panel/panel.py:502
  ```
  pg_auto_box.append(Gtk.Label(label=t("widgets/control_panel.py:529:44")))
  ```
- `widgets/control_panel.py:keys:unit_minutes` — widgets/control_panel/panel.py:507
  ```
  pg_auto_box.append(Gtk.Label(label=t("widgets/control_panel.py:keys:unit_minutes")))
  ```
- `widgets/control_panel.py:541:39` — widgets/control_panel/panel.py:514
  ```
  btn_pg_reset.set_tooltip_text(t("widgets/control_panel.py:541:39"))
  ```
- `widgets/control_panel.py:547:39` — widgets/control_panel/panel.py:520
  ```
  lbl_pg_repl = Gtk.Label(label=t("widgets/control_panel.py:547:39")); lbl_pg_repl.add_css_class("control-section-title"); lbl_pg_repl.set_xalign(0); self.append(lbl_pg_repl)
  ```
- `widgets/control_panel.py:548:40` — widgets/control_panel/panel.py:521
  ```
  hint_pg_repl = Gtk.Label(label=t("widgets/control_panel.py:548:40"))
  ```
- `widgets/control_panel.py:553:41` — widgets/control_panel/panel.py:526
  ```
  btn_pg_primary.set_tooltip_text(t("widgets/control_panel.py:553:41"))
  ```
- `widgets/control_panel.py:559:41` — widgets/control_panel/panel.py:532
  ```
  btn_pg_standby.set_tooltip_text(t("widgets/control_panel.py:559:41"))
  ```
- `widgets/control_panel.py:567:41` — widgets/control_panel/panel.py:540
  ```
  btn_pg_promote.set_tooltip_text(t("widgets/control_panel.py:567:41"))
  ```
- `widgets/control_panel.py:573:45` — widgets/control_panel/panel.py:546
  ```
  btn_pg_repl_status.set_tooltip_text(t("widgets/control_panel.py:573:45"))
  ```
- `widgets/control_panel.py:579:37` — widgets/control_panel/panel.py:552
  ```
  lbl_redis = Gtk.Label(label=t("widgets/control_panel.py:579:37")); lbl_redis.add_css_class("control-section-title"); lbl_redis.set_xalign(0); self.append(lbl_redis)
  ```
- `widgets/control_panel.py:582:42` — widgets/control_panel/panel.py:555
  ```
  lbl_redis_repl = Gtk.Label(label=t("widgets/control_panel.py:582:42")); lbl_redis_repl.add_css_class("control-section-title"); lbl_redis_repl.set_xalign(0); lbl_redis_repl.set_margin_top(6); self.appe
  ```
- `widgets/control_panel.py:583:43` — widgets/control_panel/panel.py:556
  ```
  hint_redis_repl = Gtk.Label(label=t("widgets/control_panel.py:583:43"))
  ```
- `widgets/control_panel.py:589:44` — widgets/control_panel/panel.py:562
  ```
  btn_redis_primary.set_tooltip_text(t("widgets/control_panel.py:589:44"))
  ```
- `widgets/control_panel.py:595:44` — widgets/control_panel/panel.py:568
  ```
  btn_redis_replica.set_tooltip_text(t("widgets/control_panel.py:595:44"))
  ```
- `widgets/control_panel.py:603:44` — widgets/control_panel/panel.py:576
  ```
  btn_redis_promote.set_tooltip_text(t("widgets/control_panel.py:603:44"))
  ```
- `widgets/control_panel.py:609:48` — widgets/control_panel/panel.py:582
  ```
  btn_redis_repl_status.set_tooltip_text(t("widgets/control_panel.py:609:48"))
  ```
- `widgets/control_panel.py:615:37` — widgets/control_panel/panel.py:588
  ```
  lbl_nfs_s = Gtk.Label(label=t("widgets/control_panel.py:615:37")); lbl_nfs_s.add_css_class("control-section-title"); lbl_nfs_s.set_xalign(0); self.append(lbl_nfs_s)
  ```
- `widgets/control_panel.py:619:37` — widgets/control_panel/panel.py:592
  ```
  lbl_nfs_c = Gtk.Label(label=t("widgets/control_panel.py:619:37")); lbl_nfs_c.add_css_class("control-section-title"); lbl_nfs_c.set_xalign(0); self.append(lbl_nfs_c)
  ```
- `widgets/control_panel.py:622:40` — widgets/control_panel/panel.py:595
  ```
  lbl_nfs_repl = Gtk.Label(label=t("widgets/control_panel.py:622:40")); lbl_nfs_repl.add_css_class("control-section-title"); lbl_nfs_repl.set_xalign(0); lbl_nfs_repl.set_margin_top(6); self.append(lbl_n
  ```
- `widgets/control_panel.py:623:41` — widgets/control_panel/panel.py:596
  ```
  hint_nfs_repl = Gtk.Label(label=t("widgets/control_panel.py:623:41"))
  ```
- `widgets/control_panel.py:629:42` — widgets/control_panel/panel.py:602
  ```
  btn_nfs_primary.set_tooltip_text(t("widgets/control_panel.py:629:42"))
  ```
- `widgets/control_panel.py:635:42` — widgets/control_panel/panel.py:608
  ```
  btn_nfs_replica.set_tooltip_text(t("widgets/control_panel.py:635:42"))
  ```
- `widgets/control_panel.py:643:42` — widgets/control_panel/panel.py:616
  ```
  btn_nfs_promote.set_tooltip_text(t("widgets/control_panel.py:643:42"))
  ```
- `widgets/control_panel.py:649:46` — widgets/control_panel/panel.py:622
  ```
  btn_nfs_repl_status.set_tooltip_text(t("widgets/control_panel.py:649:46"))
  ```
- `widgets/control_panel.py:657:41` — widgets/control_panel/panel.py:630
  ```
  btn_nfs_verify.set_tooltip_text(t("widgets/control_panel.py:657:41"))
  ```
- `widgets/control_panel.py:663:37` — widgets/control_panel/panel.py:636
  ```
  lbl_nginx = Gtk.Label(label=t("widgets/control_panel.py:663:37")); lbl_nginx.add_css_class("control-section-title"); lbl_nginx.set_xalign(0); self.append(lbl_nginx)
  ```
- `widgets/control_panel.py:665:45` — widgets/control_panel/panel.py:639
  ```
  btn_nginx_config.set_tooltip_text(t("widgets/control_panel.py:665:45"))
  ```
- `widgets/control_panel.py:666:46` — widgets/control_panel/panel.py:641
  ```
  btn_nginx_restart.set_tooltip_text(t("widgets/control_panel.py:666:46"))
  ```
- `widgets/control_panel.py:672:35` — widgets/control_panel/panel.py:647
  ```
  lbl_ssh = Gtk.Label(label=t("widgets/control_panel.py:672:35")); lbl_ssh.add_css_class("control-section-title"); lbl_ssh.set_xalign(0); self.append(lbl_ssh)
  ```
- `widgets/control_panel.py:674:43` — widgets/control_panel/panel.py:650
  ```
  btn_ssh_config.set_tooltip_text(t("widgets/control_panel.py:674:43"))
  ```
- `widgets/control_panel.py:675:43` — widgets/control_panel/panel.py:652
  ```
  btn_ssh_server.set_tooltip_text(t("widgets/control_panel.py:675:43"))
  ```
- `widgets/control_panel.py:681:36` — widgets/control_panel/panel.py:658
  ```
  lbl_venv = Gtk.Label(label=t("widgets/control_panel.py:681:36")); lbl_venv.add_css_class("control-section-title"); lbl_venv.set_xalign(0); self.append(lbl_venv)
  ```
- `widgets/control_panel.py:683:44` — widgets/control_panel/panel.py:661
  ```
  btn_venv_create.set_tooltip_text(t("widgets/control_panel.py:683:44"))
  ```
- `widgets/control_panel.py:684:45` — widgets/control_panel/panel.py:663
  ```
  btn_venv_install.set_tooltip_text(t("widgets/control_panel.py:684:45"))
  ```
- `widgets/control_panel.py:685:41` — widgets/control_panel/panel.py:665
  ```
  btn_venv_del.set_tooltip_text(t("widgets/control_panel.py:685:41"))
  ```
- `widgets/control_panel.py:691:37` — widgets/control_panel/panel.py:690
  ```
  lbl_tools = Gtk.Label(label=t("widgets/control_panel.py:691:37")); lbl_tools.add_css_class("control-section-title"); lbl_tools.set_xalign(0); self.append(lbl_tools)
  ```
- `widgets/control_panel.py:703:38` — widgets/control_panel/panel.py:696
  ```
  btn_process.set_tooltip_text(t("widgets/control_panel.py:703:38"))
  ```
- `widgets/control_panel.py:728:34` — widgets/control_panel/panel.py:717
  ```
  btn_sys.set_tooltip_text(t("widgets/control_panel.py:728:34"))
  ```
- `widgets/control_panel.py:783:35` — widgets/control_panel/panel.py:731
  ```
  lbl_ext = Gtk.Label(label=t("widgets/control_panel.py:783:35")); lbl_ext.add_css_class("control-section-title"); lbl_ext.set_xalign(0); self.append(lbl_ext)
  ```
- `widgets/control_panel.py:787:41` — widgets/control_panel/panel.py:735
  ```
  btn_antimicrox.set_tooltip_text(t("widgets/control_panel.py:787:41"))
  ```
- `widgets/control_panel.py:793:47` — widgets/control_panel/panel.py:741
  ```
  btn_antimicrox_close.set_tooltip_text(t("widgets/control_panel.py:793:47"))
  ```
- `widgets/control_panel.py:799:41` — widgets/control_panel/panel.py:747
  ```
  btn_pip_folder.set_tooltip_text(t("widgets/control_panel.py:799:41"))
  ```
- `widgets/control_panel.py:804:32` — widgets/control_panel/panel.py:752
  ```
  lbl4 = Gtk.Label(label=t("widgets/control_panel.py:804:32")); lbl4.add_css_class("control-section-title"); lbl4.set_xalign(0); self.append(lbl4)
  ```
- `widgets/control_panel.py:814:36` — widgets/control_panel/panel.py:762
  ```
  entry.set_tooltip_text(t("widgets/control_panel.py:814:36"))
  ```
- `widgets/control_panel.py:817:37` — widgets/control_panel/panel.py:764
  ```
  btn = glyph_button(label); btn.set_tooltip_text(tf("widgets/control_panel.py:817:37", label)); btn.add_css_class("ctrl-btn-warn" if sudo else "ctrl-btn")
  ```
- `widgets/control_panel.py:819:39` — widgets/control_panel/panel.py:767
  ```
  btn_edit.set_tooltip_text(t("widgets/control_panel.py:819:39"))
  ```
- `widgets/control_panel.py:832:39` — widgets/control_panel/panel.py:780
  ```
  autorun_lbl = Gtk.Label(label=t("widgets/control_panel.py:832:39")); autorun_lbl.set_xalign(0)
  ```
- `widgets/control_panel.py:837:36` — widgets/control_panel/panel.py:785
  ```
  lbl_arch = Gtk.Label(label=t("widgets/control_panel.py:837:36")); lbl_arch.add_css_class("control-section-title"); lbl_arch.set_xalign(0); self.append(lbl_arch)
  ```
- `widgets/control_panel.py:839:41` — widgets/control_panel/panel.py:788
  ```
  btn_compress.set_tooltip_text(t("widgets/control_panel.py:839:41"))
  ```
- `widgets/control_panel.py:840:43` — widgets/control_panel/panel.py:790
  ```
  btn_decompress.set_tooltip_text(t("widgets/control_panel.py:840:43"))
  ```
- `terms_of_use_dialog.py:0:0` — widgets/control_panel/panel.py:793
  ```
  btn_terms.set_tooltip_text(t("terms_of_use_dialog.py:0:0"))
  ```
- `widgets/control_panel.py:844:34` — widgets/control_panel/panel.py:799
  ```
  lbl_ai = Gtk.Label(label=t("widgets/control_panel.py:844:34")); lbl_ai.add_css_class("control-section-title"); lbl_ai.set_xalign(0); self.append(lbl_ai)
  ```
- `widgets/control_panel.py:847:42` — widgets/control_panel/panel.py:802
  ```
  self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:847:42"))
  ```
- `widgets/control_panel.py:848:50` — widgets/control_panel/panel.py:803
  ```
  self.llama_status_text = Gtk.Label(label=t("widgets/control_panel.py:848:50"), css_classes=["dim-label"])
  ```
- `widgets/control_panel.py:853:49` — widgets/control_panel/panel.py:808
  ```
  self.btn_setup_llama = Gtk.Button(icon_name="applications-system-symbolic", tooltip_text=t("widgets/control_panel.py:853:49"))
  ```
- `widgets/control_panel.py:857:48` — widgets/control_panel/panel.py:812
  ```
  self.btn_stop_llama = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/control_panel.py:857:48"))
  ```
- `widgets/control_panel.py:865:35` — widgets/control_panel/panel.py:820
  ```
  lbl_stt = Gtk.Label(label=t("widgets/control_panel.py:865:35")); lbl_stt.add_css_class("control-section-title"); lbl_stt.set_xalign(0); self.append(lbl_stt)
  ```
- `widgets/control_panel.py:868:44` — widgets/control_panel/panel.py:823
  ```
  self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:868:44"))
  ```
- `widgets/control_panel.py:869:52` — widgets/control_panel/panel.py:824
  ```
  self.whisper_status_text = Gtk.Label(label=t("widgets/control_panel.py:869:52"), css_classes=["dim-label"])
  ```
- `widgets/control_panel.py:874:51` — widgets/control_panel/panel.py:829
  ```
  self.btn_setup_whisper = Gtk.Button(icon_name="applications-system-symbolic", tooltip_text=t("widgets/control_panel.py:874:51"))
  ```
- `widgets/control_panel.py:878:50` — widgets/control_panel/panel.py:833
  ```
  self.btn_stop_whisper = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/control_panel.py:878:50"))
  ```
- `widgets/control_panel.py:886:35` — widgets/control_panel/panel.py:841
  ```
  lbl_tts = Gtk.Label(label=t("widgets/control_panel.py:886:35")); lbl_tts.add_css_class("control-section-title"); lbl_tts.set_xalign(0); self.append(lbl_tts)
  ```
- `widgets/control_panel.py:889:45` — widgets/control_panel/panel.py:844
  ```
  self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:889:45"))
  ```
- `widgets/control_panel.py:890:53` — widgets/control_panel/panel.py:845
  ```
  self.crispasr_status_text = Gtk.Label(label=t("widgets/control_panel.py:890:53"), css_classes=["dim-label"])
  ```
- `widgets/control_panel.py:895:52` — widgets/control_panel/panel.py:850
  ```
  self.btn_setup_crispasr = Gtk.Button(icon_name="applications-system-symbolic", tooltip_text=t("widgets/control_panel.py:895:52"))
  ```
- `widgets/control_panel.py:899:51` — widgets/control_panel/panel.py:854
  ```
  self.btn_stop_crispasr = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/control_panel.py:899:51"))
  ```
- `widgets/control_panel.py:907:41` — widgets/control_panel/panel.py:863
  ```
  btn_stop_all.set_tooltip_text(t("widgets/control_panel.py:907:41"))
  ```
- `widgets/control_panel.py:957:37` — widgets/control_panel/panel.py:911
  ```
  btn_stop.set_tooltip_text(t("widgets/control_panel.py:957:37"))
  ```

## widgets/control_panel/plugins.py (18 clé(s))

- `widgets/control_panel.py:5899:19` — widgets/control_panel/plugins.py:36
  ```
  dlg = Gtk.Dialog(title=t("widgets/control_panel.py:5899:19"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:keys:filter_python_files` — widgets/control_panel/plugins.py:85
  ```
  py_filter = Gtk.FileFilter(); py_filter.set_name(t("widgets/control_panel.py:keys:filter_python_files")); py_filter.add_pattern("*.py")
  ```
- `widgets/control_panel/plugins.py:200:34` — widgets/control_panel/plugins.py:199
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:200:34", label))
  ```
- `widgets/control_panel/plugins.py:285:34` — widgets/control_panel/plugins.py:284
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:285:34", src.name, e))
  ```
- `widgets/control_panel/plugins.py:288:30` — widgets/control_panel/plugins.py:287
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:288:30", label))
  ```
- `widgets/control_panel/plugins.py:315:30` — widgets/control_panel/plugins.py:314
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:315:30", len(new_names), label))
  ```
- `widgets/control_panel/plugins.py:318:30` — widgets/control_panel/plugins.py:317
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:318:30", len(removed_names)))
  ```
- `widgets/control_panel/plugins.py:320:30` — widgets/control_panel/plugins.py:319
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:320:30", len(current_names)))
  ```
- `widgets/control_panel.py:5989:35` — widgets/control_panel/plugins.py:353
  ```
  btn.set_tooltip_text(tf("widgets/control_panel.py:5989:35", error))
  ```
- `widgets/control_panel.py:5992:35` — widgets/control_panel/plugins.py:356
  ```
  btn.set_tooltip_text(tf("widgets/control_panel.py:5992:35", display_name, path.name))
  ```
- `widgets/control_panel.py:5998:35` — widgets/control_panel/plugins.py:362
  ```
  btn_del.set_tooltip_text(tf("widgets/control_panel.py:5998:35", path.name))
  ```
- `widgets/control_panel/plugins.py:371:30` — widgets/control_panel/plugins.py:370
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:371:30", error))
  ```
- `widgets/control_panel/plugins.py:386:38` — widgets/control_panel/plugins.py:385
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:386:38", e))
  ```
- `widgets/control_panel/plugins.py:390:30` — widgets/control_panel/plugins.py:389
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:390:30", display_name, e))
  ```
- `widgets/control_panel/plugins.py:396:30` — widgets/control_panel/plugins.py:395
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:396:30", e))
  ```
- `widgets/control_panel.py:keys:confirm_uninstall_plugin` — widgets/control_panel/plugins.py:399
  ```
  dlg.set_message(t("widgets/control_panel.py:keys:confirm_uninstall_plugin"))
  ```
- `widgets/control_panel/plugins.py:420:30` — widgets/control_panel/plugins.py:419
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:420:30", e))
  ```
- `widgets/control_panel/plugins.py:422:26` — widgets/control_panel/plugins.py:421
  ```
  self.show_toast(tf("widgets/control_panel/plugins.py:422:26", path.stem))
  ```

## widgets/control_panel/postgres.py (4 clé(s))

- `widgets/control_panel.py:3551:30` — widgets/control_panel/postgres.py:258
  ```
  Gtk.FileDialog(title=t("widgets/control_panel.py:3551:30")).select_folder(
  ```
- `widgets/control_panel.py:3590:30` — widgets/control_panel/postgres.py:297
  ```
  Gtk.FileDialog(title=t("widgets/control_panel.py:3590:30")).open(self.get_root(), None, self._on_pg_restore_selected)
  ```

## widgets/control_panel/search.py (1 clé(s))

- `widgets/control_panel.py:150:48` — widgets/control_panel/search.py:26
  ```
  self.search_entry.set_placeholder_text(t("widgets/control_panel.py:150:48"))
  ```

## widgets/control_panel/servers.py (37 clé(s))

- `widgets/control_panel.py:1541:69` — widgets/control_panel/servers.py:45
  ```
  session.dev_port = free_port; self.dev_port_label.set_text(tf("widgets/control_panel.py:1541:69", free_port))
  ```
- `widgets/control_panel.py:1560:48` — widgets/control_panel/servers.py:64
  ```
  self.gunicorn_port_label.set_text(tf("widgets/control_panel.py:1560:48", free_port))
  ```
- `widgets/control_panel.py:1562:48` — widgets/control_panel/servers.py:66
  ```
  self.gunicorn_port_label.set_text(tf("widgets/control_panel.py:1562:48", bind_addr))
  ```
- `widgets/control_panel/servers.py:149:56` — widgets/control_panel/servers.py:149
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/servers.py:149:56", scheme, addr)))
  ```
- `widgets/control_panel.py:django:tor_not_installed` — widgets/control_panel/servers.py:163
  ```
  self.show_toast(t("widgets/control_panel.py:django:tor_not_installed"))
  ```
- `widgets/control_panel.py:django:relay_starting_log` — widgets/control_panel/servers.py:166
  ```
  self.terminal._log(t("widgets/control_panel.py:django:relay_starting_log"))
  ```
- `widgets/control_panel.py:django:tor_not_installed` — widgets/control_panel/servers.py:179
  ```
  self.show_toast(t("widgets/control_panel.py:django:tor_not_installed"))
  ```
- `widgets/control_panel.py:django:relay_stopping_log` — widgets/control_panel/servers.py:182
  ```
  self.terminal._log(t("widgets/control_panel.py:django:relay_stopping_log"))
  ```
- `widgets/control_panel/servers.py:229:35` — widgets/control_panel/servers.py:229
  ```
  if busy: self.show_toast(tf("widgets/control_panel/servers.py:229:35", len(busy)))
  ```
- `widgets/control_panel.py:1618:35` — widgets/control_panel/servers.py:232
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1618:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
  ```
- `widgets/control_panel.py:1620:103` — widgets/control_panel/servers.py:235
  ```
  content = dialog.get_content_area(); set_margins(content, 12); content.append(Gtk.Label(label=t("widgets/control_panel.py:1620:103"), margin_bottom=6))
  ```
- `widgets/control_panel.py:1621:57` — widgets/control_panel/servers.py:236
  ```
  entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/control_panel.py:1621:57")); content.append(entry)
  ```
- `widgets/control_panel.py:1623:78` — widgets/control_panel/servers.py:238
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_kill = Gtk.Button(icon_name="process-stop-symbolic", tooltip_text=t("widgets/control_panel.py:1623:78")); btn_kill.add_css_class("destru
  ```
- `widgets/control_panel.py:1623:39` — widgets/control_panel/servers.py:239
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1623:39"))
  ```
- `widgets/control_panel.py:1643:35` — widgets/control_panel/servers.py:260
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1643:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
  ```
- `widgets/control_panel.py:1646:40` — widgets/control_panel/servers.py:264
  ```
  content.append(Gtk.Label(label=t("widgets/control_panel.py:1646:40"), xalign=0, margin_bottom=6))
  ```
- `widgets/control_panel.py:1647:57` — widgets/control_panel/servers.py:265
  ```
  entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/control_panel.py:1647:57")); content.append(entry)
  ```
- `widgets/control_panel.py:1649:79` — widgets/control_panel/servers.py:267
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_open = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t("widgets/control_panel.py:1649:79")); btn_open.add_css_class("suggest
  ```
- `widgets/control_panel.py:1649:39` — widgets/control_panel/servers.py:268
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1649:39"))
  ```
- `widgets/control_panel/servers.py:277:100` — widgets/control_panel/servers.py:277
  ```
  self.terminal._log(f"✅ Port {port}/tcp ouvert avec succès."); self.show_toast(tf("widgets/control_panel/servers.py:277:100", port))
  ```
- `widgets/control_panel.py:urls:none_active` — widgets/control_panel/servers.py:318
  ```
  self.show_toast(t("widgets/control_panel.py:urls:none_active"))
  ```
- `widgets/control_panel.py:1688:35` — widgets/control_panel/servers.py:321
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1688:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:1688:35` — widgets/control_panel/servers.py:322
  ```
  enable_window_controls(dialog, t("widgets/control_panel.py:1688:35"))
  ```
- `widgets/control_panel.py:1695:40` — widgets/control_panel/servers.py:342
  ```
  content.append(Gtk.Label(label=t("widgets/control_panel.py:1695:40"), xalign=0, css_classes=["heading"], margin_bottom=8))
  ```
- `widgets/control_panel.py:1702:36` — widgets/control_panel/servers.py:354
  ```
  btn_copy.set_tooltip_text(t("widgets/control_panel.py:1702:36"))
  ```
- `widgets/control_panel.py:urls:export_one_tip` — widgets/control_panel/servers.py:359
  ```
  btn_export.set_tooltip_text(t("widgets/control_panel.py:urls:export_one_tip"))
  ```
- `widgets/control_panel.py:urls:copy_all_tip` — widgets/control_panel/servers.py:366
  ```
  btn_copy_all.set_tooltip_text(t("widgets/control_panel.py:urls:copy_all_tip"))
  ```
- `widgets/control_panel.py:urls:export_txt_tip` — widgets/control_panel/servers.py:369
  ```
  btn_export_txt.set_tooltip_text(t("widgets/control_panel.py:urls:export_txt_tip"))
  ```
- `widgets/control_panel.py:urls:copied_all` — widgets/control_panel/servers.py:380
  ```
  self.show_toast(t("widgets/control_panel.py:urls:copied_all"))
  ```
- `widgets/control_panel.py:urls:export_title` — widgets/control_panel/servers.py:383
  ```
  d = Gtk.FileDialog(title=t("widgets/control_panel.py:urls:export_title"))
  ```
- `widgets/control_panel.py:urls:exported_log` — widgets/control_panel/servers.py:394
  ```
  self.terminal._log(tf("widgets/control_panel.py:urls:exported_log", out_path))
  ```
- `widgets/control_panel.py:urls:exported_toast` — widgets/control_panel/servers.py:395
  ```
  self.show_toast(tf("widgets/control_panel.py:urls:exported_toast", out_path))
  ```
- `widgets/control_panel.py:urls:export_write_fail_log` — widgets/control_panel/servers.py:397
  ```
  self.terminal._log(tf("widgets/control_panel.py:urls:export_write_fail_log", e))
  ```
- `widgets/control_panel.py:urls:export_write_fail_toast` — widgets/control_panel/servers.py:398
  ```
  self.show_toast(t("widgets/control_panel.py:urls:export_write_fail_toast"))
  ```
- `widgets/control_panel.py:urls:export_error_log` — widgets/control_panel/servers.py:400
  ```
  self.terminal._log(tf("widgets/control_panel.py:urls:export_error_log", type(ex).__name__, ex))
  ```
- `widgets/control_panel.py:urls:copied_one` — widgets/control_panel/servers.py:405
  ```
  self.show_toast(t("widgets/control_panel.py:urls:copied_one"))
  ```
- `widgets/control_panel/servers.py:416:30` — widgets/control_panel/servers.py:416
  ```
  self.show_toast(tf("widgets/control_panel/servers.py:416:30", e))
  ```

## widgets/control_panel/system_dns_hosts.py (27 clé(s))

- `widgets/control_panel.py:2534:36` — widgets/control_panel/system_dns_hosts.py:30
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:2534:36"), xalign=0, css_classes=["heading"]))
  ```
- `widgets/control_panel.py:2537:51` — widgets/control_panel/system_dns_hosts.py:33
  ```
  self.lbl_dnsmasq_status = Gtk.Label(label=t("widgets/control_panel.py:2537:51"), xalign=0, css_classes=["dim-label"])
  ```
- `widgets/control_panel.py:2541:38` — widgets/control_panel/system_dns_hosts.py:38
  ```
  btn_start.set_tooltip_text(t("widgets/control_panel.py:2541:38"))
  ```
- `widgets/control_panel.py:2544:37` — widgets/control_panel/system_dns_hosts.py:42
  ```
  btn_stop.set_tooltip_text(t("widgets/control_panel.py:2544:37"))
  ```
- `widgets/control_panel.py:2547:40` — widgets/control_panel/system_dns_hosts.py:46
  ```
  btn_restart.set_tooltip_text(t("widgets/control_panel.py:2547:40"))
  ```
- `widgets/control_panel.py:2558:36` — widgets/control_panel/system_dns_hosts.py:57
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:2558:36"), xalign=0, css_classes=["heading"]))
  ```
- `widgets/control_panel.py:2562:44` — widgets/control_panel/system_dns_hosts.py:61
  ```
  grid_client.attach(Gtk.Label(label=t("widgets/control_panel.py:2562:44"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2571:44` — widgets/control_panel/system_dns_hosts.py:70
  ```
  grid_client.attach(Gtk.Label(label=t("widgets/control_panel.py:2571:44"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2576:38` — widgets/control_panel/system_dns_hosts.py:76
  ```
  btn_apply.set_tooltip_text(t("widgets/control_panel.py:2576:38"))
  ```
- `widgets/control_panel.py:2578:40` — widgets/control_panel/system_dns_hosts.py:79
  ```
  btn_restore.set_tooltip_text(t("widgets/control_panel.py:2578:40"))
  ```
- `widgets/control_panel.py:2587:36` — widgets/control_panel/system_dns_hosts.py:88
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:2587:36"), xalign=0, css_classes=["heading"]))
  ```
- `widgets/control_panel.py:2595:42` — widgets/control_panel/system_dns_hosts.py:96
  ```
  form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2595:42"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/control_panel.py:2598:50` — widgets/control_panel/system_dns_hosts.py:99
  ```
  self.entry_upstream_dns.set_tooltip_text(t("widgets/control_panel.py:2598:50"))
  ```
- `widgets/control_panel.py:2604:42` — widgets/control_panel/system_dns_hosts.py:105
  ```
  form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2604:42"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/control_panel.py:2606:52` — widgets/control_panel/system_dns_hosts.py:107
  ```
  self.entry_local_addr.set_placeholder_text(t("widgets/control_panel.py:2606:52"))
  ```
- `widgets/control_panel.py:2607:48` — widgets/control_panel/system_dns_hosts.py:108
  ```
  self.entry_local_addr.set_tooltip_text(t("widgets/control_panel.py:2607:48"))
  ```
- `widgets/control_panel.py:2613:42` — widgets/control_panel/system_dns_hosts.py:114
  ```
  form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2613:42"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/control_panel.py:2615:49` — widgets/control_panel/system_dns_hosts.py:116
  ```
  self.entry_blocked.set_placeholder_text(t("widgets/control_panel.py:2615:49"))
  ```
- `widgets/control_panel.py:2616:45` — widgets/control_panel/system_dns_hosts.py:117
  ```
  self.entry_blocked.set_tooltip_text(t("widgets/control_panel.py:2616:45"))
  ```
- `widgets/control_panel.py:2622:42` — widgets/control_panel/system_dns_hosts.py:123
  ```
  form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2622:42"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/control_panel.py:2624:39` — widgets/control_panel/system_dns_hosts.py:125
  ```
  self.entry_interface.set_text(t("widgets/control_panel.py:2624:39"))
  ```
- `widgets/control_panel.py:2632:44` — widgets/control_panel/system_dns_hosts.py:134
  ```
  btn_save_config.set_tooltip_text(t("widgets/control_panel.py:2632:44"))
  ```
- `widgets/control_panel/system_dns_hosts.py:363:60` — widgets/control_panel/system_dns_hosts.py:363
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_dns_hosts.py:363:60", action)))
  ```
- `widgets/control_panel/system_dns_hosts.py:367:60` — widgets/control_panel/system_dns_hosts.py:367
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_dns_hosts.py:367:60", action)))
  ```
- `widgets/control_panel.py:2665:50` — widgets/control_panel/system_dns_hosts.py:378
  ```
  self.lbl_dnsmasq_status.set_text(t("widgets/control_panel.py:2665:50"))
  ```
- `widgets/control_panel.py:2668:50` — widgets/control_panel/system_dns_hosts.py:381
  ```
  self.lbl_dnsmasq_status.set_text(t("widgets/control_panel.py:2668:50"))
  ```
- `widgets/control_panel.py:2845:57` — widgets/control_panel/system_dns_hosts.py:462
  ```
  self.txt_current_dns.get_buffer().set_text(tf("widgets/control_panel.py:2845:57", e))
  ```

## widgets/control_panel/system_network.py (40 clé(s))

- `widgets/control_panel.py:1952:35` — widgets/control_panel/system_network.py:27
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1952:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:1967:75` — widgets/control_panel/system_network.py:42
  ```
  notebook.append_page(self._build_firewall_page(), tab_label_box("security-high-symbolic", t("widgets/control_panel.py:1967:75")))
  ```
- `widgets/control_panel.py:1968:88` — widgets/control_panel/system_network.py:43
  ```
  notebook.append_page(_wrap_scroll(self._build_network_page()), tab_label_box("network-wired-symbolic", t("widgets/control_panel.py:1968:88")))
  ```
- `widgets/control_panel.py:1969:74` — widgets/control_panel/system_network.py:44
  ```
  notebook.append_page(self._build_systemd_page(), tab_label_box("applications-system-symbolic", t("widgets/control_panel.py:1969:74")))
  ```
- `widgets/control_panel.py:1973:70` — widgets/control_panel/system_network.py:47
  ```
  notebook.append_page(self._build_dns_page(), tab_label_box("network-server-symbolic", t("widgets/control_panel.py:1973:70")))
  ```
- `widgets/control_panel.py:1974:84` — widgets/control_panel/system_network.py:49
  ```
  notebook.append_page(_wrap_scroll(self._build_tor_page()), tab_label_box("network-vpn-symbolic", t("widgets/control_panel.py:1974:84")))
  ```
- `widgets/control_panel.py:1975:70` — widgets/control_panel/system_network.py:50
  ```
  notebook.append_page(self._build_dnf_page(), tab_label_box("system-software-install-symbolic", t("widgets/control_panel.py:1975:70")))
  ```
- `widgets/control_panel.py:1976:70` — widgets/control_panel/system_network.py:51
  ```
  notebook.append_page(self._build_pip_page(), tab_label_box("python3-symbolic", t("widgets/control_panel.py:1976:70")))
  ```
- `widgets/control_panel.py:1987:47` — widgets/control_panel/system_network.py:64
  ```
  self.lbl_ufw_status = Gtk.Label(label=t("widgets/control_panel.py:1987:47"), css_classes=["heading"])
  ```
- `widgets/control_panel.py:1988:43` — widgets/control_panel/system_network.py:66
  ```
  btn_refresh_fw.set_tooltip_text(t("widgets/control_panel.py:1988:43"))
  ```
- `widgets/control_panel.py:1994:39` — widgets/control_panel/system_network.py:73
  ```
  btn_enable.set_tooltip_text(t("widgets/control_panel.py:1994:39"))
  ```
- `widgets/control_panel.py:1996:40` — widgets/control_panel/system_network.py:76
  ```
  btn_disable.set_tooltip_text(t("widgets/control_panel.py:1996:40"))
  ```
- `widgets/control_panel.py:2003:41` — widgets/control_panel/system_network.py:83
  ```
  entry_port.set_placeholder_text(t("widgets/control_panel.py:2003:41"))
  ```
- `widgets/control_panel.py:2010:38` — widgets/control_panel/system_network.py:91
  ```
  btn_allow.set_tooltip_text(t("widgets/control_panel.py:2010:38"))
  ```
- `widgets/control_panel.py:2012:37` — widgets/control_panel/system_network.py:94
  ```
  btn_deny.set_tooltip_text(t("widgets/control_panel.py:2012:37"))
  ```
- `widgets/control_panel.py:2020:39` — widgets/control_panel/system_network.py:103
  ```
  btn_reload.set_tooltip_text(t("widgets/control_panel.py:2020:39"))
  ```
- `widgets/control_panel.py:2051:72` — widgets/control_panel/system_network.py:134
  ```
  GLib.idle_add(lambda: self.lbl_ufw_status.set_text(t("widgets/control_panel.py:2051:72")))
  ```
- `widgets/control_panel.py:2054:72` — widgets/control_panel/system_network.py:137
  ```
  GLib.idle_add(lambda: self.lbl_ufw_status.set_text(t("widgets/control_panel.py:2054:72")))
  ```
- `widgets/control_panel.py:2061:80` — widgets/control_panel/system_network.py:143
  ```
  GLib.idle_add(lambda: self.txt_fw_rules.get_buffer().set_text(tf("widgets/control_panel.py:2061:80", e)))
  ```
- `widgets/control_panel/system_network.py:167:56` — widgets/control_panel/system_network.py:167
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:167:56", cmd)))
  ```
- `widgets/control_panel.py:2109:46` — widgets/control_panel/system_network.py:192
  ```
  self.lbl_interface = Gtk.Label(label=t("widgets/control_panel.py:2109:46"), xalign=0, css_classes=["heading"])
  ```
- `widgets/control_panel.py:2110:47` — widgets/control_panel/system_network.py:193
  ```
  self.lbl_current_ip = Gtk.Label(label=t("widgets/control_panel.py:2110:47"), xalign=0)
  ```
- `widgets/control_panel.py:2118:37` — widgets/control_panel/system_network.py:201
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2118:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2125:37` — widgets/control_panel/system_network.py:208
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2125:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2130:37` — widgets/control_panel/system_network.py:213
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2130:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2136:37` — widgets/control_panel/system_network.py:219
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2136:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2141:37` — widgets/control_panel/system_network.py:224
  ```
  grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2141:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2148:39` — widgets/control_panel/system_network.py:232
  ```
  btn_detect.set_tooltip_text(t("widgets/control_panel.py:2148:39"))
  ```
- `widgets/control_panel.py:2150:38` — widgets/control_panel/system_network.py:235
  ```
  btn_apply.set_tooltip_text(t("widgets/control_panel.py:2150:38"))
  ```
- `widgets/control_panel.py:2251:52` — widgets/control_panel/system_network.py:336
  ```
  self.entry_svc_search.set_placeholder_text(t("widgets/control_panel.py:2251:52"))
  ```
- `widgets/control_panel.py:2254:44` — widgets/control_panel/system_network.py:340
  ```
  btn_refresh_svc.set_tooltip_text(t("widgets/control_panel.py:2254:44"))
  ```
- `widgets/control_panel.py:2312:43` — widgets/control_panel/system_network.py:397
  ```
  self.lbl_state = Gtk.Label(label=tf("widgets/control_panel.py:2312:43", state), xalign=0, css_classes=["dim-label"])
  ```
- `widgets/control_panel.py:2318:71` — widgets/control_panel/system_network.py:402
  ```
  btn_start = Gtk.Button(icon_name="media-playback-start-symbolic"); btn_start.set_tooltip_text(t("widgets/control_panel.py:2318:71"))
  ```
- `widgets/control_panel.py:2320:69` — widgets/control_panel/system_network.py:404
  ```
  btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic"); btn_stop.set_tooltip_text(t("widgets/control_panel.py:2320:69"))
  ```
- `widgets/control_panel.py:2323:35` — widgets/control_panel/system_network.py:407
  ```
  btn_auto.set_tooltip_text(t("widgets/control_panel.py:2323:35"))
  ```
- `widgets/control_panel.py:2365:58` — widgets/control_panel/system_network.py:448
  ```
  GLib.idle_add(lambda: label_widget.set_text(tf("widgets/control_panel.py:2365:58", 'activé' if enable else 'désactivé')))
  ```
- `widgets/control_panel/system_network.py:449:52` — widgets/control_panel/system_network.py:449
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:449:52", service_name, 'activé' if enable else 'désactivé')))
  ```
- `widgets/control_panel/system_network.py:465:60` — widgets/control_panel/system_network.py:465
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:465:60", service_name, action)))
  ```

## widgets/control_panel/system_packages.py (29 clé(s))

- `widgets/control_panel.py:2934:89` — widgets/control_panel/system_packages.py:25
  ```
  self.entry_dnf_search = Gtk.Entry(); self.entry_dnf_search.set_placeholder_text(t("widgets/control_panel.py:2934:89")); self.entry_dnf_search.set_hexpand(True)
  ```
- `widgets/control_panel.py:2936:39` — widgets/control_panel/system_packages.py:28
  ```
  btn_search.set_tooltip_text(t("widgets/control_panel.py:2936:39"))
  ```
- `widgets/control_panel.py:2948:36` — widgets/control_panel/system_packages.py:48
  ```
  box.append(Gtk.Label(label=t("widgets/control_panel.py:2948:36"), xalign=0, css_classes=["heading"]))
  ```
- `widgets/control_panel.py:2952:42` — widgets/control_panel/system_packages.py:52
  ```
  grid_path.attach(Gtk.Label(label=t("widgets/control_panel.py:2952:42"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/control_panel.py:2955:38` — widgets/control_panel/system_packages.py:55
  ```
  self.entry_repo_dir.set_text(t("widgets/control_panel.py:2955:38"))
  ```
- `widgets/control_panel.py:2959:44` — widgets/control_panel/system_packages.py:60
  ```
  btn_browse_repo.set_tooltip_text(t("widgets/control_panel.py:2959:44"))
  ```
- `widgets/control_panel.py:2964:36` — widgets/control_panel/system_packages.py:65
  ```
  info_lbl = Gtk.Label(label=t("widgets/control_panel.py:2964:36"), css_classes=["dim-label"], xalign=0, wrap=True)
  ```
- `widgets/control_panel.py:2972:43` — widgets/control_panel/system_packages.py:74
  ```
  btn_list_repos.set_tooltip_text(t("widgets/control_panel.py:2972:43"))
  ```
- `widgets/control_panel.py:3000:84` — widgets/control_panel/system_packages.py:101
  ```
  GLib.idle_add(lambda: self.txt_repo_log.get_buffer().set_text(tf("widgets/control_panel.py:3000:84", repo_dir) + "\n".join(files)))
  ```
- `widgets/control_panel.py:3010:38` — widgets/control_panel/system_packages.py:113
  ```
  self.lbl_dnf_status.set_text(t("widgets/control_panel.py:3010:38"))
  ```
- `widgets/control_panel/system_packages.py:184:72` — widgets/control_panel/system_packages.py:184
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:184:72", dest)))
  ```
- `widgets/control_panel/system_packages.py:197:60` — widgets/control_panel/system_packages.py:197
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:197:60", action)))
  ```
- `widgets/control_panel.py:3108:40` — widgets/control_panel/system_packages.py:211
  ```
  env_box.append(Gtk.Label(label=t("widgets/control_panel.py:3108:40"), xalign=0))
  ```
- `widgets/control_panel.py:3116:36` — widgets/control_panel/system_packages.py:220
  ```
  btn_ref.set_tooltip_text(t("widgets/control_panel.py:3116:36"))
  ```
- `widgets/control_panel.py:3122:41` — widgets/control_panel/system_packages.py:228
  ```
  dest_box.append(Gtk.Label(label=t("widgets/control_panel.py:3122:41"), xalign=0))
  ```
- `widgets/control_panel.py:3131:83` — widgets/control_panel/system_packages.py:237
  ```
  self.entry_pip_pkg = Gtk.Entry(); self.entry_pip_pkg.set_placeholder_text(t("widgets/control_panel.py:3131:83")); self.entry_pip_pkg.set_hexpand(True)
  ```
- `widgets/control_panel.py:3133:37` — widgets/control_panel/system_packages.py:240
  ```
  btn_inst.set_tooltip_text(t("widgets/control_panel.py:3133:37"))
  ```
- `widgets/control_panel.py:3134:35` — widgets/control_panel/system_packages.py:242
  ```
  btn_dl.set_tooltip_text(t("widgets/control_panel.py:3134:35"))
  ```
- `widgets/control_panel.py:3135:39` — widgets/control_panel/system_packages.py:244
  ```
  btn_uninst.set_tooltip_text(t("widgets/control_panel.py:3135:39"))
  ```
- `widgets/control_panel.py:3172:51` — widgets/control_panel/system_packages.py:279
  ```
  btn_up.set_tooltip_text(t("widgets/control_panel.py:3172:51"))
  ```
- `widgets/control_panel/system_packages.py:341:60` — widgets/control_panel/system_packages.py:341
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:341:60", proc.stderr[:100])))
  ```
- `widgets/control_panel/system_packages.py:365:34` — widgets/control_panel/system_packages.py:365
  ```
  self.show_toast(tf("widgets/control_panel/system_packages.py:365:34", gfile.get_path()))
  ```
- `widgets/control_panel/system_packages.py:406:81` — widgets/control_panel/system_packages.py:406
  ```
  if proc.returncode == 0: GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:406:81", label)))
  ```
- `widgets/control_panel/system_packages.py:407:62` — widgets/control_panel/system_packages.py:407
  ```
  else: GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:407:62", label)))
  ```

## widgets/control_panel/system_tor.py (23 clé(s))

- `widgets/control_panel.py:2865:47` — widgets/control_panel/system_tor.py:34
  ```
  self.lbl_tor_status = Gtk.Label(label=t("widgets/control_panel.py:2865:47"), css_classes=["heading"])
  ```
- `widgets/control_panel.py:2866:43` — widgets/control_panel/system_tor.py:35
  ```
  self.lbl_tor_ip = Gtk.Label(label=t("widgets/control_panel.py:2866:43"), css_classes=["dim-label"])
  ```
- `widgets/control_panel.py:2939:1` — widgets/control_panel/system_tor.py:39
  ```
  label=t("widgets/control_panel.py:2939:1"),
  ```
- `widgets/control_panel.py:2871:40` — widgets/control_panel/system_tor.py:44
  ```
  btn_install.set_tooltip_text(t("widgets/control_panel.py:2871:40"))
  ```
- `widgets/control_panel.py:2872:42` — widgets/control_panel/system_tor.py:46
  ```
  btn_fix_perms.set_tooltip_text(t("widgets/control_panel.py:2872:42"))
  ```
- `widgets/control_panel.py:2947:1` — widgets/control_panel/system_tor.py:49
  ```
  btn_start.set_tooltip_text(t("widgets/control_panel.py:2947:1"))
  ```
- `widgets/control_panel.py:2950:1` — widgets/control_panel/system_tor.py:52
  ```
  btn_stop.set_tooltip_text(t("widgets/control_panel.py:2950:1"))
  ```
- `widgets/control_panel.py:2876:38` — widgets/control_panel/system_tor.py:55
  ```
  btn_check.set_tooltip_text(t("widgets/control_panel.py:2876:38"))
  ```
- `widgets/control_panel.py:2954:1` — widgets/control_panel/system_tor.py:57
  ```
  btn_hidden_service.set_tooltip_text(t("widgets/control_panel.py:2954:1"))
  ```
- `widgets/control_panel.py:tor:hs_start_tip` — widgets/control_panel/system_tor.py:70
  ```
  btn_hs_start.set_tooltip_text(t("widgets/control_panel.py:tor:hs_start_tip"))
  ```
- `widgets/control_panel.py:tor:hs_stop_tip` — widgets/control_panel/system_tor.py:73
  ```
  btn_hs_stop.set_tooltip_text(t("widgets/control_panel.py:tor:hs_stop_tip"))
  ```
- `widgets/control_panel.py:2957:1` — widgets/control_panel/system_tor.py:79
  ```
  btn_relay.set_tooltip_text(t("widgets/control_panel.py:2957:1"))
  ```
- `widgets/control_panel.py:tor:da_btn_tip` — widgets/control_panel/system_tor.py:83
  ```
  btn_da.set_tooltip_text(t("widgets/control_panel.py:tor:da_btn_tip"))
  ```
- `widgets/control_panel.py:tor:hs_no_project` — widgets/control_panel/system_tor.py:124
  ```
  self.show_toast(t("widgets/control_panel.py:tor:hs_no_project"))
  ```
- `widgets/control_panel.py:tor:hs_stopping` — widgets/control_panel/system_tor.py:129
  ```
  self.terminal._log(tf("widgets/control_panel.py:tor:hs_stopping", service_name))
  ```
- `widgets/control_panel.py:tor:hs_stopped` — widgets/control_panel/system_tor.py:136
  ```
  t("widgets/control_panel.py:tor:hs_stopped") if ok else t("widgets/control_panel.py:tor:hs_stop_failed")
  ```
- `widgets/control_panel.py:tor:hs_stop_failed` — widgets/control_panel/system_tor.py:136
  ```
  t("widgets/control_panel.py:tor:hs_stopped") if ok else t("widgets/control_panel.py:tor:hs_stop_failed")
  ```
- `widgets/control_panel.py:2905:46` — widgets/control_panel/system_tor.py:179
  ```
  self.lbl_tor_status.set_text(t("widgets/control_panel.py:2905:46")); self.lbl_tor_status.remove_css_class("dim-label")
  ```
- `widgets/control_panel.py:2907:46` — widgets/control_panel/system_tor.py:181
  ```
  self.lbl_tor_status.set_text(t("widgets/control_panel.py:2907:46")); self.lbl_tor_status.add_css_class("dim-label")
  ```
- `widgets/control_panel.py:2913:34` — widgets/control_panel/system_tor.py:192
  ```
  self.lbl_tor_ip.set_text(t("widgets/control_panel.py:2913:34"))
  ```

## widgets/control_panel/venv_antimicrox.py (20 clé(s))

- `widgets/control_panel.py:5547:149` — widgets/control_panel/venv_antimicrox.py:28
  ```
  if Gtk.MessageDialog(transient_for=self.get_root(), flags=0, message_type=Gtk.MessageType.WARNING, buttons=Gtk.ButtonsType.YES_NO, text=t("widgets/control_panel.py:5547:149"), secondary_text=f"{venv_n
  ```
- `widgets/control_panel/venv_antimicrox.py:50:37` — widgets/control_panel/venv_antimicrox.py:50
  ```
  return self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:50:37", venv_name))
  ```
- `widgets/control_panel.py:5570:35` — widgets/control_panel/venv_antimicrox.py:51
  ```
  dialog = Gtk.Dialog(title=t("widgets/control_panel.py:5570:35"), transient_for=self.get_root())
  ```
- `widgets/control_panel.py:5578:41` — widgets/control_panel/venv_antimicrox.py:59
  ```
  content.append(Gtk.Label(label=tf("widgets/control_panel.py:5578:41", venv_name), xalign=0, css_classes=["dim-label"]))
  ```
- `widgets/control_panel.py:5578:65` — widgets/control_panel/venv_antimicrox.py:60
  ```
  entry_pkg = Gtk.Entry(); entry_pkg.set_placeholder_text(t("widgets/control_panel.py:5578:65")); content.append(entry_pkg)
  ```
- `widgets/control_panel.py:5580:39` — widgets/control_panel/venv_antimicrox.py:63
  ```
  btn_cancel.set_tooltip_text(t("widgets/control_panel.py:5580:39"))
  ```
- `widgets/control_panel.py:5581:40` — widgets/control_panel/venv_antimicrox.py:65
  ```
  btn_install.set_tooltip_text(t("widgets/control_panel.py:5581:40"))
  ```
- `widgets/control_panel.py:antimicrox_dialog:no_profiles` — widgets/control_panel/venv_antimicrox.py:170
  ```
  self.show_toast(tf("widgets/control_panel.py:antimicrox_dialog:no_profiles", str(self.ANTIMICROX_PROFILE_DIR)))
  ```
- `widgets/control_panel.py:antimicrox_dialog:title` — widgets/control_panel/venv_antimicrox.py:175
  ```
  dialog.set_title(t("widgets/control_panel.py:antimicrox_dialog:title"))
  ```
- `widgets/control_panel.py:antimicrox_dialog:refresh` — widgets/control_panel/venv_antimicrox.py:214
  ```
  btn_refresh.set_tooltip_text(t("widgets/control_panel.py:antimicrox_dialog:refresh"))
  ```
- `widgets/control_panel.py:antimicrox_dialog:none_detected` — widgets/control_panel/venv_antimicrox.py:234
  ```
  label=t("widgets/control_panel.py:antimicrox_dialog:none_detected"),
  ```
- `widgets/control_panel.py:antimicrox_dialog:apply` — widgets/control_panel/venv_antimicrox.py:253
  ```
  btn_apply.set_tooltip_text(t("widgets/control_panel.py:antimicrox_dialog:apply"))
  ```
- `widgets/control_panel/venv_antimicrox.py:305:30` — widgets/control_panel/venv_antimicrox.py:305
  ```
  self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:305:30", label, Path(profile_path).name))
  ```
- `widgets/control_panel.py:5745:44` — widgets/control_panel/venv_antimicrox.py:352
  ```
  file_dialog = Gtk.FileDialog(title=t("widgets/control_panel.py:5745:44"))
  ```
- `widgets/control_panel/venv_antimicrox.py:371:30` — widgets/control_panel/venv_antimicrox.py:371
  ```
  self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:371:30", folder_path.name))
  ```
- `widgets/control_panel/venv_antimicrox.py:387:26` — widgets/control_panel/venv_antimicrox.py:387
  ```
  self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:387:26", len(packages)))
  ```
- `widgets/control_panel/venv_antimicrox.py:412:37` — widgets/control_panel/venv_antimicrox.py:412
  ```
  return self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:412:37", venv_name))
  ```
- `widgets/control_panel.py:5806:145` — widgets/control_panel/venv_antimicrox.py:413
  ```
  if Gtk.MessageDialog(transient_for=self.get_root(), flags=0, message_type=Gtk.MessageType.WARNING, buttons=Gtk.ButtonsType.YES_NO, text=t("widgets/control_panel.py:5806:145"), secondary_text=f"Êtes-vo
  ```
- `widgets/control_panel/venv_antimicrox.py:418:30` — widgets/control_panel/venv_antimicrox.py:418
  ```
  self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:418:30", venv_name))
  ```
- `widgets/control_panel/venv_antimicrox.py:430:37` — widgets/control_panel/venv_antimicrox.py:430
  ```
  return self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:430:37", venv_name))
  ```

## widgets/crypto_dialog.py (43 clé(s))

- `widgets/crypto_dialog.py:159:51` — widgets/crypto_dialog.py:161
  ```
  tab_label_box("fingerprint2-symbolic", t("widgets/crypto_dialog.py:159:51")))
  ```
- `widgets/crypto_dialog.py:161:51` — widgets/crypto_dialog.py:163
  ```
  tab_label_box("channel-secure-symbolic", t("widgets/crypto_dialog.py:161:51")))
  ```
- `widgets/crypto_dialog.py:171:41` — widgets/crypto_dialog.py:173
  ```
  algo_row.append(Gtk.Label(label=t("widgets/crypto_dialog.py:171:41")))
  ```
- `widgets/crypto_dialog.py:182:37` — widgets/crypto_dialog.py:184
  ```
  src_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:182:37"))
  ```
- `widgets/crypto_dialog.py:189:54` — widgets/crypto_dialog.py:191
  ```
  self.hash_radio_text = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:189:54"))
  ```
- `widgets/crypto_dialog.py:191:54` — widgets/crypto_dialog.py:193
  ```
  self.hash_radio_file = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:191:54"))
  ```
- `widgets/crypto_dialog.py:209:59` — widgets/crypto_dialog.py:211
  ```
  self.hash_file_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:209:59"))
  ```
- `widgets/crypto_dialog.py:221:37` — widgets/crypto_dialog.py:224
  ```
  btn_calc.set_tooltip_text(t("widgets/crypto_dialog.py:221:37"))
  ```
- `widgets/crypto_dialog.py:226:40` — widgets/crypto_dialog.py:230
  ```
  btn_compare.set_tooltip_text(t("widgets/crypto_dialog.py:226:40"))
  ```
- `widgets/crypto_dialog.py:230:40` — widgets/crypto_dialog.py:235
  ```
  btn_clear_h.set_tooltip_text(t("widgets/crypto_dialog.py:230:40"))
  ```
- `widgets/crypto_dialog.py:237:37` — widgets/crypto_dialog.py:242
  ```
  res_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:237:37"))
  ```
- `widgets/crypto_dialog.py:253:42` — widgets/crypto_dialog.py:259
  ```
  btn_copy_hash.set_tooltip_text(t("widgets/crypto_dialog.py:253:42"))
  ```
- `widgets/crypto_dialog.py:260:37` — widgets/crypto_dialog.py:266
  ```
  cmp_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:260:37"))
  ```
- `widgets/crypto_dialog.py:265:58` — widgets/crypto_dialog.py:271
  ```
  self.hash_ref_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:265:58"))
  ```
- `widgets/crypto_dialog.py:285:36` — widgets/crypto_dialog.py:291
  ```
  dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:285:36"))
  ```
- `widgets/crypto_dialog.py:330:43` — widgets/crypto_dialog.py:336
  ```
  self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:330:43"))
  ```
- `widgets/crypto_dialog.py:342:43` — widgets/crypto_dialog.py:348
  ```
  self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:342:43"))
  ```
- `widgets/crypto_dialog.py:344:43` — widgets/crypto_dialog.py:350
  ```
  self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:344:43"))
  ```
- `widgets/crypto_dialog.py:348:43` — widgets/crypto_dialog.py:354
  ```
  self.hash_cmp_label.set_label(t("widgets/crypto_dialog.py:348:43"))
  ```
- `widgets/crypto_dialog.py:372:41` — widgets/crypto_dialog.py:378
  ```
  algo_row.append(Gtk.Label(label=t("widgets/crypto_dialog.py:372:41")))
  ```
- `widgets/crypto_dialog.py:384:40` — widgets/crypto_dialog.py:390
  ```
  pwd_row.append(Gtk.Label(label=t("widgets/crypto_dialog.py:384:40")))
  ```
- `widgets/crypto_dialog.py:392:37` — widgets/crypto_dialog.py:398
  ```
  src_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:392:37"))
  ```
- `widgets/crypto_dialog.py:398:56` — widgets/crypto_dialog.py:404
  ```
  self.cipher_radio_text = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:398:56"))
  ```
- `widgets/crypto_dialog.py:400:56` — widgets/crypto_dialog.py:406
  ```
  self.cipher_radio_file = Gtk.CheckButton(label=t("widgets/crypto_dialog.py:400:56"))
  ```
- `widgets/crypto_dialog.py:418:35` — widgets/crypto_dialog.py:424
  ```
  lbl_src = Gtk.Label(label=t("widgets/crypto_dialog.py:418:35"))
  ```
- `widgets/crypto_dialog.py:419:60` — widgets/crypto_dialog.py:425
  ```
  self.cipher_src_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:419:60"))
  ```
- `widgets/crypto_dialog.py:431:35` — widgets/crypto_dialog.py:437
  ```
  lbl_dst = Gtk.Label(label=t("widgets/crypto_dialog.py:431:35"))
  ```
- `widgets/crypto_dialog.py:432:60` — widgets/crypto_dialog.py:438
  ```
  self.cipher_dst_entry = Gtk.Entry(placeholder_text=t("widgets/crypto_dialog.py:432:60"))
  ```
- `widgets/crypto_dialog.py:444:37` — widgets/crypto_dialog.py:450
  ```
  out_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:444:37"))
  ```
- `widgets/crypto_dialog.py:449:55` — widgets/crypto_dialog.py:455
  ```
  self.cipher_outdir_entry.set_placeholder_text(t("widgets/crypto_dialog.py:449:55"))
  ```
- `widgets/crypto_dialog.py:454:41` — widgets/crypto_dialog.py:460
  ```
  btn_browse_out.set_tooltip_text(t("widgets/crypto_dialog.py:454:41"))
  ```
- `widgets/crypto_dialog.py:457:40` — widgets/crypto_dialog.py:463
  ```
  btn_clear_out.set_tooltip_text(t("widgets/crypto_dialog.py:457:40"))
  ```
- `widgets/crypto_dialog.py:466:36` — widgets/crypto_dialog.py:473
  ```
  btn_enc.set_tooltip_text(t("widgets/crypto_dialog.py:466:36"))
  ```
- `widgets/crypto_dialog.py:471:36` — widgets/crypto_dialog.py:479
  ```
  btn_dec.set_tooltip_text(t("widgets/crypto_dialog.py:471:36"))
  ```
- `widgets/crypto_dialog.py:475:40` — widgets/crypto_dialog.py:484
  ```
  btn_clear_c.set_tooltip_text(t("widgets/crypto_dialog.py:475:40"))
  ```
- `widgets/crypto_dialog.py:482:37` — widgets/crypto_dialog.py:491
  ```
  res_frame = Gtk.Frame(label=t("widgets/crypto_dialog.py:482:37"))
  ```
- `widgets/crypto_dialog.py:499:39` — widgets/crypto_dialog.py:509
  ```
  btn_copy_c.set_tooltip_text(t("widgets/crypto_dialog.py:499:39"))
  ```
- `widgets/crypto_dialog.py:503:44` — widgets/crypto_dialog.py:513
  ```
  btn_result_to_src.set_tooltip_text(t("widgets/crypto_dialog.py:503:44"))
  ```
- `widgets/crypto_dialog.py:527:36` — widgets/crypto_dialog.py:537
  ```
  dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:527:36"))
  ```
- `widgets/crypto_dialog.py:547:36` — widgets/crypto_dialog.py:557
  ```
  dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:547:36"))
  ```
- `widgets/crypto_dialog.py:559:36` — widgets/crypto_dialog.py:569
  ```
  dlg = Gtk.FileDialog(title=t("widgets/crypto_dialog.py:559:36"))
  ```
- `widgets/crypto_dialog.py:612:29` — widgets/crypto_dialog.py:622
  ```
  label = t("widgets/crypto_dialog.py:612:29") if decrypt else "Chiffré"
  ```
- `widgets/crypto_dialog.py:631:29` — widgets/crypto_dialog.py:641
  ```
  label = t("widgets/crypto_dialog.py:631:29") if decrypt else "Chiffrement"
  ```

## widgets/css_builder_dialog.py (7 clé(s))

- `widgets/css_builder_dialog.py:193:43` — widgets/css_builder_dialog.py:192
  ```
  self._status_label.set_label(tf("widgets/css_builder_dialog.py:193:43", exc))
  ```
- `widgets/css_builder_dialog.py:461:39` — widgets/css_builder_dialog.py:459
  ```
  status_lbl.set_label(tf("widgets/css_builder_dialog.py:461:39", rel2))
  ```

## widgets/db_manager_dialog.py (22 clé(s))

- `widgets/db_manager_dialog.py:60:34` — widgets/db_manager_dialog.py:89
  ```
  self.lbl_count.set_text(tf("widgets/db_manager_dialog.py:60:34", len(entries)))
  ```
- `widgets/db_manager_dialog.py:62:35` — widgets/db_manager_dialog.py:92
  ```
  lbl = Gtk.Label(label=t("widgets/db_manager_dialog.py:62:35")); lbl.add_css_class("dim-label"); lbl.set_xalign(0)
  ```
- `widgets/db_manager_dialog.py:74:43` — widgets/db_manager_dialog.py:104
  ```
  lbl_path.set_tooltip_text(t("widgets/db_manager_dialog.py:74:43"))
  ```
- `widgets/db_manager_dialog.py:75:102` — widgets/db_manager_dialog.py:105
  ```
  btn_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_del.add_css_class("flat"); btn_del.set_tooltip_text(t("widgets/db_manager_dialog.py:75:102"))
  ```
- `widgets/db_manager_dialog.py:79:41` — widgets/db_manager_dialog.py:108
  ```
  lbl_date = Gtk.Label(label=tf("widgets/db_manager_dialog.py:79:41", entry['opened_at'][:19])); lbl_date.add_css_class("dim-label"); lbl_date.set_xalign(0)
  ```
- `widgets/db_manager_dialog.py:127:34` — widgets/db_manager_dialog.py:212
  ```
  self.lbl_count.set_text(tf("widgets/db_manager_dialog.py:127:34", total, len(entries)))
  ```
- `widgets/db_manager_dialog.py:129:35` — widgets/db_manager_dialog.py:215
  ```
  lbl = Gtk.Label(label=t("widgets/db_manager_dialog.py:129:35")); lbl.add_css_class("dim-label"); lbl.set_xalign(0)
  ```
- `widgets/db_manager_dialog.py:139:102` — widgets/db_manager_dialog.py:225
  ```
  btn_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_del.add_css_class("flat"); btn_del.set_tooltip_text(t("widgets/db_manager_dialog.py:139:102"))
  ```
- `widgets/db_manager_dialog.py:188:34` — widgets/db_manager_dialog.py:325
  ```
  self.lbl_count.set_text(tf("widgets/db_manager_dialog.py:188:34", len(entries)))
  ```
- `widgets/db_manager_dialog.py:190:35` — widgets/db_manager_dialog.py:328
  ```
  lbl = Gtk.Label(label=t("widgets/db_manager_dialog.py:190:35")); lbl.add_css_class("dim-label"); lbl.set_xalign(0)
  ```
- `widgets/db_manager_dialog.py:200:102` — widgets/db_manager_dialog.py:338
  ```
  btn_del = Gtk.Button(icon_name="user-trash-symbolic"); btn_del.add_css_class("flat"); btn_del.set_tooltip_text(t("widgets/db_manager_dialog.py:200:102"))
  ```
- `widgets/db_manager_dialog.py:238:33` — widgets/db_manager_dialog.py:408
  ```
  self.lbl_size.set_text(tf("widgets/db_manager_dialog.py:238:33", size / 1024))
  ```
- `widgets/db_manager_dialog.py:254:32` — widgets/db_manager_dialog.py:445
  ```
  super().__init__(title=t("widgets/db_manager_dialog.py:254:32"))
  ```
- `widgets/db_manager_dialog.py:274:75` — widgets/db_manager_dialog.py:475
  ```
  btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); btn_refresh.set_tooltip_text(t("widgets/db_manager_dialog.py:274:75"))
  ```

## widgets/deeper.py (19 clé(s))

- `widgets/deeper.py:311:23` — widgets/deeper.py:311
  ```
  self.title = tf("widgets/deeper.py:311:23", Path(project_root).name) if project_root else \
  ```
- `widgets/deeper.py:1134:36` — widgets/deeper.py:1134
  ```
  self._status.set_text(tf("widgets/deeper.py:1134:36", len(r['applied_files'])) + (" — commit git fait" if r["committed"] else ""))
  ```

## widgets/directory_picker_row.py (2 clé(s))


## widgets/disasm_dialog.py (1 clé(s))

- `widgets/disasm_dialog.py:465:36` — widgets/disasm_dialog.py:465
  ```
  self._lbl_stats.set_label(tf("widgets/disasm_dialog.py:465:36", n))
  ```

## widgets/django_admin_builder_dialog.py (24 clé(s))

- `widgets/django_admin_builder_dialog.py:84:30` — widgets/django_admin_builder_dialog.py:162
  ```
  self._status.set_label(t("widgets/django_admin_builder_dialog.py:84:30"))
  ```
- `widgets/django_admin_builder_dialog.py:113:19` — widgets/django_admin_builder_dialog.py:169
  ```
  title=t("widgets/django_admin_builder_dialog.py:113:19"),
  ```
- `widgets/django_admin_builder_dialog.py:153:19` — widgets/django_admin_builder_dialog.py:201
  ```
  label=t("widgets/django_admin_builder_dialog.py:153:19"),
  ```
- `widgets/django_admin_builder_dialog.py:134:23` — widgets/django_admin_builder_dialog.py:269
  ```
  label=t("widgets/django_admin_builder_dialog.py:134:23"),
  ```
- `widgets/django_admin_builder_dialog.py:200:22` — widgets/django_admin_builder_dialog.py:297
  ```
  dlg.set_title(t("widgets/django_admin_builder_dialog.py:200:22"))
  ```
- `widgets/django_admin_builder_dialog.py:203:35` — widgets/django_admin_builder_dialog.py:300
  ```
  enable_window_controls(dlg, t("widgets/django_admin_builder_dialog.py:203:35"))
  ```
- `widgets/django_admin_builder_dialog.py:215:29` — widgets/django_admin_builder_dialog.py:314
  ```
  grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:215:29"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_admin_builder_dialog.py:218:41` — widgets/django_admin_builder_dialog.py:319
  ```
  model_entry = Gtk.Entry(placeholder_text=t("widgets/django_admin_builder_dialog.py:218:41"), hexpand=True)
  ```
- `widgets/django_admin_builder_dialog.py:219:29` — widgets/django_admin_builder_dialog.py:324
  ```
  grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:219:29"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_admin_builder_dialog.py:223:29` — widgets/django_admin_builder_dialog.py:328
  ```
  grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:223:29"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_admin_builder_dialog.py:252:33` — widgets/django_admin_builder_dialog.py:420
  ```
  btn_cancel.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:252:33"))
  ```
- `widgets/django_admin_builder_dialog.py:254:33` — widgets/django_admin_builder_dialog.py:423
  ```
  btn_create.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:254:33"))
  ```
- `widgets/django_admin_builder_dialog.py:179:23` — widgets/django_admin_builder_dialog.py:456
  ```
  label=t("widgets/django_admin_builder_dialog.py:179:23"),
  ```
- `widgets/django_admin_builder_dialog.py:211:23` — widgets/django_admin_builder_dialog.py:483
  ```
  label=t("widgets/django_admin_builder_dialog.py:211:23"),
  ```
- `widgets/django_admin_builder_dialog.py:228:44` — widgets/django_admin_builder_dialog.py:494
  ```
  entry.set_placeholder_text(t("widgets/django_admin_builder_dialog.py:228:44"))
  ```
- `widgets/django_admin_builder_dialog.py:235:37` — widgets/django_admin_builder_dialog.py:502
  ```
  save_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:235:37"))
  ```
- `widgets/django_admin_builder_dialog.py:290:42` — widgets/django_admin_builder_dialog.py:767
  ```
  btn_model.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:290:42"))
  ```
- `widgets/django_admin_builder_dialog.py:322:23` — widgets/django_admin_builder_dialog.py:790
  ```
  label=t("widgets/django_admin_builder_dialog.py:322:23"),
  ```
- `widgets/django_admin_builder_dialog.py:333:40` — widgets/django_admin_builder_dialog.py:801
  ```
  entry.set_placeholder_text(t("widgets/django_admin_builder_dialog.py:333:40"))
  ```
- `widgets/django_admin_builder_dialog.py:339:66` — widgets/django_admin_builder_dialog.py:807
  ```
  inlines_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/django_admin_builder_dialog.py:339:66"))
  ```
- `widgets/django_admin_builder_dialog.py:346:66` — widgets/django_admin_builder_dialog.py:814
  ```
  actions_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/django_admin_builder_dialog.py:346:66"))
  ```
- `widgets/django_admin_builder_dialog.py:356:37` — widgets/django_admin_builder_dialog.py:825
  ```
  save_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:356:37"))
  ```
- `widgets/django_admin_builder_dialog.py:451:39` — widgets/django_admin_builder_dialog.py:1047
  ```
  btn_cancel.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:451:39"))
  ```
- `widgets/django_admin_builder_dialog.py:453:37` — widgets/django_admin_builder_dialog.py:1050
  ```
  btn_save.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:453:37"))
  ```

## widgets/django_master_doc_dialog.py (1 clé(s))

- `widgets/django_master_doc_dialog.py:29:24` — widgets/django_master_doc_dialog.py:38
  ```
  self.set_title(t("widgets/django_master_doc_dialog.py:29:24"))
  ```

## widgets/django_middleware_celery_dialog.py (12 clé(s))

- `widgets/django_middleware_celery_dialog.py:130:36` — widgets/django_middleware_celery_dialog.py:130
  ```
  self.status.set_label(tf("widgets/django_middleware_celery_dialog.py:130:36", exc))
  ```
- `widgets/django_middleware_celery_dialog.py:682:39` — widgets/django_middleware_celery_dialog.py:681
  ```
  status_lbl.set_label(tf("widgets/django_middleware_celery_dialog.py:682:39", type(exc).__name__, exc))
  ```

## widgets/django_migrations_dialog.py (7 clé(s))

- `widgets/django_migrations_dialog.py:948:36` — widgets/django_migrations_dialog.py:948
  ```
  self.status.set_label(tf("widgets/django_migrations_dialog.py:948:36", exc))
  ```

## widgets/django_settings_dialog.py (15 clé(s))

- `widgets/django_settings_dialog.py:65:41` — widgets/django_settings_dialog.py:91
  ```
  root.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:65:41"), xalign=0, margin_start=12))
  ```
- `widgets/django_settings_dialog.py:117:38` — widgets/django_settings_dialog.py:123
  ```
  btn_apply.set_tooltip_text(t("widgets/django_settings_dialog.py:117:38"))
  ```
- `widgets/django_settings_dialog.py:133:42` — widgets/django_settings_dialog.py:135
  ```
  self.status_label.set_label(tf("widgets/django_settings_dialog.py:133:42", self.settings_path))
  ```
- `widgets/django_settings_dialog.py:134:41` — widgets/django_settings_dialog.py:137
  ```
  self.status_label.set_label(t("widgets/django_settings_dialog.py:134:41"))
  ```
- `widgets/django_settings_dialog.py:136:41` — widgets/django_settings_dialog.py:139
  ```
  self.status_label.set_label(t("widgets/django_settings_dialog.py:136:41"))
  ```
- `widgets/django_settings_dialog.py:150:36` — widgets/django_settings_dialog.py:153
  ```
  row.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:150:36")))
  ```
- `widgets/django_settings_dialog.py:226:38` — widgets/django_settings_dialog.py:225
  ```
  inner.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:226:38"), xalign=0))
  ```
- `widgets/django_settings_dialog.py:261:38` — widgets/django_settings_dialog.py:258
  ```
  inner.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:261:38"), xalign=0))
  ```
- `widgets/django_settings_dialog.py:295:37` — widgets/django_settings_dialog.py:290
  ```
  static_row.set_text(t("widgets/django_settings_dialog.py:295:37"))
  ```
- `widgets/django_settings_dialog.py:297:36` — widgets/django_settings_dialog.py:292
  ```
  media_row.set_text(t("widgets/django_settings_dialog.py:297:36"))
  ```
- `widgets/django_settings_dialog.py:357:19` — widgets/django_settings_dialog.py:351
  ```
  label=t("widgets/django_settings_dialog.py:357:19"),
  ```
- `widgets/django_settings_dialog.py:372:19` — widgets/django_settings_dialog.py:365
  ```
  label=t("widgets/django_settings_dialog.py:372:19"),
  ```
- `widgets/django_settings_dialog.py:672:40` — widgets/django_settings_dialog.py:654
  ```
  self.status_line.set_label(t("widgets/django_settings_dialog.py:672:40"))
  ```
- `widgets/django_settings_dialog.py:685:41` — widgets/django_settings_dialog.py:684
  ```
  self.status_line.set_label(tf("widgets/django_settings_dialog.py:685:41", settings_path.name))
  ```
- `widgets/django_settings_dialog.py:688:41` — widgets/django_settings_dialog.py:688
  ```
  self.status_line.set_label(tf("widgets/django_settings_dialog.py:688:41", exc))
  ```

## widgets/django_signals_dialog.py (5 clé(s))

- `widgets/django_signals_dialog.py:202:36` — widgets/django_signals_dialog.py:201
  ```
  self.status.set_label(tf("widgets/django_signals_dialog.py:202:36", type(exc).__name__, exc))
  ```
- `widgets/django_signals_dialog.py:337:18` — widgets/django_signals_dialog.py:334
  ```
  title = tf("widgets/django_signals_dialog.py:337:18", rec.name)
  ```
- `widgets/django_signals_dialog.py:401:39` — widgets/django_signals_dialog.py:397
  ```
  status_lbl.set_label(tf("widgets/django_signals_dialog.py:401:39", type(exc).__name__, exc))
  ```
- `widgets/django_signals_dialog.py:564:39` — widgets/django_signals_dialog.py:560
  ```
  status_lbl.set_label(tf("widgets/django_signals_dialog.py:564:39", type(exc).__name__, exc))
  ```

## widgets/django_templates_dialog.py (10 clé(s))

- `widgets/django_templates_dialog.py:445:31` — widgets/django_templates_dialog.py:445
  ```
  status.set_label(tf("widgets/django_templates_dialog.py:445:31", type(exc).__name__, exc))
  ```
- `widgets/django_templates_dialog.py:836:20` — widgets/django_templates_dialog.py:833
  ```
  label=tf("widgets/django_templates_dialog.py:836:20", node.line) + (f"–{node.end_line}" if node.end_line else ""),
  ```

## widgets/django_templatetags_dialog.py (6 clé(s))

- `widgets/django_templatetags_dialog.py:160:36` — widgets/django_templatetags_dialog.py:159
  ```
  self.status.set_label(tf("widgets/django_templatetags_dialog.py:160:36", type(exc).__name__, exc))
  ```
- `widgets/django_templatetags_dialog.py:349:18` — widgets/django_templatetags_dialog.py:347
  ```
  title = tf("widgets/django_templatetags_dialog.py:349:18", tg.function_name)
  ```
- `widgets/django_templatetags_dialog.py:381:39` — widgets/django_templatetags_dialog.py:378
  ```
  status_lbl.set_label(tf("widgets/django_templatetags_dialog.py:381:39", type(exc).__name__, exc))
  ```
- `widgets/django_templatetags_dialog.py:542:39` — widgets/django_templatetags_dialog.py:539
  ```
  status_lbl.set_label(tf("widgets/django_templatetags_dialog.py:542:39", type(exc).__name__, exc))
  ```

## widgets/django_urls_dialog.py (26 clé(s))

- `widgets/django_urls_dialog.py:61:30` — widgets/django_urls_dialog.py:86
  ```
  self.status.set_label(t("widgets/django_urls_dialog.py:61:30"))
  ```
- `widgets/django_urls_dialog.py:65:30` — widgets/django_urls_dialog.py:166
  ```
  status.set_label(t("widgets/django_urls_dialog.py:65:30"))
  ```
- `widgets/django_urls_dialog.py:69:27` — widgets/django_urls_dialog.py:168
  ```
  status.set_label(tf("widgets/django_urls_dialog.py:69:27", self.urls_path, len(self.apps)))
  ```
- `widgets/django_urls_dialog.py:78:19` — widgets/django_urls_dialog.py:177
  ```
  label=t("widgets/django_urls_dialog.py:78:19"),
  ```
- `widgets/django_urls_dialog.py:83:44` — widgets/django_urls_dialog.py:182
  ```
  content.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:83:44"), xalign=0))
  ```
- `widgets/django_urls_dialog.py:89:42` — widgets/django_urls_dialog.py:189
  ```
  btn_apply_all.set_tooltip_text(t("widgets/django_urls_dialog.py:89:42"))
  ```
- `widgets/django_urls_dialog.py:123:40` — widgets/django_urls_dialog.py:223
  ```
  has_urls_lbl = Gtk.Label(label=t("widgets/django_urls_dialog.py:123:40") if app["has_urls"] else "🆕 sera créé")
  ```
- `widgets/django_urls_dialog.py:127:40` — widgets/django_urls_dialog.py:227
  ```
  inc_row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:127:40")))
  ```
- `widgets/django_urls_dialog.py:133:35` — widgets/django_urls_dialog.py:233
  ```
  ns_entry.set_tooltip_text(t("widgets/django_urls_dialog.py:133:35"))
  ```
- `widgets/django_urls_dialog.py:134:40` — widgets/django_urls_dialog.py:234
  ```
  inc_row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:134:40")))
  ```
- `widgets/django_urls_dialog.py:139:40` — widgets/django_urls_dialog.py:238
  ```
  expander = Gtk.Expander(label=tf("widgets/django_urls_dialog.py:139:40", name))
  ```
- `widgets/django_urls_dialog.py:147:23` — widgets/django_urls_dialog.py:248
  ```
  label=t("widgets/django_urls_dialog.py:147:23") + ", ".join(v.replace("views.", "") for v in detected_views),
  ```
- `widgets/django_urls_dialog.py:153:23` — widgets/django_urls_dialog.py:254
  ```
  label=t("widgets/django_urls_dialog.py:153:23"),
  ```
- `widgets/django_urls_dialog.py:172:36` — widgets/django_urls_dialog.py:274
  ```
  btn_add.set_tooltip_text(t("widgets/django_urls_dialog.py:172:36"))
  ```
- `widgets/django_urls_dialog.py:176:38` — widgets/django_urls_dialog.py:277
  ```
  btn_save = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=tf("widgets/django_urls_dialog.py:176:38", name))
  ```
- `widgets/django_urls_dialog.py:189:42` — widgets/django_urls_dialog.py:299
  ```
  route_entry.set_placeholder_text(t("widgets/django_urls_dialog.py:189:42"))
  ```
- `widgets/django_urls_dialog.py:191:36` — widgets/django_urls_dialog.py:302
  ```
  row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:191:36")))
  ```
- `widgets/django_urls_dialog.py:200:36` — widgets/django_urls_dialog.py:312
  ```
  row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:200:36")))
  ```
- `widgets/django_urls_dialog.py:204:43` — widgets/django_urls_dialog.py:316
  ```
  custom_entry.set_placeholder_text(t("widgets/django_urls_dialog.py:204:43"))
  ```
- `widgets/django_urls_dialog.py:211:41` — widgets/django_urls_dialog.py:346
  ```
  name_entry.set_placeholder_text(t("widgets/django_urls_dialog.py:211:41"))
  ```
- `widgets/django_urls_dialog.py:212:36` — widgets/django_urls_dialog.py:348
  ```
  row.append(Gtk.Label(label=t("widgets/django_urls_dialog.py:212:36")))
  ```
- `widgets/django_urls_dialog.py:216:34` — widgets/django_urls_dialog.py:352
  ```
  btn_del.set_tooltip_text(t("widgets/django_urls_dialog.py:216:34"))
  ```
- `widgets/django_urls_dialog.py:269:51` — widgets/django_urls_dialog.py:396
  ```
  app_entry["own_status"].set_label(t("widgets/django_urls_dialog.py:269:51"))
  ```
- `widgets/django_urls_dialog.py:283:48` — widgets/django_urls_dialog.py:409
  ```
  app_entry["own_status"].set_label(tf("widgets/django_urls_dialog.py:283:48", urls_file.name, len(app_entry['route_rows'])))
  ```
- `widgets/django_urls_dialog.py:286:48` — widgets/django_urls_dialog.py:412
  ```
  app_entry["own_status"].set_label(tf("widgets/django_urls_dialog.py:286:48", e))
  ```
- `widgets/django_urls_dialog.py:330:41` — widgets/django_urls_dialog.py:456
  ```
  self.status_line.set_label(tf("widgets/django_urls_dialog.py:330:41", e))
  ```

## widgets/django_views_builder_dialog.py (38 clé(s))

- `widgets/django_views_builder_dialog.py:85:30` — widgets/django_views_builder_dialog.py:162
  ```
  status.set_label(t("widgets/django_views_builder_dialog.py:85:30"))
  ```
- `widgets/django_views_builder_dialog.py:136:19` — widgets/django_views_builder_dialog.py:207
  ```
  label=t("widgets/django_views_builder_dialog.py:136:19"),
  ```
- `widgets/django_views_builder_dialog.py:168:23` — widgets/django_views_builder_dialog.py:276
  ```
  label=t("widgets/django_views_builder_dialog.py:168:23"),
  ```
- `widgets/django_views_builder_dialog.py:207:23` — widgets/django_views_builder_dialog.py:319
  ```
  dlg.set_title(t("widgets/django_views_builder_dialog.py:207:23"))
  ```
- `widgets/django_views_builder_dialog.py:219:37` — widgets/django_views_builder_dialog.py:335
  ```
  common_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:219:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:224:37` — widgets/django_views_builder_dialog.py:342
  ```
  common_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:224:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:900:2` — widgets/django_views_builder_dialog.py:345
  ```
  type_dd = Gtk.DropDown.new_from_strings([t("widgets/django_views_builder_dialog.py:900:2"), t("widgets/django_views_builder_dialog.py:900:3")])
  ```
- `widgets/django_views_builder_dialog.py:900:3` — widgets/django_views_builder_dialog.py:345
  ```
  type_dd = Gtk.DropDown.new_from_strings([t("widgets/django_views_builder_dialog.py:900:2"), t("widgets/django_views_builder_dialog.py:900:3")])
  ```
- `widgets/django_views_builder_dialog.py:900:1` — widgets/django_views_builder_dialog.py:346
  ```
  common_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:1"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:227:41` — widgets/django_views_builder_dialog.py:359
  ```
  get_chk = Gtk.CheckButton(label=t("widgets/django_views_builder_dialog.py:227:41"), active=True)
  ```
- `widgets/django_views_builder_dialog.py:228:42` — widgets/django_views_builder_dialog.py:360
  ```
  post_chk = Gtk.CheckButton(label=t("widgets/django_views_builder_dialog.py:228:42"), active=False)
  ```
- `widgets/django_views_builder_dialog.py:230:37` — widgets/django_views_builder_dialog.py:362
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:230:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:233:50` — widgets/django_views_builder_dialog.py:365
  ```
  model_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:233:50"))
  ```
- `widgets/django_views_builder_dialog.py:234:37` — widgets/django_views_builder_dialog.py:366
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:234:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:237:54` — widgets/django_views_builder_dialog.py:369
  ```
  model_mod_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:237:54"))
  ```
- `widgets/django_views_builder_dialog.py:238:37` — widgets/django_views_builder_dialog.py:370
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:238:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:241:49` — widgets/django_views_builder_dialog.py:373
  ```
  form_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:241:49"))
  ```
- `widgets/django_views_builder_dialog.py:242:37` — widgets/django_views_builder_dialog.py:374
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:242:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:245:53` — widgets/django_views_builder_dialog.py:377
  ```
  form_mod_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:245:53"))
  ```
- `widgets/django_views_builder_dialog.py:246:37` — widgets/django_views_builder_dialog.py:378
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:246:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:249:53` — widgets/django_views_builder_dialog.py:381
  ```
  template_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:249:53"))
  ```
- `widgets/django_views_builder_dialog.py:250:37` — widgets/django_views_builder_dialog.py:382
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:250:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:253:53` — widgets/django_views_builder_dialog.py:385
  ```
  redirect_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:253:53"))
  ```
- `widgets/django_views_builder_dialog.py:254:37` — widgets/django_views_builder_dialog.py:386
  ```
  classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:254:37"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:900:4` — widgets/django_views_builder_dialog.py:405
  ```
  api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:4"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:900:6` — widgets/django_views_builder_dialog.py:409
  ```
  api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:6"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:900:8` — widgets/django_views_builder_dialog.py:413
  ```
  api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:8"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:900:10` — widgets/django_views_builder_dialog.py:417
  ```
  label=t("widgets/django_views_builder_dialog.py:900:10"), active=True)
  ```
- `widgets/django_views_builder_dialog.py:900:11` — widgets/django_views_builder_dialog.py:421
  ```
  api_serializer_mod_lbl = Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:11"), xalign=0)
  ```
- `widgets/django_views_builder_dialog.py:900:14` — widgets/django_views_builder_dialog.py:433
  ```
  [t("widgets/django_views_builder_dialog.py:900:14")] + _API_PERMISSION_CHOICES[1:])
  ```
- `widgets/django_views_builder_dialog.py:900:13` — widgets/django_views_builder_dialog.py:434
  ```
  api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:13"), xalign=0), 0, r, 1, 1)
  ```
- `widgets/django_views_builder_dialog.py:900:15` — widgets/django_views_builder_dialog.py:437
  ```
  api_router_chk = Gtk.CheckButton(label=t("widgets/django_views_builder_dialog.py:900:15"), active=True)
  ```
- `widgets/django_views_builder_dialog.py:900:16` — widgets/django_views_builder_dialog.py:441
  ```
  api_basename_lbl = Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:16"), xalign=0)
  ```
- `widgets/django_views_builder_dialog.py:289:39` — widgets/django_views_builder_dialog.py:580
  ```
  btn_cancel.set_tooltip_text(t("widgets/django_views_builder_dialog.py:289:39"))
  ```
- `widgets/django_views_builder_dialog.py:291:39` — widgets/django_views_builder_dialog.py:583
  ```
  btn_create.set_tooltip_text(t("widgets/django_views_builder_dialog.py:291:39"))
  ```
- `widgets/django_views_builder_dialog.py:320:42` — widgets/django_views_builder_dialog.py:639
  ```
  btn_logic.set_tooltip_text(t("widgets/django_views_builder_dialog.py:320:42"))
  ```
- `widgets/django_views_builder_dialog.py:533:39` — widgets/django_views_builder_dialog.py:956
  ```
  btn_cancel.set_tooltip_text(t("widgets/django_views_builder_dialog.py:533:39"))
  ```
- `widgets/django_views_builder_dialog.py:535:37` — widgets/django_views_builder_dialog.py:959
  ```
  btn_save.set_tooltip_text(t("widgets/django_views_builder_dialog.py:535:37"))
  ```

## widgets/django_webview_dialog.py (1 clé(s))


## widgets/embedded_browser.py (2 clé(s))


## widgets/extra_stmts_editor.py (3 clé(s))

- `widgets/extra_stmts_editor.py:124:35` — widgets/extra_stmts_editor.py:123
  ```
  status_lbl.set_label(tf("widgets/extra_stmts_editor.py:124:35", type(exc).__name__, exc))
  ```
- `widgets/extra_stmts_editor.py:195:35` — widgets/extra_stmts_editor.py:194
  ```
  status_lbl.set_label(tf("widgets/extra_stmts_editor.py:195:35", type(exc).__name__, exc))
  ```

## widgets/file_panel/file_operations.py (35 clé(s))

- `widgets/file_panel.py:696:35` — widgets/file_panel/file_operations.py:21
  ```
  dialog = Gtk.Dialog(title=t("widgets/file_panel.py:696:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(400, 250)
  ```
- `widgets/file_panel.py:699:40` — widgets/file_panel/file_operations.py:24
  ```
  content.append(Gtk.Label(label=t("widgets/file_panel.py:699:40"), xalign=0))
  ```
- `widgets/file_panel.py:700:57` — widgets/file_panel/file_operations.py:25
  ```
  entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/file_panel.py:700:57")); content.append(entry)
  ```
- `widgets/file_panel.py:701:40` — widgets/file_panel/file_operations.py:26
  ```
  content.append(Gtk.Label(label=t("widgets/file_panel.py:701:40"), xalign=0, margin_top=8))
  ```
- `widgets/file_panel.py:715:81` — widgets/file_panel/file_operations.py:40
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_create = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/file_panel.py:715:81")); btn_create.add_css_class("suggested-
  ```
- `widgets/file_panel.py:715:39` — widgets/file_panel/file_operations.py:41
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:715:39"))
  ```
- `widgets/file_panel.py:737:30` — widgets/file_panel/file_operations.py:72
  ```
  Gtk.FileDialog(title=t("widgets/file_panel.py:737:30")).open_multiple(
  ```
- `widgets/file_panel.py:754:32` — widgets/file_panel/file_operations.py:89
  ```
  dlg = Gtk.Dialog(title=t("widgets/file_panel.py:754:32"), transient_for=self.get_root())
  ```
- `widgets/file_panel.py:764:20` — widgets/file_panel/file_operations.py:98
  ```
  label=tf("widgets/file_panel.py:764:20", len(src_paths)), xalign=0))
  ```
- `widgets/file_panel.py:774:40` — widgets/file_panel/file_operations.py:112
  ```
  content.append(Gtk.Label(label=t("widgets/file_panel.py:774:40"), xalign=0, margin_top=6))
  ```
- `widgets/file_panel.py:792:42` — widgets/file_panel/file_operations.py:130
  ```
  btn_browse_dest.set_tooltip_text(t("widgets/file_panel.py:792:42"))
  ```
- `widgets/file_panel.py:798:49` — widgets/file_panel/file_operations.py:136
  ```
  overwrite_check = Gtk.CheckButton(label=t("widgets/file_panel.py:798:49"))
  ```
- `widgets/file_panel.py:809:39` — widgets/file_panel/file_operations.py:148
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:809:39"))
  ```
- `widgets/file_panel.py:810:35` — widgets/file_panel/file_operations.py:150
  ```
  btn_ok.set_tooltip_text(t("widgets/file_panel.py:810:35"))
  ```
- `widgets/file_panel.py:818:34` — widgets/file_panel/file_operations.py:158
  ```
  Gtk.FileDialog(title=t("widgets/file_panel.py:818:34")).select_folder(
  ```
- `widgets/file_panel.py:923:35` — widgets/file_panel/file_operations.py:220
  ```
  dialog = Gtk.Dialog(title=t("widgets/file_panel.py:923:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(380, 160)
  ```
- `widgets/file_panel.py:927:41` — widgets/file_panel/file_operations.py:223
  ```
  content.append(Gtk.Label(label=tf("widgets/file_panel.py:927:41", len(items)), xalign=0, margin_bottom=8))
  ```
- `widgets/file_panel.py:927:40` — widgets/file_panel/file_operations.py:224
  ```
  content.append(Gtk.Label(label=t("widgets/file_panel.py:927:40"), xalign=0, css_classes=["dim-label"]))
  ```
- `widgets/file_panel.py:929:81` — widgets/file_panel/file_operations.py:226
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_delete = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/file_panel.py:929:81")); btn_delete.add_css_class("destruct
  ```
- `widgets/file_panel.py:929:39` — widgets/file_panel/file_operations.py:227
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:929:39"))
  ```
- `widgets/file_panel.py:950:30` — widgets/file_panel/file_operations.py:264
  ```
  Gtk.FileDialog(title=t("widgets/file_panel.py:950:30")).select_folder(self.get_root(), None, lambda d, r: self._on_bulk_move_dest(d, r, items))
  ```
- `widgets/file_panel.py:1093:35` — widgets/file_panel/file_operations.py:350
  ```
  dialog = Gtk.Dialog(title=t("widgets/file_panel.py:1093:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(350, 150)
  ```
- `widgets/file_panel.py:1096:40` — widgets/file_panel/file_operations.py:353
  ```
  content.append(Gtk.Label(label=t("widgets/file_panel.py:1096:40"), xalign=0))
  ```
- `widgets/file_panel.py:1097:57` — widgets/file_panel/file_operations.py:354
  ```
  entry = Gtk.Entry(); entry.set_placeholder_text(t("widgets/file_panel.py:1097:57")); entry.set_activates_default(True); content.append(entry)
  ```
- `widgets/file_panel.py:1099:81` — widgets/file_panel/file_operations.py:356
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_create = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/file_panel.py:1099:81")); btn_create.add_css_class("suggested
  ```
- `widgets/file_panel.py:1099:39` — widgets/file_panel/file_operations.py:357
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:1099:39"))
  ```
- `widgets/file_panel.py:1116:35` — widgets/file_panel/file_operations.py:380
  ```
  dialog = Gtk.Dialog(title=t("widgets/file_panel.py:1116:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(350, 150)
  ```
- `widgets/file_panel.py:1120:41` — widgets/file_panel/file_operations.py:383
  ```
  content.append(Gtk.Label(label=tf("widgets/file_panel.py:1120:41", old_name), xalign=0))
  ```
- `widgets/file_panel.py:1122:81` — widgets/file_panel/file_operations.py:386
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_rename = Gtk.Button(icon_name="document-edit-symbolic", tooltip_text=t("widgets/file_panel.py:1122:81")); btn_rename.add_css_class("sugg
  ```
- `widgets/file_panel.py:1122:39` — widgets/file_panel/file_operations.py:387
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:1122:39"))
  ```
- `widgets/file_panel.py:1141:35` — widgets/file_panel/file_operations.py:406
  ```
  dialog = Gtk.Dialog(title=t("widgets/file_panel.py:1141:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_default_size(350, 150)
  ```
- `widgets/file_panel.py:1145:41` — widgets/file_panel/file_operations.py:409
  ```
  content.append(Gtk.Label(label=tf("widgets/file_panel.py:1145:41", name), xalign=0, margin_bottom=8))
  ```
- `widgets/file_panel.py:1145:40` — widgets/file_panel/file_operations.py:410
  ```
  content.append(Gtk.Label(label=t("widgets/file_panel.py:1145:40"), xalign=0, css_classes=["dim-label"]))
  ```
- `widgets/file_panel.py:1147:81` — widgets/file_panel/file_operations.py:412
  ```
  btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_delete = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/file_panel.py:1147:81")); btn_delete.add_css_class("destruc
  ```
- `widgets/file_panel.py:1147:39` — widgets/file_panel/file_operations.py:413
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:1147:39"))
  ```

## widgets/file_panel/open_with_dialog.py (9 clé(s))

- `widgets/file_panel.py:65:23` — widgets/file_panel/open_with_dialog.py:37
  ```
  dialog.set_title(tf("widgets/file_panel.py:65:23", Path(path).name))
  ```
- `widgets/file_panel.py:86:26` — widgets/file_panel/open_with_dialog.py:64
  ```
  lbl_file.set_markup(tf("widgets/file_panel.py:86:26", Path(path).name, mime_type))
  ```
- `widgets/file_panel.py:115:35` — widgets/file_panel/open_with_dialog.py:94
  ```
  lbl_rec = Gtk.Label(label=t("widgets/file_panel.py:115:35"), xalign=0, css_classes=["dim-label"])
  ```
- `widgets/file_panel.py:132:37` — widgets/file_panel/open_with_dialog.py:111
  ```
  lbl_other = Gtk.Label(label=t("widgets/file_panel.py:132:37"), xalign=0, css_classes=["dim-label"])
  ```
- `widgets/file_panel.py:146:34` — widgets/file_panel/open_with_dialog.py:125
  ```
  lbl_custom = Gtk.Label(label=t("widgets/file_panel.py:146:34"), xalign=0, css_classes=["dim-label"])
  ```
- `widgets/file_panel.py:150:39` — widgets/file_panel/open_with_dialog.py:129
  ```
  entry_custom.set_placeholder_text(t("widgets/file_panel.py:150:39"))
  ```
- `widgets/file_panel.py:152:35` — widgets/file_panel/open_with_dialog.py:132
  ```
  btn_custom.set_tooltip_text(t("widgets/file_panel.py:152:35"))
  ```
- `widgets/file_panel.py:162:35` — widgets/file_panel/open_with_dialog.py:143
  ```
  btn_cancel.set_tooltip_text(t("widgets/file_panel.py:162:35"))
  ```
- `widgets/file_panel.py:164:33` — widgets/file_panel/open_with_dialog.py:146
  ```
  btn_open.set_tooltip_text(t("widgets/file_panel.py:164:33"))
  ```

## widgets/file_panel/panel.py (17 clé(s))

- `widgets/file_panel.py:257:31` — widgets/file_panel/panel.py:57
  ```
  lbl = Gtk.Label(label=t("widgets/file_panel.py:257:31")); lbl.add_css_class("panel-title"); lbl.set_xalign(0); lbl.set_margin_start(12); lbl.set_margin_top(10); lbl.set_margin_bottom(6)
  ```
- `widgets/file_panel.py:315:71` — widgets/file_panel/panel.py:132
  ```
  btn_files = Gtk.Button(icon_name="folder-open-symbolic"); btn_files.set_tooltip_text(t("widgets/file_panel.py:315:71")); btn_files.add_css_class("flat"); btn_files.add_css_class("nav-icon-btn"); btn_f
  ```
- `widgets/file_panel.py:316:73` — widgets/file_panel/panel.py:133
  ```
  btn_recent = Gtk.Button(icon_name="document-open-recent-symbolic"); btn_recent.set_tooltip_text(t("widgets/file_panel.py:316:73")); btn_recent.add_css_class("flat"); btn_recent.add_css_class("nav-icon
  ```
- `widgets/file_panel.py:317:67` — widgets/file_panel/panel.py:134
  ```
  btn_new = Gtk.Button(icon_name="list-add-symbolic"); btn_new.set_tooltip_text(t("widgets/file_panel.py:317:67")); btn_new.add_css_class("flat"); btn_new.add_css_class("nav-icon-btn"); btn_new.connect(
  ```
- `widgets/file_panel.py:318:73` — widgets/file_panel/panel.py:135
  ```
  btn_import = Gtk.Button(icon_name="document-save-symbolic"); btn_import.set_tooltip_text(t("widgets/file_panel.py:318:73")); btn_import.add_css_class("flat"); btn_import.add_css_class("nav-icon-btn");
  ```
- `widgets/file_panel.py:319:83` — widgets/file_panel/panel.py:136
  ```
  self.btn_hidden = Gtk.Button(icon_name="view-conceal-symbolic"); self.btn_hidden.set_tooltip_text(t("widgets/file_panel.py:319:83")); self.btn_hidden.add_css_class("flat"); self.btn_hidden.add_css_cla
  ```
- `widgets/file_panel.py:320:85` — widgets/file_panel/panel.py:137
  ```
  self.btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); self.btn_refresh.set_tooltip_text(t("widgets/file_panel.py:320:85")); self.btn_refresh.add_css_class("flat"); self.btn_refresh.add_css
  ```
- `widgets/file_panel.py:321:100` — widgets/file_panel/panel.py:138
  ```
  self.btn_select_mode = Gtk.ToggleButton(icon_name="checkbox-checked-symbolic"); self.btn_select_mode.set_tooltip_text(t("widgets/file_panel.py:321:100")); self.btn_select_mode.add_css_class("flat"); s
  ```
- `widgets/file_panel.py:347:42` — widgets/file_panel/panel.py:163
  ```
  btn_bulk_move.set_tooltip_text(t("widgets/file_panel.py:347:42"))
  ```
- `widgets/file_panel.py:348:44` — widgets/file_panel/panel.py:165
  ```
  btn_bulk_delete.set_tooltip_text(t("widgets/file_panel.py:348:44"))
  ```
- `widgets/file_panel.py:349:83` — widgets/file_panel/panel.py:166
  ```
  btn_bulk_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_bulk_cancel.set_tooltip_text(t("widgets/file_panel.py:349:83")); btn_bulk_cancel.add_css_class("flat"); btn_bulk_cancel.add_css_cla
  ```
- `widgets/file_panel/panel.py:253:31` — widgets/file_panel/panel.py:253
  ```
  self._show_toast(tf("widgets/file_panel/panel.py:253:31", deleted, len(bak_files)))
  ```

## widgets/file_panel/selection_menu.py (15 clé(s))

- `widgets/file_panel.py:916:45` — widgets/file_panel/selection_menu.py:63
  ```
  self.bulk_count_label.set_text(tf("widgets/file_panel.py:916:45", count))
  ```
- `widgets/file_panel.py:991:37` — widgets/file_panel/selection_menu.py:86
  ```
  btn_move.set_tooltip_text(t("widgets/file_panel.py:991:37"))
  ```
- `widgets/file_panel.py:993:39` — widgets/file_panel/selection_menu.py:89
  ```
  btn_delete.set_tooltip_text(t("widgets/file_panel.py:993:39"))
  ```
- `widgets/file_panel.py:1039:44` — widgets/file_panel/selection_menu.py:101
  ```
  btn_open_fm.set_tooltip_text(t("widgets/file_panel.py:1039:44"))
  ```
- `widgets/file_panel.py:1044:49` — widgets/file_panel/selection_menu.py:107
  ```
  btn_open_default.set_tooltip_text(t("widgets/file_panel.py:1044:49"))
  ```
- `widgets/file_panel.py:1049:48` — widgets/file_panel/selection_menu.py:113
  ```
  btn_open_folder.set_tooltip_text(t("widgets/file_panel.py:1049:48"))
  ```
- `widgets/file_panel.py:1057:41` — widgets/file_panel/selection_menu.py:129
  ```
  btn_copy.set_tooltip_text(t("widgets/file_panel.py:1057:41"))
  ```
- `widgets/file_panel.py:1058:40` — widgets/file_panel/selection_menu.py:131
  ```
  btn_cut.set_tooltip_text(t("widgets/file_panel.py:1058:40"))
  ```
- `widgets/file_panel.py:1063:47` — widgets/file_panel/selection_menu.py:135
  ```
  btn_paste = Gtk.Button(icon_name="edit-paste-symbolic", tooltip_text=tf("widgets/file_panel.py:1063:47", self.clipboard_action)); btn_paste.set_halign(Gtk.Align.FILL); btn_paste.add_css_class("flat");
  ```
- `widgets/file_panel.py:1064:45` — widgets/file_panel/selection_menu.py:138
  ```
  btn_copy_dir.set_tooltip_text(t("widgets/file_panel.py:1064:45"))
  ```
- `widgets/file_panel.py:1065:44` — widgets/file_panel/selection_menu.py:140
  ```
  btn_cut_dir.set_tooltip_text(t("widgets/file_panel.py:1065:44"))
  ```
- `widgets/file_panel.py:1070:45` — widgets/file_panel/selection_menu.py:146
  ```
  btn_new_here.set_tooltip_text(t("widgets/file_panel.py:1070:45"))
  ```
- `widgets/file_panel.py:1073:48` — widgets/file_panel/selection_menu.py:150
  ```
  btn_import_here.set_tooltip_text(t("widgets/file_panel.py:1073:48"))
  ```
- `widgets/file_panel.py:1076:39` — widgets/file_panel/selection_menu.py:154
  ```
  btn_rename.set_tooltip_text(t("widgets/file_panel.py:1076:39"))
  ```
- `widgets/file_panel.py:1077:39` — widgets/file_panel/selection_menu.py:156
  ```
  btn_delete.set_tooltip_text(t("widgets/file_panel.py:1077:39"))
  ```

## widgets/html_content_editor_widget.py (2 clé(s))

- `widgets/html_content_editor_widget.py:226:41` — widgets/html_content_editor_widget.py:226
  ```
  attrs_btn.set_tooltip_text(tf("widgets/html_content_editor_widget.py:226:41", len(node.attrs)) if node.attrs else "Attributs")
  ```

## widgets/html_editor_widget.py (1 clé(s))


## widgets/js_builder_dialog.py (8 clé(s))

- `widgets/js_builder_dialog.py:152:43` — widgets/js_builder_dialog.py:150
  ```
  self._status_label.set_label(tf("widgets/js_builder_dialog.py:152:43", exc))
  ```
- `widgets/js_builder_dialog.py:194:26` — widgets/js_builder_dialog.py:192
  ```
  label = tf("widgets/js_builder_dialog.py:194:26", cls.name) + (f" extends {cls.extends}" if cls.extends else "")
  ```
- `widgets/js_builder_dialog.py:259:39` — widgets/js_builder_dialog.py:257
  ```
  status_lbl.set_label(tf("widgets/js_builder_dialog.py:259:39", exc))
  ```
- `widgets/js_builder_dialog.py:331:39` — widgets/js_builder_dialog.py:329
  ```
  status_lbl.set_label(tf("widgets/js_builder_dialog.py:331:39", exc))
  ```
- `widgets/js_builder_dialog.py:360:18` — widgets/js_builder_dialog.py:358
  ```
  title = tf("widgets/js_builder_dialog.py:360:18", cls.name) + (f" extends {cls.extends}" if cls.extends else "")
  ```
- `widgets/js_builder_dialog.py:460:18` — widgets/js_builder_dialog.py:458
  ```
  title = tf("widgets/js_builder_dialog.py:460:18", fn.name)
  ```
- `widgets/js_builder_dialog.py:502:39` — widgets/js_builder_dialog.py:498
  ```
  status_lbl.set_label(tf("widgets/js_builder_dialog.py:502:39", type(exc).__name__, exc))
  ```

## widgets/language_dialog.py (6 clé(s))

- `i18n_dialog.py:0:0` — widgets/language_dialog.py:40
  ```
  enable_window_controls(self, t("i18n_dialog.py:0:0"))  # "🌐 Langue"
  ```
- `i18n_dialog.py:0:1` — widgets/language_dialog.py:52
  ```
  root.append(Gtk.Label(label=t("i18n_dialog.py:0:1"), xalign=0))  # "Choisissez la langue de l'interface :"
  ```
- `i18n_dialog.py:0:2` — widgets/language_dialog.py:75
  ```
  btn_apply.set_tooltip_text(t("i18n_dialog.py:0:2"))
  ```
- `i18n_dialog.py:0:3` — widgets/language_dialog.py:93
  ```
  self.status_line.set_label(t("i18n_dialog.py:0:3"))  # "⚠️ Choisissez une langue."
  ```
- `i18n_dialog.py:0:4` — widgets/language_dialog.py:96
  ```
  self.status_line.set_label(t("i18n_dialog.py:0:4"))  # "Cette langue est déjà active."
  ```
- `i18n_dialog.py:0:5` — widgets/language_dialog.py:101
  ```
  self.status_line.set_label(t("i18n_dialog.py:0:5"))  # "✅ Langue appliquée."
  ```

## widgets/live_web_editor.py (1 clé(s))


## widgets/logic_editor_widget.py (12 clé(s))

- `widgets/logic_editor_widget.py:109:43` — widgets/logic_editor_widget.py:250
  ```
  header.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:109:43")))
  ```
- `widgets/logic_editor_widget.py:112:43` — widgets/logic_editor_widget.py:253
  ```
  header.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:112:43")))
  ```
- `widgets/logic_editor_widget.py:118:43` — widgets/logic_editor_widget.py:263
  ```
  header.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:118:43")))
  ```
- `widgets/logic_editor_widget.py:124:43` — widgets/logic_editor_widget.py:313
  ```
  header.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:124:43")))
  ```
- `widgets/logic_editor_widget.py:128:37` — widgets/logic_editor_widget.py:331
  ```
  up_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:128:37"))
  ```
- `widgets/logic_editor_widget.py:132:39` — widgets/logic_editor_widget.py:335
  ```
  down_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:132:39"))
  ```
- `widgets/logic_editor_widget.py:136:38` — widgets/logic_editor_widget.py:339
  ```
  del_btn.set_tooltip_text(t("widgets/logic_editor_widget.py:136:38"))
  ```
- `widgets/logic_editor_widget.py:152:52` — widgets/logic_editor_widget.py:363
  ```
  wrapper.append(Gtk.Label(label=t("widgets/logic_editor_widget.py:152:52"), xalign=0))
  ```
- `widgets/logic_editor_widget.py:154:43` — widgets/logic_editor_widget.py:366
  ```
  rm.set_tooltip_text(t("widgets/logic_editor_widget.py:154:43"))
  ```
- `widgets/logic_editor_widget.py:163:37` — widgets/logic_editor_widget.py:410
  ```
  rm.set_tooltip_text(t("widgets/logic_editor_widget.py:163:37"))
  ```
- `widgets/logic_editor_widget.py:204:36` — widgets/logic_editor_widget.py:574
  ```
  btn = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text=t("widgets/logic_editor_widget.py:204:36"))
  ```
- `widgets/logic_editor_widget.py:268:36` — widgets/logic_editor_widget.py:1047
  ```
  btn = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text=t("widgets/logic_editor_widget.py:268:36"))
  ```

## widgets/logic_module_dialog.py (8 clé(s))

- `widgets/logic_module_dialog.py:184:43` — widgets/logic_module_dialog.py:182
  ```
  self._status_label.set_label(tf("widgets/logic_module_dialog.py:184:43", type(exc).__name__, exc))
  ```
- `widgets/logic_module_dialog.py:310:39` — widgets/logic_module_dialog.py:307
  ```
  status_lbl.set_label(tf("widgets/logic_module_dialog.py:310:39", type(exc).__name__, exc))
  ```
- `widgets/logic_module_dialog.py:387:39` — widgets/logic_module_dialog.py:384
  ```
  status_lbl.set_label(tf("widgets/logic_module_dialog.py:387:39", type(exc).__name__, exc))
  ```
- `widgets/logic_module_dialog.py:542:18` — widgets/logic_module_dialog.py:539
  ```
  title = tf("widgets/logic_module_dialog.py:542:18", fn.name) if not fn.class_name else f"🧬 Logique — {fn.class_name}.{fn.name}"
  ```
- `widgets/logic_module_dialog.py:600:39` — widgets/logic_module_dialog.py:596
  ```
  status_lbl.set_label(tf("widgets/logic_module_dialog.py:600:39", type(exc).__name__, exc))
  ```

## widgets/native_cpp_builder_dialog.py (9 clé(s))

- `widgets/native_cpp_builder_dialog.py:140:43` — widgets/native_cpp_builder_dialog.py:140
  ```
  self._status_label.set_label(tf("widgets/native_cpp_builder_dialog.py:140:43", exc))
  ```
- `widgets/native_cpp_builder_dialog.py:344:39` — widgets/native_cpp_builder_dialog.py:341
  ```
  status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:344:39", exc))
  ```
- `widgets/native_cpp_builder_dialog.py:423:39` — widgets/native_cpp_builder_dialog.py:420
  ```
  status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:423:39", exc))
  ```
- `widgets/native_cpp_builder_dialog.py:581:39` — widgets/native_cpp_builder_dialog.py:575
  ```
  status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:581:39", type(exc).__name__, exc))
  ```
- `widgets/native_cpp_builder_dialog.py:672:18` — widgets/native_cpp_builder_dialog.py:666
  ```
  title = tf("widgets/native_cpp_builder_dialog.py:672:18", fn.name)
  ```
- `widgets/native_cpp_builder_dialog.py:735:39` — widgets/native_cpp_builder_dialog.py:727
  ```
  status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:735:39", type(exc).__name__, exc))
  ```

## widgets/native_editor_widget.py (1 clé(s))

- `widgets/native_editor_widget.py:380:23` — widgets/native_editor_widget.py:379
  ```
  case.label = tf("widgets/native_editor_widget.py:380:23", value) if value else "case 0"
  ```

## widgets/ontology_graph_widget.py (6 clé(s))


## widgets/partition_picker_row.py (7 clé(s))

- `widgets/partition_picker_row.py:25:41` — widgets/partition_picker_row.py:27
  ```
  self.entry.set_placeholder_text(t("widgets/partition_picker_row.py:25:41"))
  ```
- `widgets/partition_picker_row.py:30:36` — widgets/partition_picker_row.py:32
  ```
  btn_clear.set_tooltip_text(t("widgets/partition_picker_row.py:30:36"))
  ```
- `widgets/partition_picker_row.py:36:35` — widgets/partition_picker_row.py:38
  ```
  btn_scan.set_tooltip_text(t("widgets/partition_picker_row.py:36:35"))
  ```
- `widgets/partition_picker_row.py:55:24` — widgets/partition_picker_row.py:59
  ```
  self.set_title(t("widgets/partition_picker_row.py:55:24"))
  ```
- `widgets/partition_picker_row.py:74:39` — widgets/partition_picker_row.py:88
  ```
  btn_rescan.set_tooltip_text(t("widgets/partition_picker_row.py:74:39"))
  ```
- `widgets/partition_picker_row.py:97:39` — widgets/partition_picker_row.py:127
  ```
  row_loading = Adw.ActionRow(title=t("widgets/partition_picker_row.py:97:39"))
  ```
- `widgets/partition_picker_row.py:97:39` — widgets/partition_picker_row.py:151
  ```
  row = Adw.ActionRow(title=t("widgets/partition_picker_row.py:97:39"))
  ```

## widgets/plugin_connections_dialog.py (2 clé(s))

- `widgets/plugin_connections_dialog.py:89:27` — widgets/plugin_connections_dialog.py:89
  ```
  self._show_toast(tf("widgets/plugin_connections_dialog.py:89:27", ip))
  ```
- `widgets/plugin_connections_dialog.py:94:27` — widgets/plugin_connections_dialog.py:94
  ```
  self._show_toast(tf("widgets/plugin_connections_dialog.py:94:27", ip))
  ```

## widgets/project_dashboard.py (24 clé(s))

- `widgets/project_dashboard.py:keys:filter_images_png` — widgets/project_dashboard.py:1468
  ```
  png_filter.set_name(t("widgets/project_dashboard.py:keys:filter_images_png"))
  ```
- `widgets/project_dashboard.py:1292:34` — widgets/project_dashboard.py:1540
  ```
  tv.get_buffer().set_text(t("widgets/project_dashboard.py:1292:34").join(lines))
  ```
- `widgets/project_dashboard.py:1308:40` — widgets/project_dashboard.py:1558
  ```
  apps_lbl = Gtk.Label(label=t("widgets/project_dashboard.py:1308:40") + ", ".join(stats["django_apps"]))
  ```
- `widgets/project_dashboard.py:1465:49` — widgets/project_dashboard.py:1713
  ```
  self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1465:49")))
  ```
- `widgets/project_dashboard.py:1472:49` — widgets/project_dashboard.py:1723
  ```
  self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1472:49")))
  ```
- `widgets/project_dashboard.py:1490:49` — widgets/project_dashboard.py:1740
  ```
  self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1490:49")))
  ```
- `widgets/project_dashboard.py:1492:49` — widgets/project_dashboard.py:1742
  ```
  self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1492:49")))
  ```
- `widgets/project_dashboard.py:1494:49` — widgets/project_dashboard.py:1744
  ```
  self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1494:49")))
  ```
- `widgets/project_dashboard.py:1521:26` — widgets/project_dashboard.py:1852
  ```
  ax.set_title(t("widgets/project_dashboard.py:1521:26"))
  ```
- `widgets/project_dashboard.py:1548:26` — widgets/project_dashboard.py:1877
  ```
  ax.set_title(t("widgets/project_dashboard.py:1548:26"))
  ```
- `widgets/project_dashboard.py:1574:26` — widgets/project_dashboard.py:1901
  ```
  ax.set_title(t("widgets/project_dashboard.py:1574:26"))
  ```
- `widgets/project_dashboard.py:1665:27` — widgets/project_dashboard.py:1997
  ```
  ax.set_title(tf("widgets/project_dashboard.py:1665:27", n, graph.number_of_edges()), fontsize=13)
  ```
- `widgets/project_dashboard.py:1796:68` — widgets/project_dashboard.py:2141
  ```
  btn_out = Gtk.Button( icon_name="zoom-out-symbolic"); btn_out.set_tooltip_text(t("widgets/project_dashboard.py:1796:68"))
  ```
- `widgets/project_dashboard.py:1798:66` — widgets/project_dashboard.py:2143
  ```
  btn_in = Gtk.Button( icon_name="zoom-in-symbolic"); btn_in.set_tooltip_text(t("widgets/project_dashboard.py:1798:66"))
  ```
- `widgets/project_dashboard.py:1800:76` — widgets/project_dashboard.py:2145
  ```
  btn_reset = Gtk.Button( icon_name="edit-undo-symbolic"); btn_reset.set_tooltip_text(t("widgets/project_dashboard.py:1800:76"))
  ```
- `widgets/project_dashboard.py:1805:32` — widgets/project_dashboard.py:2150
  ```
  hint = Gtk.Label(label=t("widgets/project_dashboard.py:1805:32"))
  ```

## widgets/prompt_manager_dialog.py (14 clé(s))

- `widgets/prompt_manager_dialog.py:35:33` — widgets/prompt_manager_dialog.py:36
  ```
  badge = Gtk.Label(label=t("widgets/prompt_manager_dialog.py:35:33") if self.prompt["is_default"] else "PERSONNALISÉ")
  ```
- `widgets/prompt_manager_dialog.py:59:41` — widgets/prompt_manager_dialog.py:60
  ```
  btn_delete.set_tooltip_text(t("widgets/prompt_manager_dialog.py:59:41"))
  ```
- `widgets/prompt_manager_dialog.py:62:41` — widgets/prompt_manager_dialog.py:63
  ```
  btn_delete.set_tooltip_text(t("widgets/prompt_manager_dialog.py:62:41"))
  ```
- `widgets/prompt_manager_dialog.py:143:32` — widgets/prompt_manager_dialog.py:145
  ```
  super().__init__(title=t("widgets/prompt_manager_dialog.py:143:32"))
  ```
- `widgets/prompt_manager_dialog.py:161:36` — widgets/prompt_manager_dialog.py:176
  ```
  btn_add.set_tooltip_text(t("widgets/prompt_manager_dialog.py:161:36"))
  ```
- `widgets/prompt_manager_dialog.py:164:75` — widgets/prompt_manager_dialog.py:179
  ```
  btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic"); btn_refresh.set_tooltip_text(t("widgets/prompt_manager_dialog.py:164:75"))
  ```

## widgets/readme_builder_dialog.py (1 clé(s))

- `widgets/readme_builder_dialog.py:775:48` — widgets/readme_builder_dialog.py:773
  ```
  self._save_status_label.set_label(tf("widgets/readme_builder_dialog.py:775:48", rel))
  ```

## widgets/selinux_dialog.py (1 clé(s))


## widgets/settings_dialog.py (77 clé(s))

- `widgets/settings_dialog.py:26:44` — widgets/settings_dialog.py:32
  ```
  _title = t("widgets/settings_dialog.py:26:44")
  ```
- `widgets/settings_dialog.py:900:1` — widgets/settings_dialog.py:69
  ```
  title=t("widgets/settings_dialog.py:900:1"),
  ```
- `widgets/settings_dialog.py:900:2` — widgets/settings_dialog.py:70
  ```
  description=t("widgets/settings_dialog.py:900:2"),
  ```
- `widgets/settings_dialog.py:900:3` — widgets/settings_dialog.py:74
  ```
  title=t("widgets/settings_dialog.py:900:3"),
  ```
- `widgets/settings_dialog.py:900:4` — widgets/settings_dialog.py:75
  ```
  subtitle=t("widgets/settings_dialog.py:900:4"),
  ```
- `widgets/settings_dialog.py:29:42` — widgets/settings_dialog.py:87
  ```
  grp = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:29:42")); page.add(grp)
  ```
- `widgets/settings_dialog.py:33:46` — widgets/settings_dialog.py:91
  ```
  grp_ext = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:33:46")); page.add(grp_ext)
  ```
- `widgets/settings_dialog.py:44:46` — widgets/settings_dialog.py:102
  ```
  fournisseur_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:44:46"))
  ```
- `widgets/settings_dialog.py:47:38` — widgets/settings_dialog.py:105
  ```
  url_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:47:38")); url_row.set_text(url_actuelle)
  ```
- `widgets/settings_dialog.py:48:41` — widgets/settings_dialog.py:106
  ```
  modele_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:48:41")); modele_row.set_text(str(config.get("llama_modele_externe", "")))
  ```
- `widgets/settings_dialog.py:49:46` — widgets/settings_dialog.py:107
  ```
  cle_row = Adw.PasswordEntryRow(title=t("widgets/settings_dialog.py:49:46")); cle_row.set_text(str(config.get("llama_cle_api", "")))
  ```
- `widgets/settings_dialog.py:58:48` — widgets/settings_dialog.py:116
  ```
  grp_ports = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:58:48")); page.add(grp_ports)
  ```
- `widgets/settings_dialog.py:59:41` — widgets/settings_dialog.py:117
  ```
  auto_port = Adw.SwitchRow(title=t("widgets/settings_dialog.py:59:41")); auto_port.set_active(config.get("auto_find_free_port", True)); self._rows["auto_find_free_port"] = auto_port; grp_ports.add(auto
  ```
- `widgets/settings_dialog.py:62:43` — widgets/settings_dialog.py:120
  ```
  gunicorn_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:62:43")); gunicorn_row.set_text(str(config.get("gunicorn_bind", "0.0.0.0:8000"))); gunicorn_row.set_tooltip_text(t("widgets/settings_dia
  ```
- `widgets/settings_dialog.py:62:172` — widgets/settings_dialog.py:120
  ```
  gunicorn_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:62:43")); gunicorn_row.set_text(str(config.get("gunicorn_bind", "0.0.0.0:8000"))); gunicorn_row.set_tooltip_text(t("widgets/settings_dia
  ```
- `widgets/settings_dialog.py:65:43` — widgets/settings_dialog.py:123
  ```
  grp2 = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:65:43")); page.add(grp2)
  ```
- `widgets/settings_dialog.py:66:46` — widgets/settings_dialog.py:124
  ```
  browser_switch = Adw.SwitchRow(title=t("widgets/settings_dialog.py:66:46")); browser_switch.set_active(config.get("open_browser_on_run", True)); self._rows["open_browser_on_run"] = browser_switch; grp
  ```
- `widgets/settings_dialog.py:67:40` — widgets/settings_dialog.py:125
  ```
  theme_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:67:40")); theme_row.set_model(Gtk.StringList.new(["Dark", "Light"])); theme_row.set_selected(0 if config.get("theme", "dark") == "dark" els
  ```
- `widgets/settings_dialog.py:69:48` — widgets/settings_dialog.py:127
  ```
  grp_paths = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:69:48")); page.add(grp_paths)
  ```
- `widgets/settings_dialog.py:70:44` — widgets/settings_dialog.py:128
  ```
  log_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:70:44"), subtitle=t("widgets/settings_dialog.py:70:72"), initial_value=config.get("log_file_path", DEFAULT_CONFIG["log_file_path"]), fi
  ```
- `widgets/settings_dialog.py:70:72` — widgets/settings_dialog.py:128
  ```
  log_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:70:44"), subtitle=t("widgets/settings_dialog.py:70:72"), initial_value=config.get("log_file_path", DEFAULT_CONFIG["log_file_path"]), fi
  ```
- `widgets/settings_dialog.py:72:43` — widgets/settings_dialog.py:130
  ```
  db_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:72:43"), subtitle=t("widgets/settings_dialog.py:72:77"), initial_value=config.get("db_path", DEFAULT_CONFIG["db_path"]), filename="gykha
  ```
- `widgets/settings_dialog.py:72:77` — widgets/settings_dialog.py:130
  ```
  db_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:72:43"), subtitle=t("widgets/settings_dialog.py:72:77"), initial_value=config.get("db_path", DEFAULT_CONFIG["db_path"]), filename="gykha
  ```
- `widgets/settings_dialog.py:75:45` — widgets/settings_dialog.py:137
  ```
  grp_pg = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:75:45"))
  ```
- `widgets/settings_dialog.py:77:50` — widgets/settings_dialog.py:139
  ```
  pg_device_row = PartitionPickerRow(title=t("widgets/settings_dialog.py:77:50"), subtitle=t("widgets/settings_dialog.py:77:103"), initial_value=config.get("pg_device", ""))
  ```
- `widgets/settings_dialog.py:77:103` — widgets/settings_dialog.py:139
  ```
  pg_device_row = PartitionPickerRow(title=t("widgets/settings_dialog.py:77:50"), subtitle=t("widgets/settings_dialog.py:77:103"), initial_value=config.get("pg_device", ""))
  ```
- `widgets/settings_dialog.py:83:39` — widgets/settings_dialog.py:145
  ```
  bind_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:83:39"))
  ```
- `widgets/settings_dialog.py:89:50` — widgets/settings_dialog.py:151
  ```
  grp_pg_repl = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:89:50"))
  ```
- `widgets/settings_dialog.py:102:48` — widgets/settings_dialog.py:164
  ```
  grp_redis = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:102:48"))
  ```
- `widgets/settings_dialog.py:104:45` — widgets/settings_dialog.py:166
  ```
  redis_mode_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:104:45"))
  ```
- `widgets/settings_dialog.py:110:43` — widgets/settings_dialog.py:172
  ```
  persist_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:110:43")); persist_row.set_active(config.get("redis_use_persistence", True)); self._rows["redis_use_persistence"] = persist_row; grp_red
  ```
- `widgets/settings_dialog.py:111:46` — widgets/settings_dialog.py:173
  ```
  env_update_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:111:46")); env_update_row.set_active(config.get("redis_update_env", False)); env_update_row.set_subtitle(t("widgets/settings_dialog.p
  ```
- `widgets/settings_dialog.py:111:181` — widgets/settings_dialog.py:173
  ```
  env_update_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:111:46")); env_update_row.set_active(config.get("redis_update_env", False)); env_update_row.set_subtitle(t("widgets/settings_dialog.p
  ```
- `widgets/settings_dialog.py:113:53` — widgets/settings_dialog.py:175
  ```
  grp_redis_repl = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:113:53"))
  ```
- `widgets/settings_dialog.py:123:48` — widgets/settings_dialog.py:185
  ```
  grp_nfs_s = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:123:48"))
  ```
- `widgets/settings_dialog.py:125:45` — widgets/settings_dialog.py:187
  ```
  nfs_s_mode_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:125:45"))
  ```
- `widgets/settings_dialog.py:132:48` — widgets/settings_dialog.py:194
  ```
  grp_nfs_c = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:132:48"))
  ```
- `widgets/settings_dialog.py:137:51` — widgets/settings_dialog.py:199
  ```
  grp_nfs_repl = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:137:51"))
  ```
- `widgets/settings_dialog.py:148:46` — widgets/settings_dialog.py:210
  ```
  grp_ssh = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:148:46"))
  ```
- `widgets/settings_dialog.py:153:47` — widgets/settings_dialog.py:215
  ```
  grp_venv = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:153:47"))
  ```
- `widgets/settings_dialog.py:158:48` — widgets/settings_dialog.py:220
  ```
  grp_about = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:158:48")); page.add(grp_about)
  ```
- `widgets/settings_dialog.py:159:43` — widgets/settings_dialog.py:221
  ```
  version_row = Adw.ActionRow(title=t("widgets/settings_dialog.py:159:43"), subtitle=tf("widgets/settings_dialog.py:160:93", VERSION)); version_row.set_icon_name("dialog-information-symbolic"); grp_abou
  ```
- `widgets/settings_dialog.py:160:93` — widgets/settings_dialog.py:221
  ```
  version_row = Adw.ActionRow(title=t("widgets/settings_dialog.py:159:43"), subtitle=tf("widgets/settings_dialog.py:160:93", VERSION)); version_row.set_icon_name("dialog-information-symbolic"); grp_abou
  ```
- `widgets/settings_dialog.py:lang:group_title` — widgets/settings_dialog.py:224
  ```
  grp_lang = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:lang:group_title")); page.add(grp_lang)
  ```
- `widgets/settings_dialog.py:lang:row_title` — widgets/settings_dialog.py:228
  ```
  title=t("widgets/settings_dialog.py:lang:row_title"),
  ```
- `widgets/settings_dialog.py:lang:change_btn` — widgets/settings_dialog.py:233
  ```
  btn_lang.set_tooltip_text(t("widgets/settings_dialog.py:lang:change_btn"))
  ```
- `widgets/settings_dialog.py:162:46` — widgets/settings_dialog.py:240
  ```
  grp_stt = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:162:46"))
  ```
- `widgets/settings_dialog.py:165:45` — widgets/settings_dialog.py:243
  ```
  stt_engine_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:165:45"))
  ```
- `widgets/settings_dialog.py:166:37` — widgets/settings_dialog.py:244
  ```
  stt_engine_row.set_subtitle(t("widgets/settings_dialog.py:166:37"))
  ```
- `widgets/settings_dialog.py:174:43` — widgets/settings_dialog.py:252
  ```
  stt_lang_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:174:43"))
  ```
- `widgets/settings_dialog.py:176:39` — widgets/settings_dialog.py:254
  ```
  stt_lang_row.set_tooltip_text(t("widgets/settings_dialog.py:176:39"))
  ```
- `widgets/settings_dialog.py:180:47` — widgets/settings_dialog.py:258
  ```
  stt_enabled_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:180:47"))
  ```
- `widgets/settings_dialog.py:186:45` — widgets/settings_dialog.py:264
  ```
  sphinx_dir_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:186:45"))
  ```
- `widgets/settings_dialog.py:188:41` — widgets/settings_dialog.py:266
  ```
  sphinx_dir_row.set_tooltip_text(t("widgets/settings_dialog.py:188:41"))
  ```
- `widgets/settings_dialog.py:190:41` — widgets/settings_dialog.py:268
  ```
  btn_sphinx_dir.set_tooltip_text(t("widgets/settings_dialog.py:190:41"))
  ```
- `widgets/settings_dialog.py:191:75` — widgets/settings_dialog.py:269
  ```
  btn_sphinx_dir.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:191:75")).select_folder(
  ```
- `widgets/settings_dialog.py:197:44` — widgets/settings_dialog.py:275
  ```
  sphinx_lm_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:197:44"))
  ```
- `widgets/settings_dialog.py:200:40` — widgets/settings_dialog.py:278
  ```
  btn_sphinx_lm.set_tooltip_text(t("widgets/settings_dialog.py:200:40"))
  ```
- `widgets/settings_dialog.py:201:74` — widgets/settings_dialog.py:279
  ```
  btn_sphinx_lm.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:201:74")).open(
  ```
- `widgets/settings_dialog.py:207:46` — widgets/settings_dialog.py:285
  ```
  sphinx_dict_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:207:46"))
  ```
- `widgets/settings_dialog.py:209:42` — widgets/settings_dialog.py:287
  ```
  sphinx_dict_row.set_tooltip_text(t("widgets/settings_dialog.py:209:42"))
  ```
- `widgets/settings_dialog.py:211:42` — widgets/settings_dialog.py:289
  ```
  btn_sphinx_dict.set_tooltip_text(t("widgets/settings_dialog.py:211:42"))
  ```
- `widgets/settings_dialog.py:212:76` — widgets/settings_dialog.py:290
  ```
  btn_sphinx_dict.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:212:76")).open(
  ```
- `widgets/settings_dialog.py:219:46` — widgets/settings_dialog.py:297
  ```
  grp_tts = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:219:46"))
  ```
- `widgets/settings_dialog.py:222:44` — widgets/settings_dialog.py:300
  ```
  tts_auto_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:222:44"))
  ```
- `widgets/settings_dialog.py:236:46` — widgets/settings_dialog.py:313
  ```
  whisper_bin_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:236:46"))
  ```
- `widgets/settings_dialog.py:239:42` — widgets/settings_dialog.py:316
  ```
  btn_whisper_bin.set_tooltip_text(t("widgets/settings_dialog.py:239:42"))
  ```
- `widgets/settings_dialog.py:240:76` — widgets/settings_dialog.py:317
  ```
  btn_whisper_bin.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:240:76")).open(
  ```
- `widgets/settings_dialog.py:246:48` — widgets/settings_dialog.py:323
  ```
  whisper_model_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:246:48"))
  ```
- `widgets/settings_dialog.py:249:44` — widgets/settings_dialog.py:326
  ```
  btn_whisper_model.set_tooltip_text(t("widgets/settings_dialog.py:249:44"))
  ```
- `widgets/settings_dialog.py:250:78` — widgets/settings_dialog.py:327
  ```
  btn_whisper_model.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:250:78")).open(
  ```
- `widgets/settings_dialog.py:256:47` — widgets/settings_dialog.py:333
  ```
  whisper_host_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:256:47"))
  ```
- `widgets/settings_dialog.py:261:47` — widgets/settings_dialog.py:338
  ```
  whisper_port_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:261:47"))
  ```
- `widgets/settings_dialog.py:263:43` — widgets/settings_dialog.py:340
  ```
  whisper_port_row.set_tooltip_text(t("widgets/settings_dialog.py:263:43"))
  ```
- `widgets/settings_dialog.py:267:53` — widgets/settings_dialog.py:344
  ```
  whisper_auto_port_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:267:53"))
  ```
- `widgets/settings_dialog.py:268:44` — widgets/settings_dialog.py:345
  ```
  whisper_auto_port_row.set_subtitle(t("widgets/settings_dialog.py:268:44"))
  ```
- `widgets/settings_dialog.py:274:32` — widgets/settings_dialog.py:404
  ```
  btn.set_tooltip_text(t("widgets/settings_dialog.py:274:32"))
  ```

## widgets/system_explorer_dialog.py (2 clé(s))

- `widgets/system_explorer_dialog.py:204:34` — widgets/system_explorer_dialog.py:204
  ```
  self.lbl_file.set_label(tf("widgets/system_explorer_dialog.py:204:34", path, size))
  ```
- `widgets/system_explorer_dialog.py:307:36` — widgets/system_explorer_dialog.py:307
  ```
  self.lbl_st.set_label(tf("widgets/system_explorer_dialog.py:307:36", target))
  ```

## widgets/tab_button.py (1 clé(s))

- `widgets/tab_button.py:43:36` — widgets/tab_button.py:44
  ```
  btn_close.set_tooltip_text(t("widgets/tab_button.py:43:36"))
  ```

## widgets/terminal_panel.py (6 clé(s))

- `widgets/terminal_panel.py:32:39` — widgets/terminal_panel.py:42
  ```
  header.append(Gtk.Label(label=t("widgets/terminal_panel.py:32:39"), css_classes=["terminal-title"]))
  ```
- `widgets/terminal_panel.py:34:40` — widgets/terminal_panel.py:45
  ```
  btn_analyze.set_tooltip_text(t("widgets/terminal_panel.py:34:40"))
  ```
- `widgets/terminal_panel.py:47:59` — widgets/terminal_panel.py:51
  ```
  btn_open_analyzer.set_tooltip_text(t("widgets/terminal_panel.py:47:59"))
  ```
- `widgets/terminal_panel.py:38:40` — widgets/terminal_panel.py:55
  ```
  btn_gen_cmd.set_tooltip_text(t("widgets/terminal_panel.py:38:40"))
  ```
- `widgets/terminal_panel.py:42:38` — widgets/terminal_panel.py:60
  ```
  btn_clear.set_tooltip_text(t("widgets/terminal_panel.py:42:38"))
  ```
- `widgets/terminal_panel.py:78:75` — widgets/terminal_panel.py:101
  ```
  self.cmd_entry = Gtk.Entry(); self.cmd_entry.set_placeholder_text(t("widgets/terminal_panel.py:78:75")); self.cmd_entry.set_hexpand(True); self.cmd_entry.add_css_class("terminal-input"); self.cmd_entr
  ```

## widgets/terms_of_use_dialog.py (2 clé(s))

- `terms_of_use_dialog.py:0:0` — widgets/terms_of_use_dialog.py:35
  ```
  enable_window_controls(self, t("terms_of_use_dialog.py:0:0"))  # "📜 Conditions d'utilisation"
  ```
- `terms_of_use_dialog.py:0:1` — widgets/terms_of_use_dialog.py:45
  ```
  lang_row.append(Gtk.Label(label=t("terms_of_use_dialog.py:0:1"), xalign=0))  # "🌐 Langue du document :"
  ```

## widgets/token_counter.py (9 clé(s))

- `widgets/token_counter.py:58:31` — widgets/token_counter.py:60
  ```
  self.set_tooltip_text(t("widgets/token_counter.py:58:31"))
  ```
- `widgets/token_counter.py:80:33` — widgets/token_counter.py:85
  ```
  title = Gtk.Label(label=t("widgets/token_counter.py:80:33"), xalign=0)
  ```
- `widgets/token_counter.py:99:36` — widgets/token_counter.py:104
  ```
  row.append(Gtk.Label(label=t("widgets/token_counter.py:99:36"), xalign=0))
  ```
- `widgets/token_counter.py:107:38` — widgets/token_counter.py:113
  ```
  btn_reset.set_tooltip_text(t("widgets/token_counter.py:107:38"))
  ```
- `widgets/token_counter.py:159:35` — widgets/token_counter.py:190
  ```
  self.lbl_total.set_label(tf("widgets/token_counter.py:159:35", _format_thousands(data['total_tokens'])))
  ```
- `widgets/token_counter.py:160:36` — widgets/token_counter.py:191
  ```
  self.lbl_prompt.set_label(tf("widgets/token_counter.py:160:36", _format_thousands(data['prompt_tokens'])))
  ```
- `widgets/token_counter.py:161:40` — widgets/token_counter.py:192
  ```
  self.lbl_completion.set_label(tf("widgets/token_counter.py:161:40", _format_thousands(data['completion_tokens'])))
  ```
- `widgets/token_counter.py:162:35` — widgets/token_counter.py:193
  ```
  self.lbl_since.set_label(tf("widgets/token_counter.py:162:35", data['period_start_display']))
  ```
- `widgets/token_counter.py:163:38` — widgets/token_counter.py:194
  ```
  self.lbl_lifetime.set_label(tf("widgets/token_counter.py:163:38", _format_thousands(data['lifetime_total'])))
  ```

## widgets/tor_dir_auth_dialog.py (67 clé(s))

- `widgets/tor_dir_auth_dialog.py:gencert:missing` — widgets/tor_dir_auth_dialog.py:133
  ```
  log_cb(t("widgets/tor_dir_auth_dialog.py:gencert:missing"))
  ```
- `widgets/tor_dir_auth_dialog.py:gencert:tty_fallback_failed` — widgets/tor_dir_auth_dialog.py:238
  ```
  log_cb(t("widgets/tor_dir_auth_dialog.py:gencert:tty_fallback_failed"))
  ```
- `widgets/tor_dir_auth_dialog.py:gencert:ok` — widgets/tor_dir_auth_dialog.py:245
  ```
  log_cb(t("widgets/tor_dir_auth_dialog.py:gencert:ok"))
  ```
- `widgets/tor_dir_auth_dialog.py:export:ok` — widgets/tor_dir_auth_dialog.py:311
  ```
  log_cb(tf("widgets/tor_dir_auth_dialog.py:export:ok", dest_path))
  ```
- `widgets/tor_dir_auth_dialog.py:title` — widgets/tor_dir_auth_dialog.py:330
  ```
  enable_window_controls(self, t("widgets/tor_dir_auth_dialog.py:title"))
  ```
- `widgets/tor_dir_auth_dialog.py:warn` — widgets/tor_dir_auth_dialog.py:345
  ```
  label=t("widgets/tor_dir_auth_dialog.py:warn"),
  ```
- `widgets/tor_dir_auth_dialog.py:status:unknown` — widgets/tor_dir_auth_dialog.py:353
  ```
  label=t("widgets/tor_dir_auth_dialog.py:status:unknown"),
  ```
- `widgets/tor_dir_auth_dialog.py:status:refresh_tip` — widgets/tor_dir_auth_dialog.py:357
  ```
  btn_refresh.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:status:refresh_tip"))
  ```
- `widgets/tor_dir_auth_dialog.py:fp:none` — widgets/tor_dir_auth_dialog.py:365
  ```
  label=t("widgets/tor_dir_auth_dialog.py:fp:none"),
  ```
- `widgets/tor_dir_auth_dialog.py:section:identity` — widgets/tor_dir_auth_dialog.py:374
  ```
  label=t("widgets/tor_dir_auth_dialog.py:section:identity"),
  ```
- `widgets/tor_dir_auth_dialog.py:field:nickname` — widgets/tor_dir_auth_dialog.py:382
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:nickname"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_dir_auth_dialog.py:field:contact` — widgets/tor_dir_auth_dialog.py:388
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:contact"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_dir_auth_dialog.py:field:contact_ph` — widgets/tor_dir_auth_dialog.py:389
  ```
  self.entry_contact = Gtk.Entry(placeholder_text=t("widgets/tor_dir_auth_dialog.py:field:contact_ph"))
  ```
- `widgets/tor_dir_auth_dialog.py:field:orport` — widgets/tor_dir_auth_dialog.py:394
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:orport"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_dir_auth_dialog.py:field:dirport` — widgets/tor_dir_auth_dialog.py:399
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:dirport"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_dir_auth_dialog.py:field:ip` — widgets/tor_dir_auth_dialog.py:404
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:ip"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_dir_auth_dialog.py:field:ip_ph` — widgets/tor_dir_auth_dialog.py:405
  ```
  self.entry_ip = Gtk.Entry(placeholder_text=t("widgets/tor_dir_auth_dialog.py:field:ip_ph"))
  ```
- `widgets/tor_dir_auth_dialog.py:btn:detect_ip` — widgets/tor_dir_auth_dialog.py:409
  ```
  btn_detect_ip.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:detect_ip"))
  ```
- `widgets/tor_dir_auth_dialog.py:section:keys` — widgets/tor_dir_auth_dialog.py:419
  ```
  label=t("widgets/tor_dir_auth_dialog.py:section:keys"),
  ```
- `widgets/tor_dir_auth_dialog.py:keys:explain` — widgets/tor_dir_auth_dialog.py:425
  ```
  label=t("widgets/tor_dir_auth_dialog.py:keys:explain"),
  ```
- `widgets/tor_dir_auth_dialog.py:field:password` — widgets/tor_dir_auth_dialog.py:430
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_dir_auth_dialog.py:field:password"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_dir_auth_dialog.py:btn:genkeys` — widgets/tor_dir_auth_dialog.py:438
  ```
  btn_genkeys.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:genkeys"))
  ```
- `widgets/tor_dir_auth_dialog.py:section:torrc` — widgets/tor_dir_auth_dialog.py:448
  ```
  label=t("widgets/tor_dir_auth_dialog.py:section:torrc"),
  ```
- `widgets/tor_dir_auth_dialog.py:torrc:explain` — widgets/tor_dir_auth_dialog.py:454
  ```
  label=t("widgets/tor_dir_auth_dialog.py:torrc:explain"),
  ```
- `widgets/tor_dir_auth_dialog.py:btn:apply` — widgets/tor_dir_auth_dialog.py:461
  ```
  btn_apply.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:apply"))
  ```
- `widgets/tor_dir_auth_dialog.py:btn:remove` — widgets/tor_dir_auth_dialog.py:465
  ```
  btn_remove.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:remove"))
  ```
- `widgets/tor_dir_auth_dialog.py:section:bootstrap` — widgets/tor_dir_auth_dialog.py:476
  ```
  label=t("widgets/tor_dir_auth_dialog.py:section:bootstrap"),
  ```
- `widgets/tor_dir_auth_dialog.py:bootstrap:explain` — widgets/tor_dir_auth_dialog.py:480
  ```
  label=t("widgets/tor_dir_auth_dialog.py:bootstrap:explain"),
  ```
- `widgets/tor_dir_auth_dialog.py:btn:preview` — widgets/tor_dir_auth_dialog.py:498
  ```
  btn_preview.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:preview"))
  ```
- `widgets/tor_dir_auth_dialog.py:btn:copy_torrc` — widgets/tor_dir_auth_dialog.py:502
  ```
  tooltip_text=t("widgets/tor_dir_auth_dialog.py:btn:copy_torrc"),
  ```
- `widgets/tor_dir_auth_dialog.py:btn:export` — widgets/tor_dir_auth_dialog.py:507
  ```
  btn_export.set_tooltip_text(t("widgets/tor_dir_auth_dialog.py:btn:export"))
  ```
- `widgets/tor_dir_auth_dialog.py:log:title` — widgets/tor_dir_auth_dialog.py:519
  ```
  label=t("widgets/tor_dir_auth_dialog.py:log:title"),
  ```
- `widgets/tor_dir_auth_dialog.py:fp:found` — widgets/tor_dir_auth_dialog.py:553
  ```
  self.lbl_fp.set_text(tf("widgets/tor_dir_auth_dialog.py:fp:found", fp))
  ```
- `widgets/tor_dir_auth_dialog.py:fp:none` — widgets/tor_dir_auth_dialog.py:555
  ```
  self.lbl_fp.set_text(t("widgets/tor_dir_auth_dialog.py:fp:none"))
  ```
- `widgets/tor_dir_auth_dialog.py:status:active` — widgets/tor_dir_auth_dialog.py:577
  ```
  text = t("widgets/tor_dir_auth_dialog.py:status:active")
  ```
- `widgets/tor_dir_auth_dialog.py:status:configured` — widgets/tor_dir_auth_dialog.py:579
  ```
  text = t("widgets/tor_dir_auth_dialog.py:status:configured")
  ```
- `widgets/tor_dir_auth_dialog.py:status:none` — widgets/tor_dir_auth_dialog.py:581
  ```
  text = t("widgets/tor_dir_auth_dialog.py:status:none")
  ```
- `widgets/tor_dir_auth_dialog.py:load:found` — widgets/tor_dir_auth_dialog.py:624
  ```
  self._append_log(t("widgets/tor_dir_auth_dialog.py:load:found"))
  ```
- `widgets/tor_dir_auth_dialog.py:ip:detected` — widgets/tor_dir_auth_dialog.py:649
  ```
  self._append_log(tf("widgets/tor_dir_auth_dialog.py:ip:detected", ip))
  ```
- `widgets/tor_dir_auth_dialog.py:ip:not_found` — widgets/tor_dir_auth_dialog.py:651
  ```
  self._append_log(t("widgets/tor_dir_auth_dialog.py:ip:not_found"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:nickname` — widgets/tor_dir_auth_dialog.py:666
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:nickname"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:password` — widgets/tor_dir_auth_dialog.py:669
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:password"))
  ```
- `widgets/tor_dir_auth_dialog.py:genkeys:start` — widgets/tor_dir_auth_dialog.py:671
  ```
  self._append_log(t("widgets/tor_dir_auth_dialog.py:genkeys:start"))
  ```
- `widgets/tor_dir_auth_dialog.py:genkeys:ok` — widgets/tor_dir_auth_dialog.py:684
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:genkeys:ok"))
  ```
- `widgets/tor_dir_auth_dialog.py:genkeys:fail` — widgets/tor_dir_auth_dialog.py:686
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:genkeys:fail"))
  ```
- `widgets/tor_dir_auth_dialog.py:genkeys:fail` — widgets/tor_dir_auth_dialog.py:690
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:genkeys:fail"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:nickname` — widgets/tor_dir_auth_dialog.py:707
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:nickname"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:ports` — widgets/tor_dir_auth_dialog.py:710
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:ports"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:ip` — widgets/tor_dir_auth_dialog.py:713
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:ip"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:no_fp` — widgets/tor_dir_auth_dialog.py:716
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:no_fp"))
  ```
- `widgets/tor_dir_auth_dialog.py:torrc:applying` — widgets/tor_dir_auth_dialog.py:742
  ```
  self._append_log(t("widgets/tor_dir_auth_dialog.py:torrc:applying"))
  ```
- `widgets/tor_dir_auth_dialog.py:torrc:ok` — widgets/tor_dir_auth_dialog.py:766
  ```
  self._append_log(t("widgets/tor_dir_auth_dialog.py:torrc:ok"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:read_torrc` — widgets/tor_dir_auth_dialog.py:771
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:read_torrc"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:write_torrc` — widgets/tor_dir_auth_dialog.py:773
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:write_torrc"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:restart` — widgets/tor_dir_auth_dialog.py:775
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:restart"))
  ```
- `widgets/tor_dir_auth_dialog.py:torrc:ok` — widgets/tor_dir_auth_dialog.py:779
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:torrc:ok"))
  ```
- `widgets/tor_dir_auth_dialog.py:remove:start` — widgets/tor_dir_auth_dialog.py:788
  ```
  self._append_log(t("widgets/tor_dir_auth_dialog.py:remove:start"))
  ```
- `widgets/tor_dir_auth_dialog.py:remove:ok` — widgets/tor_dir_auth_dialog.py:809
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:remove:ok"))
  ```
- `widgets/tor_dir_auth_dialog.py:copied` — widgets/tor_dir_auth_dialog.py:835
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:copied"))
  ```
- `widgets/tor_dir_auth_dialog.py:err:no_fp` — widgets/tor_dir_auth_dialog.py:839
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:err:no_fp"))
  ```
- `widgets/tor_dir_auth_dialog.py:export:dialog_title` — widgets/tor_dir_auth_dialog.py:842
  ```
  title=t("widgets/tor_dir_auth_dialog.py:export:dialog_title"),
  ```
- `widgets/tor_dir_auth_dialog.py:btn:cancel` — widgets/tor_dir_auth_dialog.py:846
  ```
  dlg.add_button(t("widgets/tor_dir_auth_dialog.py:btn:cancel"), Gtk.ResponseType.CANCEL)
  ```
- `widgets/tor_dir_auth_dialog.py:btn:save` — widgets/tor_dir_auth_dialog.py:847
  ```
  dlg.add_button(t("widgets/tor_dir_auth_dialog.py:btn:save"),   Gtk.ResponseType.ACCEPT)
  ```
- `widgets/tor_dir_auth_dialog.py:export:start` — widgets/tor_dir_auth_dialog.py:863
  ```
  self._append_log(tf("widgets/tor_dir_auth_dialog.py:export:start", dest))
  ```
- `widgets/tor_dir_auth_dialog.py:export:ok` — widgets/tor_dir_auth_dialog.py:875
  ```
  tf("widgets/tor_dir_auth_dialog.py:export:ok", dest) if ok
  ```
- `widgets/tor_dir_auth_dialog.py:export:fail` — widgets/tor_dir_auth_dialog.py:876
  ```
  else t("widgets/tor_dir_auth_dialog.py:export:fail")
  ```
- `widgets/tor_dir_auth_dialog.py:export:fail` — widgets/tor_dir_auth_dialog.py:881
  ```
  self.show_toast(t("widgets/tor_dir_auth_dialog.py:export:fail"))
  ```

## widgets/tor_hidden_service_dialog.py (85 clé(s))

- `widgets/tor_hidden_service_dialog.py:pkexec:fallback` — widgets/tor_hidden_service_dialog.py:97
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:pkexec:fallback"))
  ```
- `widgets/tor_hidden_service_dialog.py:77:19` — widgets/tor_hidden_service_dialog.py:108
  ```
  if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:77:19", TORRC_PATH, proc.stderr.strip()))
  ```
- `widgets/tor_hidden_service_dialog.py:79:19` — widgets/tor_hidden_service_dialog.py:110
  ```
  if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:79:19", TORRC_PATH, e))
  ```
- `widgets/tor_hidden_service_dialog.py:88:19` — widgets/tor_hidden_service_dialog.py:118
  ```
  if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:88:19", TORRC_PATH, proc.stderr.strip()))
  ```
- `widgets/tor_hidden_service_dialog.py:92:19` — widgets/tor_hidden_service_dialog.py:122
  ```
  if log_cb: log_cb(tf("widgets/tor_hidden_service_dialog.py:92:19", TORRC_PATH, e))
  ```
- `widgets/tor_hidden_service_dialog.py:122:16` — widgets/tor_hidden_service_dialog.py:171
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:122:16"))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:1` — widgets/tor_hidden_service_dialog.py:257
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:nginx:1"))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:2` — widgets/tor_hidden_service_dialog.py:292
  ```
  log_cb(tf("widgets/tor_hidden_service_dialog.py:nginx:2", conf_path))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:3` — widgets/tor_hidden_service_dialog.py:311
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:nginx:3"))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:4` — widgets/tor_hidden_service_dialog.py:318
  ```
  log_cb(tf("widgets/tor_hidden_service_dialog.py:nginx:4", nginx_port, len(servers)))
  ```
- `widgets/tor_hidden_service_dialog.py:django:debug_warning` — widgets/tor_hidden_service_dialog.py:339
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:django:debug_warning"))
  ```
- `widgets/tor_hidden_service_dialog.py:django:hosts_warning` — widgets/tor_hidden_service_dialog.py:342
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:django:hosts_warning"))
  ```
- `widgets/tor_hidden_service_dialog.py:export:missing_keys` — widgets/tor_hidden_service_dialog.py:405
  ```
  log_cb(t("widgets/tor_hidden_service_dialog.py:export:missing_keys"))
  ```
- `widgets/tor_hidden_service_dialog.py:export:ok` — widgets/tor_hidden_service_dialog.py:410
  ```
  log_cb(tf("widgets/tor_hidden_service_dialog.py:export:ok", dest_path))
  ```
- `widgets/tor_hidden_service_dialog.py:import:ok` — widgets/tor_hidden_service_dialog.py:444
  ```
  log_cb(tf("widgets/tor_hidden_service_dialog.py:import:ok", hs_dir))
  ```
- `widgets/tor_hidden_service_dialog.py:182:31` — widgets/tor_hidden_service_dialog.py:500
  ```
  enable_window_controls(self, t("widgets/tor_hidden_service_dialog.py:182:31"))
  ```
- `widgets/tor_hidden_service_dialog.py:pkg:tor_missing` — widgets/tor_hidden_service_dialog.py:513
  ```
  label=t("widgets/tor_hidden_service_dialog.py:pkg:tor_missing"),
  ```
- `widgets/tor_hidden_service_dialog.py:pkg:nginx_missing` — widgets/tor_hidden_service_dialog.py:518
  ```
  label=t("widgets/tor_hidden_service_dialog.py:pkg:nginx_missing"),
  ```
- `widgets/tor_hidden_service_dialog.py:202:43` — widgets/tor_hidden_service_dialog.py:524
  ```
  self.lbl_status = Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:202:43"), css_classes=["heading"])
  ```
- `widgets/tor_hidden_service_dialog.py:204:45` — widgets/tor_hidden_service_dialog.py:526
  ```
  btn_refresh_status.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:204:45"))
  ```
- `widgets/tor_hidden_service_dialog.py:213:37` — widgets/tor_hidden_service_dialog.py:535
  ```
  root.append(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:213:37"), css_classes=["heading"], xalign=0))
  ```
- `widgets/tor_hidden_service_dialog.py:219:37` — widgets/tor_hidden_service_dialog.py:541
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:219:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:220:54` — widgets/tor_hidden_service_dialog.py:542
  ```
  self.entry_name = Gtk.Entry(placeholder_text=t("widgets/tor_hidden_service_dialog.py:220:54"))
  ```
- `widgets/tor_hidden_service_dialog.py:225:37` — widgets/tor_hidden_service_dialog.py:547
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:225:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:target:0` — widgets/tor_hidden_service_dialog.py:549
  ```
  t("widgets/tor_hidden_service_dialog.py:target:0"),
  ```
- `widgets/tor_hidden_service_dialog.py:target:1` — widgets/tor_hidden_service_dialog.py:550
  ```
  t("widgets/tor_hidden_service_dialog.py:target:1"),
  ```
- `widgets/tor_hidden_service_dialog.py:target:2` — widgets/tor_hidden_service_dialog.py:551
  ```
  t("widgets/tor_hidden_service_dialog.py:target:2"),
  ```
- `widgets/tor_hidden_service_dialog.py:target:3` — widgets/tor_hidden_service_dialog.py:552
  ```
  t("widgets/tor_hidden_service_dialog.py:target:3"),
  ```
- `widgets/tor_hidden_service_dialog.py:235:37` — widgets/tor_hidden_service_dialog.py:558
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:235:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:238:42` — widgets/tor_hidden_service_dialog.py:562
  ```
  btn_fill_port.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:238:42"))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:hint` — widgets/tor_hidden_service_dialog.py:568
  ```
  label=t("widgets/tor_hidden_service_dialog.py:nginx:hint"),
  ```
- `widgets/tor_hidden_service_dialog.py:243:37` — widgets/tor_hidden_service_dialog.py:574
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:243:37"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:dos:title` — widgets/tor_hidden_service_dialog.py:582
  ```
  self.lbl_dos_title = Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:title"), css_classes=["heading"], xalign=0)
  ```
- `widgets/tor_hidden_service_dialog.py:dos:explain` — widgets/tor_hidden_service_dialog.py:587
  ```
  label=t("widgets/tor_hidden_service_dialog.py:dos:explain"),
  ```
- `widgets/tor_hidden_service_dialog.py:dos:enable` — widgets/tor_hidden_service_dialog.py:593
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:enable"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:dos:rate` — widgets/tor_hidden_service_dialog.py:597
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:rate"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:dos:burst` — widgets/tor_hidden_service_dialog.py:603
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:dos:burst"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_hidden_service_dialog.py:248:39` — widgets/tor_hidden_service_dialog.py:613
  ```
  btn_create.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:248:39"))
  ```
- `widgets/tor_hidden_service_dialog.py:258:44` — widgets/tor_hidden_service_dialog.py:623
  ```
  list_header.append(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:258:44"), css_classes=["heading"], xalign=0))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_tip` — widgets/tor_hidden_service_dialog.py:627
  ```
  btn_import.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:keys:import_tip"))
  ```
- `widgets/tor_hidden_service_dialog.py:261:42` — widgets/tor_hidden_service_dialog.py:632
  ```
  btn_reload_list.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:261:42"))
  ```
- `widgets/tor_hidden_service_dialog.py:276:37` — widgets/tor_hidden_service_dialog.py:647
  ```
  root.append(Gtk.Label(label=t("widgets/tor_hidden_service_dialog.py:276:37"), xalign=0, css_classes=["dim-label"]))
  ```
- `widgets/tor_hidden_service_dialog.py:onion:ssl_443_hint` — widgets/tor_hidden_service_dialog.py:690
  ```
  self._append_log(t("widgets/tor_hidden_service_dialog.py:onion:ssl_443_hint"))
  ```
- `widgets/tor_hidden_service_dialog.py:318:29` — widgets/tor_hidden_service_dialog.py:699
  ```
  self._append_log(t("widgets/tor_hidden_service_dialog.py:318:29"))
  ```
- `widgets/tor_hidden_service_dialog.py:332:20` — widgets/tor_hidden_service_dialog.py:713
  ```
  text = t("widgets/tor_hidden_service_dialog.py:332:20") if active else tf("widgets/tor_hidden_service_dialog.py:332:inactive", status or "inactif")
  ```
- `widgets/tor_hidden_service_dialog.py:332:inactive` — widgets/tor_hidden_service_dialog.py:713
  ```
  text = t("widgets/tor_hidden_service_dialog.py:332:20") if active else tf("widgets/tor_hidden_service_dialog.py:332:inactive", status or "inactif")
  ```
- `widgets/tor_hidden_service_dialog.py:370:29` — widgets/tor_hidden_service_dialog.py:751
  ```
  self.show_toast(t("widgets/tor_hidden_service_dialog.py:370:29"))
  ```
- `widgets/tor_hidden_service_dialog.py:377:31` — widgets/tor_hidden_service_dialog.py:761
  ```
  self.show_toast(t("widgets/tor_hidden_service_dialog.py:377:31"))
  ```
- `widgets/tor_hidden_service_dialog.py:380:29` — widgets/tor_hidden_service_dialog.py:775
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:380:29", slug, local_port, onion_port))
  ```
- `widgets/tor_hidden_service_dialog.py:pkg:nginx_missing_toast` — widgets/tor_hidden_service_dialog.py:783
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:pkg:nginx_missing_toast")))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:5` — widgets/tor_hidden_service_dialog.py:786
  ```
  self._append_log(t("widgets/tor_hidden_service_dialog.py:nginx:5"))
  ```
- `widgets/tor_hidden_service_dialog.py:nginx:6` — widgets/tor_hidden_service_dialog.py:794
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:nginx:6")))
  ```
- `widgets/tor_hidden_service_dialog.py:385:57` — widgets/tor_hidden_service_dialog.py:799
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:385:57")))
  ```
- `widgets/tor_hidden_service_dialog.py:387:32` — widgets/tor_hidden_service_dialog.py:801
  ```
  self._append_log(t("widgets/tor_hidden_service_dialog.py:387:32"))
  ```
- `widgets/tor_hidden_service_dialog.py:388:54` — widgets/tor_hidden_service_dialog.py:802
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/tor_hidden_service_dialog.py:388:54", slug_used)))
  ```
- `widgets/tor_hidden_service_dialog.py:onion:found` — widgets/tor_hidden_service_dialog.py:806
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:onion:found", slug_used, addr))
  ```
- `widgets/tor_hidden_service_dialog.py:394:37` — widgets/tor_hidden_service_dialog.py:808
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:394:37", slug_used))
  ```
- `widgets/tor_hidden_service_dialog.py:409:41` — widgets/tor_hidden_service_dialog.py:822
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:409:41", name))
  ```
- `widgets/tor_hidden_service_dialog.py:419:29` — widgets/tor_hidden_service_dialog.py:832
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:419:29", name))
  ```
- `widgets/tor_hidden_service_dialog.py:432:54` — widgets/tor_hidden_service_dialog.py:845
  ```
  GLib.idle_add(lambda: self.show_toast(tf("widgets/tor_hidden_service_dialog.py:432:54", name)))
  ```
- `widgets/tor_hidden_service_dialog.py:458:23` — widgets/tor_hidden_service_dialog.py:871
  ```
  label=t("widgets/tor_hidden_service_dialog.py:458:23"),
  ```
- `widgets/tor_hidden_service_dialog.py:473:42` — widgets/tor_hidden_service_dialog.py:886
  ```
  btn_refresh.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:473:42"))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:export_tip` — widgets/tor_hidden_service_dialog.py:891
  ```
  btn_export.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:keys:export_tip"))
  ```
- `widgets/tor_hidden_service_dialog.py:478:38` — widgets/tor_hidden_service_dialog.py:896
  ```
  btn_del.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:478:38"))
  ```
- `widgets/tor_hidden_service_dialog.py:484:24` — widgets/tor_hidden_service_dialog.py:902
  ```
  label=tf("widgets/tor_hidden_service_dialog.py:484:24", svc['local_port'], svc['onion_port']),
  ```
- `widgets/tor_hidden_service_dialog.py:488:83` — widgets/tor_hidden_service_dialog.py:906
  ```
  addr_entry = Gtk.Entry(editable=False, hexpand=True, placeholder_text=t("widgets/tor_hidden_service_dialog.py:488:83"))
  ```
- `widgets/tor_hidden_service_dialog.py:491:39` — widgets/tor_hidden_service_dialog.py:909
  ```
  btn_copy.set_tooltip_text(t("widgets/tor_hidden_service_dialog.py:491:39"))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:export_dialog_title` — widgets/tor_hidden_service_dialog.py:926
  ```
  title=tf("widgets/tor_hidden_service_dialog.py:keys:export_dialog_title", name),
  ```
- `widgets/tor_hidden_service_dialog.py:keys:cancel` — widgets/tor_hidden_service_dialog.py:930
  ```
  dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:cancel"), Gtk.ResponseType.CANCEL)
  ```
- `widgets/tor_hidden_service_dialog.py:keys:save` — widgets/tor_hidden_service_dialog.py:931
  ```
  dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:save"), Gtk.ResponseType.ACCEPT)
  ```
- `widgets/tor_hidden_service_dialog.py:keys:exporting` — widgets/tor_hidden_service_dialog.py:940
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:keys:exporting", name, dest))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:export_ok` — widgets/tor_hidden_service_dialog.py:944
  ```
  msg = tf("widgets/tor_hidden_service_dialog.py:keys:export_ok", dest) if ok \
  ```
- `widgets/tor_hidden_service_dialog.py:keys:export_fail` — widgets/tor_hidden_service_dialog.py:945
  ```
  else t("widgets/tor_hidden_service_dialog.py:keys:export_fail")
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_dialog_title` — widgets/tor_hidden_service_dialog.py:955
  ```
  title=t("widgets/tor_hidden_service_dialog.py:keys:import_dialog_title"),
  ```
- `widgets/tor_hidden_service_dialog.py:keys:cancel` — widgets/tor_hidden_service_dialog.py:959
  ```
  dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:cancel"), Gtk.ResponseType.CANCEL)
  ```
- `widgets/tor_hidden_service_dialog.py:keys:open` — widgets/tor_hidden_service_dialog.py:960
  ```
  dlg.add_button(t("widgets/tor_hidden_service_dialog.py:keys:open"), Gtk.ResponseType.ACCEPT)
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_name_heading` — widgets/tor_hidden_service_dialog.py:977
  ```
  heading=t("widgets/tor_hidden_service_dialog.py:keys:import_name_heading"),
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_name_body` — widgets/tor_hidden_service_dialog.py:978
  ```
  body=t("widgets/tor_hidden_service_dialog.py:keys:import_name_body"),
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_name_placeholder` — widgets/tor_hidden_service_dialog.py:980
  ```
  name_entry = Gtk.Entry(placeholder_text=t("widgets/tor_hidden_service_dialog.py:keys:import_name_placeholder"))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:cancel` — widgets/tor_hidden_service_dialog.py:982
  ```
  name_dlg.add_response("cancel", t("widgets/tor_hidden_service_dialog.py:keys:cancel"))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_btn` — widgets/tor_hidden_service_dialog.py:983
  ```
  name_dlg.add_response("ok", t("widgets/tor_hidden_service_dialog.py:keys:import_btn"))
  ```
- `widgets/tor_hidden_service_dialog.py:370:29` — widgets/tor_hidden_service_dialog.py:993
  ```
  self.show_toast(t("widgets/tor_hidden_service_dialog.py:370:29"))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:importing` — widgets/tor_hidden_service_dialog.py:996
  ```
  self._append_log(tf("widgets/tor_hidden_service_dialog.py:keys:importing", slug, bundle_path))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_fail` — widgets/tor_hidden_service_dialog.py:1001
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_hidden_service_dialog.py:keys:import_fail")))
  ```
- `widgets/tor_hidden_service_dialog.py:keys:import_ok` — widgets/tor_hidden_service_dialog.py:1007
  ```
  tf("widgets/tor_hidden_service_dialog.py:keys:import_ok", slug)))
  ```

## widgets/tor_relay_dialog.py (44 clé(s))

- `widgets/tor_relay_dialog.py:1:1` — widgets/tor_relay_dialog.py:237
  ```
  enable_window_controls(self, t("widgets/tor_relay_dialog.py:1:1"))
  ```
- `widgets/tor_relay_dialog.py:2:1` — widgets/tor_relay_dialog.py:251
  ```
  label=t("widgets/tor_relay_dialog.py:2:1"),
  ```
- `widgets/tor_relay_dialog.py:3:1` — widgets/tor_relay_dialog.py:257
  ```
  label=t("widgets/tor_relay_dialog.py:3:1"),
  ```
- `widgets/tor_relay_dialog.py:4:1` — widgets/tor_relay_dialog.py:265
  ```
  self.lbl_status = Gtk.Label(label=t("widgets/tor_relay_dialog.py:4:1"), css_classes=["heading"])
  ```
- `widgets/tor_relay_dialog.py:5:1` — widgets/tor_relay_dialog.py:267
  ```
  btn_refresh_status.set_tooltip_text(t("widgets/tor_relay_dialog.py:5:1"))
  ```
- `widgets/tor_relay_dialog.py:6:1` — widgets/tor_relay_dialog.py:273
  ```
  self.lbl_fingerprint = Gtk.Label(label=t("widgets/tor_relay_dialog.py:6:1"), xalign=0, css_classes=["dim-label"], wrap=True)
  ```
- `widgets/tor_relay_dialog.py:7:1` — widgets/tor_relay_dialog.py:279
  ```
  root.append(Gtk.Label(label=t("widgets/tor_relay_dialog.py:7:1"), css_classes=["heading"], xalign=0))
  ```
- `widgets/tor_relay_dialog.py:8:1` — widgets/tor_relay_dialog.py:285
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:8:1"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_relay_dialog.py:9:1` — widgets/tor_relay_dialog.py:286
  ```
  self.entry_nickname = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:9:1"))
  ```
- `widgets/tor_relay_dialog.py:10:1` — widgets/tor_relay_dialog.py:291
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:10:1"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_relay_dialog.py:11:1` — widgets/tor_relay_dialog.py:292
  ```
  self.entry_contact = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:11:1"))
  ```
- `widgets/tor_relay_dialog.py:12:1` — widgets/tor_relay_dialog.py:297
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:12:1"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_relay_dialog.py:13:1` — widgets/tor_relay_dialog.py:302
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:13:1"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_relay_dialog.py:14:1` — widgets/tor_relay_dialog.py:304
  ```
  t("widgets/tor_relay_dialog.py:14:1"),
  ```
- `widgets/tor_relay_dialog.py:15:1` — widgets/tor_relay_dialog.py:305
  ```
  t("widgets/tor_relay_dialog.py:15:1"),
  ```
- `widgets/tor_relay_dialog.py:16:1` — widgets/tor_relay_dialog.py:306
  ```
  t("widgets/tor_relay_dialog.py:16:1"),
  ```
- `widgets/tor_relay_dialog.py:17:1` — widgets/tor_relay_dialog.py:312
  ```
  self.lbl_exit_policy_title = Gtk.Label(label=t("widgets/tor_relay_dialog.py:17:1"), xalign=0)
  ```
- `widgets/tor_relay_dialog.py:18:1` — widgets/tor_relay_dialog.py:315
  ```
  t("widgets/tor_relay_dialog.py:18:1"),
  ```
- `widgets/tor_relay_dialog.py:19:1` — widgets/tor_relay_dialog.py:316
  ```
  t("widgets/tor_relay_dialog.py:19:1"),
  ```
- `widgets/tor_relay_dialog.py:20:1` — widgets/tor_relay_dialog.py:323
  ```
  label=t("widgets/tor_relay_dialog.py:20:1"),
  ```
- `widgets/tor_relay_dialog.py:21:1` — widgets/tor_relay_dialog.py:329
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:21:1"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_relay_dialog.py:22:1` — widgets/tor_relay_dialog.py:331
  ```
  self.entry_bw_rate = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:22:1"))
  ```
- `widgets/tor_relay_dialog.py:23:1` — widgets/tor_relay_dialog.py:333
  ```
  self.entry_bw_burst = Gtk.Entry(placeholder_text=t("widgets/tor_relay_dialog.py:23:1"))
  ```
- `widgets/tor_relay_dialog.py:24:1` — widgets/tor_relay_dialog.py:340
  ```
  form.attach(Gtk.Label(label=t("widgets/tor_relay_dialog.py:24:1"), xalign=0), 0, row, 1, 1)
  ```
- `widgets/tor_relay_dialog.py:25:1` — widgets/tor_relay_dialog.py:352
  ```
  btn_create.set_tooltip_text(t("widgets/tor_relay_dialog.py:25:1"))
  ```
- `widgets/tor_relay_dialog.py:26:1` — widgets/tor_relay_dialog.py:355
  ```
  btn_delete.set_tooltip_text(t("widgets/tor_relay_dialog.py:26:1"))
  ```
- `widgets/tor_relay_dialog.py:27:1` — widgets/tor_relay_dialog.py:363
  ```
  root.append(Gtk.Label(label=t("widgets/tor_relay_dialog.py:27:1"), xalign=0, css_classes=["dim-label"]))
  ```
- `widgets/tor_relay_dialog.py:28:1` — widgets/tor_relay_dialog.py:400
  ```
  t("widgets/tor_relay_dialog.py:28:1") if idx == 0 else t("widgets/tor_relay_dialog.py:29:1")
  ```
- `widgets/tor_relay_dialog.py:29:1` — widgets/tor_relay_dialog.py:400
  ```
  t("widgets/tor_relay_dialog.py:28:1") if idx == 0 else t("widgets/tor_relay_dialog.py:29:1")
  ```
- `widgets/tor_relay_dialog.py:30:1` — widgets/tor_relay_dialog.py:415
  ```
  text = t("widgets/tor_relay_dialog.py:30:1") if active else tf("widgets/tor_relay_dialog.py:31:1", status or "inactif")
  ```
- `widgets/tor_relay_dialog.py:31:1` — widgets/tor_relay_dialog.py:415
  ```
  text = t("widgets/tor_relay_dialog.py:30:1") if active else tf("widgets/tor_relay_dialog.py:31:1", status or "inactif")
  ```
- `widgets/tor_relay_dialog.py:32:1` — widgets/tor_relay_dialog.py:418
  ```
  fp_text = t("widgets/tor_relay_dialog.py:32:1")
  ```
- `widgets/tor_relay_dialog.py:33:1` — widgets/tor_relay_dialog.py:426
  ```
  fp_text = tf("widgets/tor_relay_dialog.py:33:1", fp_line, fp)
  ```
- `widgets/tor_relay_dialog.py:34:1` — widgets/tor_relay_dialog.py:462
  ```
  self._append_log(t("widgets/tor_relay_dialog.py:34:1"))
  ```
- `widgets/tor_relay_dialog.py:35:1` — widgets/tor_relay_dialog.py:471
  ```
  self.show_toast(t("widgets/tor_relay_dialog.py:35:1"))
  ```
- `widgets/tor_relay_dialog.py:36:1` — widgets/tor_relay_dialog.py:476
  ```
  self.show_toast(t("widgets/tor_relay_dialog.py:36:1"))
  ```
- `widgets/tor_relay_dialog.py:37:1` — widgets/tor_relay_dialog.py:520
  ```
  self._append_log(t("widgets/tor_relay_dialog.py:37:1"))
  ```
- `widgets/tor_relay_dialog.py:38:1` — widgets/tor_relay_dialog.py:525
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:38:1")))
  ```
- `widgets/tor_relay_dialog.py:39:1` — widgets/tor_relay_dialog.py:530
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:39:1")))
  ```
- `widgets/tor_relay_dialog.py:40:1` — widgets/tor_relay_dialog.py:537
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:40:1")))
  ```
- `widgets/tor_relay_dialog.py:41:1` — widgets/tor_relay_dialog.py:542
  ```
  self._append_log(t("widgets/tor_relay_dialog.py:41:1"))
  ```
- `widgets/tor_relay_dialog.py:42:1` — widgets/tor_relay_dialog.py:543
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:42:1")))
  ```
- `widgets/tor_relay_dialog.py:43:1` — widgets/tor_relay_dialog.py:553
  ```
  self._append_log(t("widgets/tor_relay_dialog.py:43:1"))
  ```
- `widgets/tor_relay_dialog.py:44:1` — widgets/tor_relay_dialog.py:566
  ```
  GLib.idle_add(lambda: self.show_toast(t("widgets/tor_relay_dialog.py:44:1")))
  ```

## widgets/update_dialog.py (30 clé(s))

- `widgets/update_dialog.py:42:32` — widgets/update_dialog.py:50
  ```
  super().__init__(title=t("widgets/update_dialog.py:42:32"),
  ```
- `widgets/update_dialog.py:93:31` — widgets/update_dialog.py:101
  ```
  lbl = Gtk.Label(label=t("widgets/update_dialog.py:93:31")); lbl.set_xalign(0)
  ```
- `widgets/update_dialog.py:97:50` — widgets/update_dialog.py:105
  ```
  self._gb_path_entry.set_placeholder_text(t("widgets/update_dialog.py:97:50"))
  ```
- `widgets/update_dialog.py:98:39` — widgets/update_dialog.py:107
  ```
  btn_browse.set_tooltip_text(t("widgets/update_dialog.py:98:39"))
  ```
- `widgets/update_dialog.py:105:32` — widgets/update_dialog.py:114
  ```
  lbl2 = Gtk.Label(label=t("widgets/update_dialog.py:105:32")); lbl2.set_xalign(0)
  ```
- `widgets/update_dialog.py:110:46` — widgets/update_dialog.py:119
  ```
  self._gb_pass_entry.set_tooltip_text(t("widgets/update_dialog.py:110:46"))
  ```
- `widgets/update_dialog.py:116:32` — widgets/update_dialog.py:125
  ```
  lbl3 = Gtk.Label(label=t("widgets/update_dialog.py:116:32")); lbl3.set_xalign(0)
  ```
- `widgets/update_dialog.py:121:49` — widgets/update_dialog.py:130
  ```
  self._gb_dst_entry.set_placeholder_text(t("widgets/update_dialog.py:121:49"))
  ```
- `widgets/update_dialog.py:130:37` — widgets/update_dialog.py:140
  ```
  btn_diff.set_tooltip_text(t("widgets/update_dialog.py:130:37"))
  ```
- `widgets/update_dialog.py:144:47` — widgets/update_dialog.py:154
  ```
  self._gb_apply_btn = Gtk.Button(icon_name="software-update-available-symbolic", tooltip_text=t("widgets/update_dialog.py:144:47"))
  ```
- `widgets/update_dialog.py:151:51` — widgets/update_dialog.py:161
  ```
  self._nb.append_page(box, tab_label_box("document-open-symbolic", t("widgets/update_dialog.py:151:51")))
  ```
- `widgets/update_dialog.py:163:31` — widgets/update_dialog.py:173
  ```
  lbl = Gtk.Label(label=t("widgets/update_dialog.py:163:31")); lbl.set_xalign(0); lbl.set_width_chars(18)
  ```
- `widgets/update_dialog.py:166:49` — widgets/update_dialog.py:176
  ```
  self._gh_url_entry.set_placeholder_text(t("widgets/update_dialog.py:166:49"))
  ```
- `widgets/update_dialog.py:171:32` — widgets/update_dialog.py:181
  ```
  lbl2 = Gtk.Label(label=t("widgets/update_dialog.py:171:32")); lbl2.set_xalign(0); lbl2.set_width_chars(18)
  ```
- `widgets/update_dialog.py:179:32` — widgets/update_dialog.py:189
  ```
  lbl3 = Gtk.Label(label=t("widgets/update_dialog.py:179:32")); lbl3.set_xalign(0); lbl3.set_width_chars(18)
  ```
- `widgets/update_dialog.py:183:49` — widgets/update_dialog.py:193
  ```
  self._gh_dst_entry.set_placeholder_text(t("widgets/update_dialog.py:183:49"))
  ```
- `widgets/update_dialog.py:190:37` — widgets/update_dialog.py:201
  ```
  btn_diff.set_tooltip_text(t("widgets/update_dialog.py:190:37"))
  ```
- `widgets/update_dialog.py:201:47` — widgets/update_dialog.py:212
  ```
  self._gh_apply_btn = Gtk.Button(icon_name="software-update-available-symbolic", tooltip_text=t("widgets/update_dialog.py:201:47"))
  ```
- `widgets/update_dialog.py:208:51` — widgets/update_dialog.py:219
  ```
  self._nb.append_page(box, tab_label_box("software-update-available-symbolic", t("widgets/update_dialog.py:208:51")))
  ```
- `widgets/update_dialog.py:230:31` — widgets/update_dialog.py:239
  ```
  lbl = Gtk.Label(label=t("widgets/update_dialog.py:230:31")); lbl.set_xalign(0); lbl.set_width_chars(18)
  ```
- `widgets/update_dialog.py:233:51` — widgets/update_dialog.py:242
  ```
  self._inst_src_entry.set_placeholder_text(t("widgets/update_dialog.py:233:51"))
  ```
- `widgets/update_dialog.py:234:39` — widgets/update_dialog.py:244
  ```
  btn_browse.set_tooltip_text(t("widgets/update_dialog.py:234:39"))
  ```
- `widgets/update_dialog.py:241:32` — widgets/update_dialog.py:251
  ```
  lbl2 = Gtk.Label(label=t("widgets/update_dialog.py:241:32")); lbl2.set_xalign(0); lbl2.set_width_chars(18)
  ```
- `widgets/update_dialog.py:245:48` — widgets/update_dialog.py:255
  ```
  self._inst_pass_entry.set_tooltip_text(t("widgets/update_dialog.py:245:48"))
  ```
- `widgets/update_dialog.py:251:32` — widgets/update_dialog.py:261
  ```
  lbl3 = Gtk.Label(label=t("widgets/update_dialog.py:251:32")); lbl3.set_xalign(0); lbl3.set_width_chars(18)
  ```
- `widgets/update_dialog.py:255:36` — widgets/update_dialog.py:266
  ```
  btn_dst.set_tooltip_text(t("widgets/update_dialog.py:255:36"))
  ```
- `widgets/update_dialog.py:261:40` — widgets/update_dialog.py:273
  ```
  btn_install.set_tooltip_text(t("widgets/update_dialog.py:261:40"))
  ```
- `widgets/update_dialog.py:267:51` — widgets/update_dialog.py:279
  ```
  self._nb.append_page(box, tab_label_box("list-add-symbolic", t("widgets/update_dialog.py:267:51")))
  ```
- `widgets/update_dialog.py:317:51` — widgets/update_dialog.py:329
  ```
  def _open_folder_dialog(self, callback, title=t("widgets/update_dialog.py:317:51")):
  ```
- `widgets/update_dialog.py:322:49` — widgets/update_dialog.py:334
  ```
  def _open_file_dialog(self, callback, title=t("widgets/update_dialog.py:322:49")):
  ```

## widgets/use_dialog.py (1 clé(s))

- `widgets/use_dialog.py:122:14` — widgets/use_dialog.py:122
  ```
  title = tf("widgets/use_dialog.py:122:14", name)
  ```

## widgets/var_panel.py (1 clé(s))


## widgets/volume_mount_row.py (3 clé(s))

- `widgets/volume_mount_row.py:1:1` — widgets/volume_mount_row.py:28
  ```
  title=t("widgets/volume_mount_row.py:1:1"),
  ```
- `widgets/volume_mount_row.py:1:2` — widgets/volume_mount_row.py:29
  ```
  subtitle=tf("widgets/volume_mount_row.py:1:2", GY_VOLUME_MOUNT_POINT),
  ```
- `widgets/volume_mount_row.py:1:3` — widgets/volume_mount_row.py:35
  ```
  btn.set_tooltip_text(t("widgets/volume_mount_row.py:1:3"))
  ```

## widgets/wallpaper_dialog.py (12 clé(s))

- `widgets/wallpaper_dialog.py:242:43` — widgets/wallpaper_dialog.py:242
  ```
  row_folder.append(Gtk.Label(label=t("widgets/wallpaper_dialog.py:242:43")))
  ```
- `widgets/wallpaper_dialog.py:246:48` — widgets/wallpaper_dialog.py:246
  ```
  self.entry_folder.set_placeholder_text(t("widgets/wallpaper_dialog.py:246:48"))
  ```
- `widgets/wallpaper_dialog.py:249:37` — widgets/wallpaper_dialog.py:249
  ```
  btn_browse.set_tooltip_text(t("widgets/wallpaper_dialog.py:249:37"))
  ```
- `widgets/wallpaper_dialog.py:256:45` — widgets/wallpaper_dialog.py:256
  ```
  row_interval.append(Gtk.Label(label=t("widgets/wallpaper_dialog.py:256:45")))
  ```
- `widgets/wallpaper_dialog.py:265:41` — widgets/wallpaper_dialog.py:265
  ```
  row_mode.append(Gtk.Label(label=t("widgets/wallpaper_dialog.py:265:41")))
  ```
- `widgets/wallpaper_dialog.py:274:51` — widgets/wallpaper_dialog.py:274
  ```
  self.switch_shuffle = Adw.SwitchRow(title=t("widgets/wallpaper_dialog.py:274:51"))
  ```
- `widgets/wallpaper_dialog.py:276:48` — widgets/wallpaper_dialog.py:276
  ```
  self.switch_dark = Adw.SwitchRow(title=t("widgets/wallpaper_dialog.py:276:48"))
  ```
- `widgets/wallpaper_dialog.py:289:37` — widgets/wallpaper_dialog.py:290
  ```
  btn_save.set_tooltip_text(t("widgets/wallpaper_dialog.py:289:37"))
  ```
- `widgets/wallpaper_dialog.py:293:43` — widgets/wallpaper_dialog.py:294
  ```
  self.btn_start = Gtk.Button(icon_name="media-playback-start-symbolic", tooltip_text=t("widgets/wallpaper_dialog.py:293:43"))
  ```
- `widgets/wallpaper_dialog.py:298:42` — widgets/wallpaper_dialog.py:299
  ```
  self.btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic", tooltip_text=t("widgets/wallpaper_dialog.py:298:42"))
  ```
- `widgets/wallpaper_dialog.py:310:34` — widgets/wallpaper_dialog.py:311
  ```
  d = Gtk.FileDialog(title=t("widgets/wallpaper_dialog.py:310:34"))
  ```
- `widgets/wallpaper_dialog.py:367:39` — widgets/wallpaper_dialog.py:368
  ```
  self.lbl_status.set_label(t("widgets/wallpaper_dialog.py:367:39"))
  ```

## widgets/wifi_connect_dialog.py (25 clé(s))

- `widgets/wifi_connect_dialog.py:147:45` — widgets/wifi_connect_dialog.py:191
  ```
  btn_refresh_status.set_tooltip_text(t("widgets/wifi_connect_dialog.py:147:45"))
  ```
- `widgets/wifi_connect_dialog.py:154:37` — widgets/wifi_connect_dialog.py:210
  ```
  saved_page.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:154:37"), xalign=0, css_classes=["control-section-title"]))
  ```
- `widgets/wifi_connect_dialog.py:168:44` — widgets/wifi_connect_dialog.py:223
  ```
  scan_header.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:168:44"), xalign=0, css_classes=["control-section-title"]))
  ```
- `widgets/wifi_connect_dialog.py:169:37` — widgets/wifi_connect_dialog.py:225
  ```
  btn_scan.set_tooltip_text(t("widgets/wifi_connect_dialog.py:169:37"))
  ```
- `widgets/wifi_connect_dialog.py:186:37` — widgets/wifi_connect_dialog.py:241
  ```
  form_page.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:186:37"), xalign=0, css_classes=["control-section-title"]))
  ```
- `widgets/wifi_connect_dialog.py:189:41` — widgets/wifi_connect_dialog.py:244
  ```
  ssid_row.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:189:41"), xalign=0, width_chars=10))
  ```
- `widgets/wifi_connect_dialog.py:190:54` — widgets/wifi_connect_dialog.py:245
  ```
  self.ssid_entry = Gtk.Entry(placeholder_text=t("widgets/wifi_connect_dialog.py:190:54"))
  ```
- `widgets/wifi_connect_dialog.py:196:41` — widgets/wifi_connect_dialog.py:251
  ```
  pass_row.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:196:41"), xalign=0, width_chars=10))
  ```
- `widgets/wifi_connect_dialog.py:197:54` — widgets/wifi_connect_dialog.py:252
  ```
  self.pass_entry = Gtk.Entry(placeholder_text=t("widgets/wifi_connect_dialog.py:197:54"))
  ```
- `widgets/wifi_connect_dialog.py:206:51` — widgets/wifi_connect_dialog.py:261
  ```
  self.hidden_check = Gtk.CheckButton(label=t("widgets/wifi_connect_dialog.py:206:51")); form_page.append(self.hidden_check)
  ```
- `widgets/wifi_connect_dialog.py:207:70` — widgets/wifi_connect_dialog.py:262
  ```
  sec_row = Gtk.Box(spacing=8); sec_row.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:207:70"), xalign=0, width_chars=10))
  ```
- `widgets/wifi_connect_dialog.py:212:56` — widgets/wifi_connect_dialog.py:267
  ```
  self.autoconnect_check = Gtk.CheckButton(label=t("widgets/wifi_connect_dialog.py:212:56"))
  ```
- `widgets/wifi_connect_dialog.py:216:53` — widgets/wifi_connect_dialog.py:271
  ```
  self.remember_check = Gtk.CheckButton(label=t("widgets/wifi_connect_dialog.py:216:53"))
  ```
- `widgets/wifi_connect_dialog.py:220:40` — widgets/wifi_connect_dialog.py:276
  ```
  btn_connect.set_tooltip_text(t("widgets/wifi_connect_dialog.py:220:40"))
  ```
- `widgets/wifi_connect_dialog.py:242:37` — widgets/wifi_connect_dialog.py:297
  ```
  self.status_label.set_text(tf("widgets/wifi_connect_dialog.py:242:37", ssid) if ssid else "📡 Non connecté")
  ```
- `widgets/wifi_connect_dialog.py:255:43` — widgets/wifi_connect_dialog.py:311
  ```
  row.set_child(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:255:43"), xalign=0, css_classes=["dim-label"], margin_top=6, margin_bottom=6, margin_start=6))
  ```
- `widgets/wifi_connect_dialog.py:268:44` — widgets/wifi_connect_dialog.py:325
  ```
  btn_connect.set_tooltip_text(t("widgets/wifi_connect_dialog.py:268:44"))
  ```
- `widgets/wifi_connect_dialog.py:273:41` — widgets/wifi_connect_dialog.py:330
  ```
  btn_delete.set_tooltip_text(t("widgets/wifi_connect_dialog.py:273:41"))
  ```
- `widgets/wifi_connect_dialog.py:294:39` — widgets/wifi_connect_dialog.py:351
  ```
  row.set_child(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:294:39"), xalign=0, margin_top=6, margin_bottom=6, margin_start=6, css_classes=["dim-label"]))
  ```
- `widgets/wifi_connect_dialog.py:312:43` — widgets/wifi_connect_dialog.py:369
  ```
  row.set_child(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:312:43"), xalign=0, margin_top=6, margin_bottom=6, margin_start=6, css_classes=["dim-label"]))
  ```
- `widgets/wifi_connect_dialog.py:325:40` — widgets/wifi_connect_dialog.py:383
  ```
  btn_use.set_tooltip_text(t("widgets/wifi_connect_dialog.py:325:40"))
  ```
- `widgets/wifi_connect_dialog.py:341:48` — widgets/wifi_connect_dialog.py:400
  ```
  self.connect_status_label.set_text(t("widgets/wifi_connect_dialog.py:341:48"))
  ```
- `widgets/wifi_connect_dialog.py:352:45` — widgets/wifi_connect_dialog.py:415
  ```
  self.connect_status_label.set_text(tf("widgets/wifi_connect_dialog.py:352:45", ssid))
  ```
- `widgets/wifi_connect_dialog.py:361:49` — widgets/wifi_connect_dialog.py:424
  ```
  self.connect_status_label.set_text(tf("widgets/wifi_connect_dialog.py:361:49", ssid))
  ```
- `widgets/wifi_connect_dialog.py:370:49` — widgets/wifi_connect_dialog.py:433
  ```
  self.connect_status_label.set_text(tf("widgets/wifi_connect_dialog.py:370:49", msg))
  ```

## widgets/wireshark_dialog.py (2 clé(s))

- `widgets/wireshark_dialog.py:400:36` — widgets/wireshark_dialog.py:396
  ```
  self.lbl_status.set_label(tf("widgets/wireshark_dialog.py:400:36", iface))
  ```
- `widgets/wireshark_dialog.py:437:36` — widgets/wireshark_dialog.py:433
  ```
  self.lbl_status.set_label(tf("widgets/wireshark_dialog.py:437:36", Path(path).name))
  ```
