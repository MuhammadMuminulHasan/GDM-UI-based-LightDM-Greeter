import hashlib, io, json, os, re, sys, tarfile, tempfile, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
import gdmui_update as u


def asset(name, data=b"x", digest=None):
    return {"name": name, "digest": digest or "sha256:" + hashlib.sha256(data).hexdigest(),
            "browser_download_url": u.REPO + "/releases/download/v9/" + name}


class Update(unittest.TestCase):
    def test_version_matches_packaging(self):
        with open(os.path.join(ROOT, "build-deb.sh")) as f:
            self.assertEqual(u.VERSION, re.search(r'VERSION="(.*)"', f.read())[1])

    def test_compare(self):
        self.assertTrue(u.newer("v1.10", "1.9"))
        self.assertFalse(u.newer("v1.1.0", "1.1"))
        self.assertRaises(u.UpdateError, u.number, "nightly")

    def test_pick_each_system(self):
        n = u.NAME
        names = [n + ".deb", n + ".rpm", n + "-openSUSE.rpm", n + ".pkg.tar.zst",
                 n + ".tar.gz", u.PKG + "-9.0-noarch-1.txz"]
        rel = {"assets": [asset(x) for x in names]}
        got = {how: u.pick(rel, how)["name"] for how in u.ASSETS}
        self.assertEqual(sorted(got.values()), sorted(names))
        for how in ("alpine", "void", "gentoo", "nixos", "unknown"):
            self.assertRaises(u.UpdateError, u.pick, rel, how)
        for how in u.ASSETS:
            if how != "tar":
                self.assertEqual(u.install_command(how, "/p")[-1], "/p")

    def test_method(self):
        with tempfile.TemporaryDirectory() as r:
            have = lambda *t: (lambda x: x if x in t else None)
            ok = lambda *c: "install ok installed"
            self.assertEqual(u.method(r, have("dpkg-query"), ok), "deb")
            self.assertEqual(u.method(r, have("rpm", "dnf"), ok), "fedora")
            self.assertEqual(u.method(r, have("rpm", "zypper"), ok), "suse")
            self.assertEqual(u.method(r, have(), ok), "unknown")
            os.makedirs(r + "/usr/bin")
            open(r + "/usr/bin/gdm-ui-greeter-settings", "w").close()
            self.assertEqual(u.method(r, have(), ok), "tar")

    def test_download_checks(self):
        with tempfile.TemporaryDirectory() as d:
            op = lambda url: io.BytesIO(b"x")
            self.assertTrue(os.path.exists(u.download(asset("a.deb"), d, op)))
            for bad in (asset("a.deb", b"other"), dict(asset("a.deb"), digest=None),
                        dict(asset("a.deb"), browser_download_url="https://evil.example/a")):
                self.assertRaises(u.UpdateError, u.download, bad, d, op)

    def test_unpack(self):
        with tempfile.TemporaryDirectory() as d:
            for member, good in ((u.NAME + "-9/install.sh", True),
                                 (u.NAME + "-9/../x", False), ("/etc/x", False)):
                p = os.path.join(d, "a.tar.gz")
                with tarfile.open(p, "w:gz") as t:
                    t.addfile(tarfile.TarInfo(member), io.BytesIO())
                if good:
                    u.unpack(p, d)
                else:
                    self.assertRaises(u.UpdateError, u.unpack, p, d)


if __name__ == "__main__":
    unittest.main()
