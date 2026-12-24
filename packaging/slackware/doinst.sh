# run only when installing on the running system
if [ "$(pwd)" = / ]; then
  /usr/lib/gdm-ui-greeter/gdm-ui-greeter-setup || true
fi
