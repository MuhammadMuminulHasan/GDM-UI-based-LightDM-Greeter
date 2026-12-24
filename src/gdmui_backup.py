"""Export / import of everything the person changed. No GTK.

The file is a zip: data.json (changed settings, element looks, window theme),
files/<setting key>.<ext> (chosen pictures, own animation) and
user/<name> (My Preferences pictures, background.conf). data.json is plain
text, so the developer can turn an export into new defaults."""
import json
import os
import re
import zipfile

FORMAT = 1
FILE_KEYS = ("background", "background_light", "default_avatar", "anim_custom")
ENDINGS = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".py")
USER_NAME = re.compile(r"^(((light-)?(still|slide-[0-9]{3})|avatar)\.(jpg|png)"
                       r"|background\.conf)$")
MAX_ONE, MAX_ALL = 50 * 1024 * 1024, 300 * 1024 * 1024


def as_text(value, default):
    """A value written the way the settings file has it."""
    if isinstance(default, bool):
        return "true" if value else "false"
    if isinstance(default, int):
        return str(int(round(value)))
    if isinstance(default, float):
        return "%.2f" % value
    return str(value)


def changed(current, base):
    """Settings that differ from the developer's defaults, and every key the
    defaults do not know (old settings)."""
    return {k: v for k, v in current.items() if base.get(k) != v}


def write(path, settings, style_text, window, files, user_folder=None):
    """files: {setting key: path}. Returns the names that could not be read."""
    missing = []
    data = {"format": FORMAT, "settings": settings,
            "style": json.loads(style_text), "window": window}
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("data.json", json.dumps(data, indent=1, sort_keys=True))
        wanted = [("files/%s%s" % (k, os.path.splitext(p)[1].lower()), p)
                  for k, p in files.items() if k in FILE_KEYS and p]
        if user_folder and os.path.isdir(user_folder):
            wanted += [("user/" + n, os.path.join(user_folder, n))
                       for n in sorted(os.listdir(user_folder))
                       if USER_NAME.match(n)]
        for name, source in wanted:
            try:
                if os.path.getsize(source) > MAX_ONE:
                    raise OSError("too big")
                z.write(source, name)
            except OSError:
                missing.append(source)
    os.replace(tmp, path)
    return missing


def read(path):
    """The checked content of an export; ValueError if it is not one. Only
    known names are taken, so nothing can be written outside its folder."""
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if (sum(i.file_size for i in infos) > MAX_ALL
                    or any(i.file_size > MAX_ONE for i in infos)):
                raise ValueError("the file is too big")
            data = json.loads(z.read("data.json").decode("utf-8"))
            if data.get("format") != FORMAT \
                    or not isinstance(data.get("settings"), dict) \
                    or not isinstance(data.get("style"), dict):
                raise ValueError("unknown format")
            out = {"settings": {str(k): str(v).replace("\n", " ")
                                for k, v in data["settings"].items()},
                   "style": data["style"], "window": data.get("window"),
                   "files": {}, "user": {}}
            for info in infos:
                folder, _sep, name = info.filename.partition("/")
                stem, end = os.path.splitext(name)
                if folder == "files" and stem in FILE_KEYS and end in ENDINGS:
                    out["files"][stem] = (end, z.read(info))
                elif folder == "user" and USER_NAME.match(name):
                    out["user"][name] = z.read(info)
    except (OSError, KeyError, zipfile.BadZipFile, UnicodeDecodeError,
            RecursionError, AttributeError) as e:
        raise ValueError(str(e))
    return out


def unpack(content, folder):
    """Puts the files of read() into folder. Returns ({key: path}, stage
    folder for My Preferences or None)."""
    os.makedirs(folder, exist_ok=True)
    paths, stage = {}, None
    for key, (end, data) in content["files"].items():
        paths[key] = os.path.join(folder, key + end)
        with open(paths[key], "wb") as f:
            f.write(data)
    if content["user"]:
        stage = os.path.join(folder, "user")
        os.makedirs(stage, exist_ok=True)
        for name, data in content["user"].items():
            with open(os.path.join(stage, name), "wb") as f:
                f.write(data)
    return paths, stage
