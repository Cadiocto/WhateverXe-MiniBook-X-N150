import unittest,ast,re
from pathlib import Path
import repair11 as x


class SourceChange(unittest.TestCase):
    def test_exact_receiver(self):
        old=('icon_container = get_icon_container (desktop_icon_view);\n'
             'fm_desktop_icon_view_handle_middle_click (CajaIconContainer *icon_container,\n'
             'g_signal_connect_object (desktop_icon_view, "middle_click", callback, desktop_icon_view, 0);')
        new=x.patch(old)
        self.assertIn('g_signal_connect_object (icon_container, "middle_click", callback, desktop_icon_view, 0);',new)
        for bad in (old+old,new,old.replace('get_icon_container','other'),old.replace('CajaIconContainer','void')):
            with self.assertRaises(ValueError):x.patch(bad)

    def test_sdk_scope(self):
        for k in ('usr/include/mate-desktop-2.0/libmate-desktop/mate-bg.h','usr/lib/amd64/pkgconfig/libnotify.pc'):
            self.assertTrue(re.fullmatch(x.RULE,k))
        for k in ('usr/include/mate-desktop-2.0/app','etc/passwd','usr/lib/amd64/pkgconfig/other.pc'):
            self.assertFalse(re.fullmatch(x.RULE,k))

    def test_guest_syntax(self):
        for name in ('repair11.py','mate_control11.py','desk_trial11.py','git11.py'):
            ast.parse((x.HERE/name).read_text(),feature_version=(3,9))


class PrivatePackages(unittest.TestCase):
    def test_soname_chain(self):
        import bindings11 as b,tempfile
        links={'libnotify.so':'libnotify.so.4','libnotify.so.4':'libnotify.so.4.0.0'}
        with tempfile.TemporaryDirectory() as w:
            d=Path(w)
            (d/'libnotify.so.4.0.0').write_bytes(b'test')
            for i in range(2):
                info=b.link_file(d,'libnotify.so',links)
                self.assertEqual(len(info['chain']),3)
                for k in links:self.assertEqual((d/k).read_bytes(),b'test')
            for bad in ('libnotify.so','libnotify.so.4','libnone.so','../lib.so'):
                with self.assertRaises(ValueError):b.link_file(d,'libnotify.so',{**links,'libnotify.so.4':bad})
            (d/'libnotify.so.4').write_bytes(b'wrong')
            with self.assertRaises(ValueError):b.link_file(d,'libnotify.so',links)

    def test_gi_limits(self):
        import bindings11 as b,desk_trial11 as d
        for k in (b.GI+'gi/overrides/Gtk.py',b.GI+'gi/_gi.cpython-39.so',b.LIB+b.SVG):
            self.assertTrue(b.select(k))
        for k in (b.GI+'gi/../cairo.py',b.GI+'gi/overrides/Gtk.pyc',b.GI+'bin/other.py',b.LIB+'other.so'):
            self.assertFalse(b.select(k))
        self.assertFalse(d.process_log('PRIVATE BINDINGS 0\nPRIVATE GI GTK 3 24')['bindings'])
        self.assertTrue(d.process_log('BINDINGS 0\nGI GTK 3 24')['bindings'])
        for n in ('gtk_mock11.py','bindings11.py'):ast.parse((x.HERE/n).read_text(),feature_version=(3,9))
