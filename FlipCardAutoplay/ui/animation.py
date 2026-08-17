from __future__ import annotations
import time
from typing import List, Callable, Optional, Dict, Any

class Tween:
    def __init__(self, start_val: float, end_val: float, duration: float, 
                 on_update: Callable[[float], None], on_complete: Optional[Callable[[], None]] = None):
        self.start_val = start_val
        self.end_val = end_val
        self.duration = duration
        self.on_update = on_update
        self.on_complete = on_complete
        self.start_time = time.time()
        self.finished = False

    def update(self):
        if self.finished:
            return
        elapsed = time.time() - self.start_time
        progress = min(1.0, elapsed / max(0.001, self.duration))
        # Quadratic ease-out formula
        eased = 1 - (1 - progress) * (1 - progress)
        current = self.start_val + (self.end_val - self.start_val) * eased
        self.on_update(current)
        if progress >= 1.0:
            self.finished = True
            if self.on_complete:
                self.on_complete()

class AnimationManager:
    def __init__(self):
        self.tweens: List[Tween] = []
        self.floating_texts: List[Dict[str, Any]] = []

    def add_tween(self, tween: Tween):
        self.tweens.append(tween)

    def add_floating_text(self, text: str, x: float, y: float, color: tuple = (231, 76, 60)):
        self.floating_texts.append({
            "text": text,
            "x": x,
            "y": y,
            "color": color,
            "alpha": 255,
            "start_time": time.time(),
            "duration": 1.2
        })

    def update(self):
        # Update active tweens
        self.tweens = [t for t in self.tweens if not t.finished]
        for t in self.tweens:
            t.update()

        # Update floating combat texts
        now = time.time()
        active_texts = []
        for ft in self.floating_texts:
            elapsed = now - ft["start_time"]
            if elapsed < ft["duration"]:
                ft["y"] -= 0.6  # float upwards slowly
                ft["alpha"] = max(0, int(255 * (1 - elapsed / ft["duration"])))
                active_texts.append(ft)
        self.floating_texts = active_texts
