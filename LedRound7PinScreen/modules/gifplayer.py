import os
import time

FRAME_W = 240
FRAME_H = 240
FRAME_SIZE = FRAME_W * FRAME_H * 2


class AnimationPlayer:
    def __init__(self, display, anim_root="/anim", fps=12, switch_time=30):
        self.display = display
        self.frame_ms = 1000 // fps
        self.switch_ms = switch_time * 1000
        self.buf = bytearray(FRAME_SIZE)
        self.animations = self._find_animations(anim_root)
        if not self.animations:
            raise RuntimeError(f"No animations in {anim_root}")

    def _find_animations(self, root):
        animations = []
        for name, kind, *_ in sorted(os.ilistdir(root)):
            if kind == 0x4000:
                folder = f"{root}/{name}"
                frames = [f"{folder}/{f}" for f in sorted(os.listdir(folder)) if f.lower().endswith('.bmp')]
                if frames:
                    animations.append(frames)
        return animations

    def _load_frame(self, path):
        with open(path, "rb") as f:
            f.seek(10)
            f.seek(int.from_bytes(f.read(4), 'little'))
            if f.readinto(self.buf) != FRAME_SIZE:
                print("Incomplete frame", path)

    def _play(self, frames):
        start = time.ticks_ms()
        while True:
            for path in frames:
                frame_start = time.ticks_ms()
                self._load_frame(path)
                self.display.blit_buffer(self.buf, 0, 0, FRAME_W, FRAME_H)
                if time.ticks_diff(time.ticks_ms(), start) >= self.switch_ms:
                    return
                time.sleep_ms(max(0, self.frame_ms - time.ticks_diff(time.ticks_ms(), frame_start)))

    def play_all(self):
        while True:
            for frames in self.animations:
                self._play(frames)
