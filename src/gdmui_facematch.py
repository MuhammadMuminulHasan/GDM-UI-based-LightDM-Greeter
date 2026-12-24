"""Face matching for the face login. No GTK.
Uses the python packages face_recognition (dlib), opencv (camera only) and
numpy. Everything that decides a match works on a *frames iterator*, so tests
can feed pictures; the command line helper only ever feeds camera frames."""
import importlib.util
import re
import time

TOL = {"rgb": 0.42, "ir": 0.50}     # smaller = stricter (dlib distance)
NEED_HITS = 2                       # frames that must match, not just one
CAMERA_RE = re.compile(r"/dev/video[0-9]{1,3}")
REQUIRED = ("cv2", "numpy", "face_recognition", "face_recognition_models")


def engine_status():
    """{"ok": bool, "missing": [module names]} without importing them."""
    missing = [m for m in REQUIRED if importlib.util.find_spec(m) is None]
    return {"ok": not missing, "missing": missing}


def _fr():
    import face_recognition
    return face_recognition


def encode(rgb):
    """-> (128 floats or None, reason). Exactly one face is needed: two
    faces in the picture are refused, so a second person cannot trigger a match."""
    fr = _fr()
    boxes = fr.face_locations(rgb, number_of_times_to_upsample=1)
    if not boxes:
        return None, "no_face"
    if len(boxes) > 1:
        return None, "many_faces"
    enc = fr.face_encodings(rgb, known_face_locations=boxes, num_jitters=1)
    return ([float(x) for x in enc[0]], "ok") if enc else (None, "no_face")


def distance(known, enc):
    import numpy as np
    return float(np.min(np.linalg.norm(np.array(known) - np.array(enc), axis=1)))


def camera_frames(path, kind, seconds):
    """Yields RGB frames from the camera for `seconds`. A busy or missing
    camera ends quickly (nothing is yielded)."""
    import cv2
    if not CAMERA_RE.fullmatch(path or ""):
        return
    cap = cv2.VideoCapture(path, cv2.CAP_V4L2)
    try:
        if not cap.isOpened():
            return
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            ok, frame = cap.read()
            if not ok or frame is None:
                time.sleep(0.05)
                continue
            if frame.ndim == 2 or frame.shape[2] == 1:
                grey = frame if frame.ndim == 2 else frame[:, :, 0]
            else:
                grey = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) if kind == "ir" else None
            if kind == "ir" and grey is not None:      # IR frames are dark
                grey = cv2.createCLAHE(2.0, (8, 8)).apply(grey)
                frame = cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)
            elif grey is not None:
                frame = cv2.cvtColor(grey, cv2.COLOR_GRAY2BGR)
            yield cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    finally:
        cap.release()


def enroll(frames, shots=5, progress=None, min_gap=0.7, clock=time.monotonic):
    """Collects `shots` encodings from different moments. Returns the list
    (shorter if the frames ran out)."""
    got, last = [], None
    for rgb in frames:
        now = clock()
        if last is not None and now - last < min_gap:
            continue
        enc, why = encode(rgb)
        if enc is None:
            if progress:
                progress("retry", why)
            continue
        got.append(enc)
        last = now
        if progress:
            progress("shot", "%d/%d" % (len(got), shots))
        if len(got) >= shots:
            break
    return got


def verify(frames, known, kind="rgb", tol=None):
    """True when at least NEED_HITS frames are close enough to a stored face."""
    tol = tol if tol is not None else TOL.get(kind, TOL["rgb"])
    hits = 0
    for rgb in frames:
        enc, _why = encode(rgb)
        if enc is None:
            continue
        if distance(known, enc) <= tol:
            hits += 1
            if hits >= NEED_HITS:
                return True
    return False
