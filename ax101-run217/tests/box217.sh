#!/bin/bash
# Linux-only user namespace. No host paths writable. Map only the caller's UID.
set -euo pipefail
test "$(id -u)" != 0
d=$(cd "$1" && pwd)
box=(bwrap --unshare-user --uid 0 --gid 0 --unshare-pid --die-with-parent --clearenv --setenv PATH /usr/bin:/bin --setenv LC_ALL C --ro-bind /usr /usr --tmpfs /usr/sbin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --symlink usr/bin /bin --proc /proc --dev /dev --tmpfs /tmp --dir /root --dir /var/tmp --dir /var/run --dir /var/opt --dir /etc --dir /export/home/admin/Downloads)
"${box[@]}" --ro-bind "$d/AX101-RUN217-Installer.zip" /input.zip --ro-bind "$d/INSTALL-RUN217.txt" /command -- /bin/sh -eu -c '
echo "admin:x:101:101:fixture:/export/home/admin:/bin/sh" > /etc/passwd
cat /proc/self/uid_map
file=/export/home/admin/Downloads/AX101-RUN217-RC5-TL60-Installer.zip
cp /input.zip "$file"
printf x >>"$file"
if /bin/sh /command > /log 2>&1; then exit 1;fi
grep "STOP SHA256" /log
test ! -e /root/AX101-RUN217-RC5-TL60-Installer
cp /input.zip "$file"
if /bin/sh /command > /log 2>&1; then exit 1;fi
grep "^STOP missing /sbin/dhcpinfo" /log
# Linux namespace only, stand-in tests existence. Real CLI checked in guest.
mkdir /sbin
ln -s /usr/bin/false /sbin/dhcpinfo
if /bin/sh /command > /log 2>&1; then exit 1;fi
grep "^STOP missing /usr/sbin/route" /log
ln -s /usr/bin/false /usr/sbin/route
for pass in 1 2;do
 if /bin/sh /command > /log 2>&1; then exit 1;fi
 cat /log
 grep -q "^ZIP_SHA256=PASS " /log
 grep -q "^VERIFIED_INSTALLER=/root/AX101-RUN217-RC5-TL60-Installer/pkg/update.py" /log
 # No second UID is mapped. Real update.py must reject dropping to uid 101.
 grep -q "^STOP exit Tray first or check permissions" /log
 cmp /input.zip /root/AX101-RUN217-RC5-TL60-Installer/AX101-RUN217-RC5-TL60-Installer.zip
 (cd /root/AX101-RUN217-RC5-TL60-Installer/pkg && sha256sum -c --quiet SHA256SUMS)
done
test ! -e /var/opt/ax101-run217/transaction.json
test ! -e /var/opt/ax101-run217-rc3/transaction.json
test ! -e /var/opt/ax101-run217-rc4-tl42/transaction.json
test ! -e /var/opt/ax101-run217-rc5-tl60/transaction.json
echo "PASS isolated UID 0: exact shell command, SHA, private copy, retry, real update.py entry and expected refusal before install"
'
