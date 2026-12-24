"""Undo / redo of the settings window, and the remembered preview boxes.
No GTK here, so it can be tested."""
import json
import os


class History:
    """Snapshots are any values that compare with ==. A change becomes one
    step once it has stayed the same for two looks, so dragging a number
    is one step, not twenty."""

    def __init__(self, start, limit=100):
        self.cur, self.limit = start, limit
        self.back, self.forth = [], []
        self.pending = None

    def _commit(self, snap):
        self.pending = None
        if snap == self.cur:
            return
        self.back = (self.back + [self.cur])[-self.limit:]
        self.cur, self.forth = snap, []

    def look(self, snap):
        if snap == self.cur or snap == self.pending:
            self._commit(snap)
        else:
            self.pending = snap

    def settle(self, snap):
        """What the window shows after a restore is the current step."""
        self.cur, self.pending = snap, None

    def undo(self, now):
        self._commit(now)                 # a change just made counts too
        if not self.back:
            return None
        self.forth.append(self.cur)
        self.cur = self.back.pop()
        return self.cur

    def redo(self, now):
        self._commit(now)
        if not self.forth:
            return None
        self.back.append(self.cur)
        self.cur = self.forth.pop()
        return self.cur

    def can_undo(self, now):
        return bool(self.back) or now != self.cur

    def can_redo(self, now):
        return bool(self.forth) and now == self.cur


def load_prefs(path):
    try:
        with open(path, encoding="utf-8") as f:
            return dict(json.load(f))
    except (OSError, ValueError, TypeError):
        return {}


def save_prefs(path, data):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump(data, f)
        os.replace(path + ".tmp", path)
    except OSError:
        pass
