#!/usr/bin/env python3
"""Writes po/gdm-ui-greeter.pot from every _("...") in src/.
Page titles translated at run time are read from PAGE_HOME and the sidebar."""
import ast, glob, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
files = sorted(f for f in glob.glob("src/**/*", recursive=True) if os.path.isfile(f)
               and (f.endswith(".py") or open(f, "rb").readline().rstrip().endswith(b"python3")))
found = {}
def add(text, where):
    if text:
        found.setdefault(text, []).append(where)
for f in files:
    tree = ast.parse(open(f, encoding="utf-8").read())
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "_" and n.args \
                and isinstance(n.args[0], ast.Constant):
            add(n.args[0].value, "%s:%d" % (f, n.lineno))
        if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") in (
                "PAGE_HOME", "NAV_GROUPS", "GROUPS"):
            for c in ast.walk(n.value):
                if isinstance(c, ast.Constant) and isinstance(c.value, str) \
                        and c.value[:1].isupper():
                    add(c.value, "%s:%d" % (f, c.lineno))
def q(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
with open("po/gdm-ui-greeter.pot", "w", encoding="utf-8") as out:
    out.write('msgid ""\nmsgstr "Content-Type: text/plain; charset=UTF-8\\n"\n')
    for text, where in found.items():
        out.write("\n#: %s\nmsgid %s\nmsgstr \"\"\n" % (where[0], q(text)))
print(len(found), "strings")
