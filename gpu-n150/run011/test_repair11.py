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
