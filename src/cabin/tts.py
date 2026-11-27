"""Local Kokoro TTS: text -> 48 kHz stereo voice audio. No network."""

from __future__ import annotations

import numpy as np

from cabin import dsp
from cabin.config import Config
from cabin.text import apply_pronunciations, split_name


class Speaker:
    """Builds the Kokoro session on first use, then reuses it."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self._kokoro_inst = None

    def _kokoro(self):
        if self._kokoro_inst is None:
            cfg = self.cfg
            if not (cfg.model.exists() and cfg.voices.exists()):
                raise FileNotFoundError(
                    f"Kokoro model files are missing ({cfg.model}, {cfg.voices}). "
                    "Run `cabin download-models`.")
            import onnxruntime as ort
            from kokoro_onnx import Kokoro

            so = ort.SessionOptions()
            so.intra_op_num_threads = cfg.threads
            so.inter_op_num_threads = 1
            sess = ort.InferenceSession(str(cfg.model), so, providers=["CPUExecutionProvider"])
            self._kokoro_inst = Kokoro.from_session(sess, str(cfg.voices))
        return self._kokoro_inst

    def render(self, line: str) -> np.ndarray | None:
        """Spoken line only (48 kHz stereo, scaled by cfg.volume), or None if nothing to say."""
        if not line.strip():
            return None
        cfg = self.cfg
        k = self._kokoro()

        def voice(ph: str) -> np.ndarray:
            s, sr = k.create(ph, voice=cfg.voice, speed=cfg.speed, lang="en-us", is_phonemes=True)
            return dsp.polish_voice(s, sr)

        parts: list[np.ndarray] = []
        matched = split_name(line, cfg.user_name)
        if matched:
            # say the name on its own (clean pronunciation), short pause, then the rest
            if cfg.name_phonemes:
                name_ph = cfg.name_phonemes
            else:
                name_ph = apply_pronunciations(
                    k.tokenizer.phonemize(cfg.user_name, "en-us"), cfg.pronunciations)
            parts += [voice(name_ph), np.zeros((2, int(dsp.SR * 0.28)))]
            line = matched[1]
        if line.strip():
            ph = k.tokenizer.phonemize(line, "en-us")
            ph = apply_pronunciations(ph, cfg.pronunciations)
            parts.append(voice(ph))
        if not parts:
            return None
        return np.concatenate(parts, axis=1) * cfg.volume
