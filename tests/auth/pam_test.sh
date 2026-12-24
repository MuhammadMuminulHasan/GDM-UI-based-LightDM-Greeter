#!/bin/bash
# DESTRUCTIVE: creates/deletes users, sets the root password, rewrites /etc/pam.d/lightdm.
# Run only in a throwaway container with the .deb, lightdm and pamtester installed.
[ "$THROWAWAY" = 1 ] || { echo "set THROWAWAY=1 (throwaway container only)"; exit 1; }
[ -e /tmp/pam.lightdm.orig ] || cp /etc/pam.d/lightdm /tmp/pam.lightdm.orig
P=/usr/lib/gdm-ui-greeter/gdm-ui-greeter-pin
userdel -r tu 2>/dev/null; useradd -m -u 1500 -s /bin/bash tu; echo 'tu:Secr3t!pass' | chpasswd
cp /tmp/pam.lightdm.orig /etc/pam.d/lightdm; rm -rf /var/lib/gdm-ui-greeter/pin*
try(){ o=$(printf '%s\n' "$2" | timeout 30 pamtester lightdm ${4:-tu} authenticate acct_mgmt 2>&1); r=$([ $? = 0 ] && echo ok || echo no); f=$(python3 -c "import json;print(json.load(open('/var/lib/gdm-ui-greeter/pin/${4:-tu}'))['fails'])" 2>/dev/null); s=PASS; [ $r = $3 ] || s=FAIL; echo "$s | $1 | got=$r fails=${f:--} marker=$([ -e /var/lib/gdm-ui-greeter/pin-ok/tu ] && echo yes || echo no)"; }
pin(){ echo "$1" | PKEXEC_UID=1500 $P set 2>&1; echo " set $1 rc=$?"; }
try "password right, no PIN" 'Secr3t!pass' ok
try "password wrong, no PIN" 'bad' no
pin 1234; pin 0000; pin 12; pin 7391
grep -n gdm-ui /etc/pam.d/lightdm
try "PIN right" 7391 ok
try "PIN wrong" 8888 no
try "password right with PIN set (resets count)" 'Secr3t!pass' ok
try "text wrong" 'bad' no
for i in 1 2 3 4 5; do try "wrong PIN $i" 8888 no; done
try "right PIN while locked" 7391 no
try "password while locked" 'Secr3t!pass' ok
try "PIN after unlock" 7391 ok
usermod -L tu; try "account locked: PIN" 7391 no; try "account locked: password" 'Secr3t!pass' no; usermod -U tu
echo 'root:R00t!pass' | chpasswd; try "root password" 'R00t!pass' ok root
echo 7391 | PKEXEC_UID=0 $P set
echo tu:55667788 | chpasswd; echo "-- PIN equal to password:"; pin 55667788; echo 'tu:Secr3t!pass' | chpasswd
PKEXEC_UID=1500 $P remove; try "removed PIN refused" 7391 no; try "password after remove" 'Secr3t!pass' ok
$P disable; echo "lines left: $(grep -c gdm-ui-greeter /etc/pam.d/lightdm)"; cmp /etc/pam.d/lightdm /tmp/pam.lightdm.orig && echo PAM restored
