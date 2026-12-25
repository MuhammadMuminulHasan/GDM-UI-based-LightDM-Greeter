# NOT YET TESTED on a real NixOS system.
{ lib, stdenvNoCC, python3, gtk3, gdk-pixbuf, pango, lightdm
, gobject-introspection, wrapGAppsHook3, gettext }:

stdenvNoCC.mkDerivation {
  pname = "gdm-ui-based-lightdm-greeter";
  version = "1.1.1";
  src = ../..;

  nativeBuildInputs = [ wrapGAppsHook3 gobject-introspection gettext ];
  buildInputs = [
    (python3.withPackages (p: [ p.pygobject3 p.pycairo ]))
    gtk3 gdk-pixbuf pango lightdm
  ];

  dontBuild = true;
  installPhase = ''
    runHook preInstall
    sh ./install.sh $out
    mv $out/usr/* $out/
    rmdir $out/usr
    # program paths move into the store; saved data stays in /usr/share and /var
    grep -rlI -e /usr/lib/gdm-ui-greeter -e /usr/bin/gdm-ui-greeter $out |
      xargs sed -i \
        -e "s,/usr/lib/gdm-ui-greeter,$out/lib/gdm-ui-greeter,g" \
        -e "s,/usr/bin/gdm-ui-greeter,$out/bin/gdm-ui-greeter,g"
    runHook postInstall
  '';

  meta = {
    description = "GDM-style LightDM greeter that stays light on resources";
    homepage = "https://github.com/MuhammadMuminulHasan/GDM-UI-based-LightDM-Greeter";
    license = [ lib.licenses.mit lib.licenses.ofl ];
    platforms = lib.platforms.linux;
  };
}
