# NOT YET TESTED on a real NixOS system.
#   imports = [ /path/to/source/packaging/nix/module.nix ];
#   services.gdmUiGreeter = { enable = true; loginMethods = [ "pin" ]; };
# On NixOS the PAM file is generated, so the login methods are declared here.
{ config, lib, pkgs, ... }:
let
  cfg = config.services.gdmUiGreeter;
  pkg = pkgs.callPackage ./package.nix { };
  lib' = "${pkg}/lib/gdm-ui-greeter";
  has = m: lib.elem m cfg.loginMethods;
  exec = "${pkgs.pam}/lib/security/pam_exec.so";
  base = config.security.pam.services.lightdm.rules.auth.unix.order;
  gate = order: name: {
    inherit order;
    control = "[success=ok default=1]";
    modulePath = exec;
    args = [ "quiet" "${lib'}/gdm-ui-greeter-${name}" "gate" ];
  };
  done = order: modulePath: args: {
    inherit order modulePath args;
    control = "[success=done default=ignore]";
  };
  xgreeters = pkgs.runCommand "gdm-ui-xgreeters" { } ''
    mkdir -p $out
    ln -s ${pkg}/share/xgreeters/*.desktop $out/
  '';
in
{
  options.services.gdmUiGreeter = {
    enable = lib.mkEnableOption "the GDM-UI-based LightDM greeter";
    screenReader = lib.mkEnableOption "Orca, the screen reader";
    onScreenKeyboard = lib.mkEnableOption "Onboard, the on-screen keyboard";
    loginMethods = lib.mkOption {
      type = lib.types.listOf (lib.types.enum [ "pin" "fingerprint" "face" "securityKey" ]);
      default = [ ];
      description = "Login methods besides the password.";
    };
  };

  config = lib.mkIf cfg.enable {
    services.xserver.displayManager.lightdm = {
      enable = true;
      greeters.gtk.enable = false;
      greeter = { package = xgreeters; name = "gdm-ui-greeter"; };
    };
    environment.systemPackages = [ pkg pkgs.picom pkgs.xorg.xsetroot ]
      ++ lib.optional cfg.screenReader pkgs.orca
      ++ lib.optional cfg.onScreenKeyboard pkgs.onboard;
    services.speechd.enable = lib.mkIf cfg.screenReader true;
    services.gnome.at-spi2-core.enable =
      lib.mkIf (cfg.screenReader || cfg.onScreenKeyboard) true;
    fonts.packages = [ pkg ];
    security.polkit.enable = true;
    services.fprintd.enable = lib.mkIf (has "fingerprint") true;
    security.sudo.extraRules = [{
      users = [ "lightdm" ];
      commands = map
        (a: { command = "${lib'}/gdm-ui-greeter-hw ${a}"; options = [ "NOPASSWD" ]; })
        [ "wifi on" "wifi off" "sound on" "sound off" "sound status" ];
    }];
    systemd.tmpfiles.rules = [
      "d /var/lib/gdm-ui-greeter 0755 root root -"
      "d /var/lib/gdm-ui-greeter/users 0755 root root -"
      "d /usr/share/gdm-ui-greeter 0755 root root -"
      "d /usr/share/gdm-ui-greeter/background 0755 root root -"
      "C /usr/share/gdm-ui-greeter/background/default-forest.jpg 0644 root root - ${pkg}/share/gdm-ui-greeter/background/default-forest.jpg"
      "C /usr/share/gdm-ui-greeter/background/default-forest-day.jpg 0644 root root - ${pkg}/share/gdm-ui-greeter/background/default-forest-day.jpg"
    ];
    security.pam.services.lightdm.rules = {
      auth = lib.mkMerge [
        (lib.mkIf (has "securityKey") {
          gdmui-key-gate = gate (base - 80) "key";
          gdmui-key = done (base - 79) "${pkgs.pam_u2f}/lib/security/pam_u2f.so"
            [ "authfile=/var/lib/gdm-ui-greeter/key.authfile" "origin=pam://gdm-ui-greeter" "appid=pam://gdm-ui-greeter" "cue" ];
        })
        (lib.mkIf (has "face") {
          gdmui-face-gate = gate (base - 70) "face";
          gdmui-face = done (base - 69) exec [ "quiet" "${lib'}/gdm-ui-greeter-face" "verify" ];
        })
        (lib.mkIf (has "fingerprint") {
          gdmui-fp-gate = gate (base - 60) "fp";
          gdmui-fp = done (base - 59) "${pkgs.fprintd}/lib/security/pam_fprintd.so"
            [ "max-tries=3" "timeout=15" ];
        })
        (lib.mkIf (has "pin") {
          gdmui-pin = done (base - 50) exec
            [ "quiet" "expose_authtok" "${lib'}/gdm-ui-greeter-pin" "verify" ];
        })
      ];
      account = lib.mkIf (has "pin") {
        gdmui-pin-reset = {
          order = config.security.pam.services.lightdm.rules.account.unix.order + 10;
          control = "optional";
          modulePath = exec;
          args = [ "quiet" "${lib'}/gdm-ui-greeter-pin" "reset" ];
        };
      };
    };
  };
}
