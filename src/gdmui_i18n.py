"""Translation hook. English is the default; a later bn (or other) .mo file
named gdm-ui-greeter.mo is picked up without any code change."""
import gettext

_ = gettext.translation("gdm-ui-greeter", fallback=True).gettext
