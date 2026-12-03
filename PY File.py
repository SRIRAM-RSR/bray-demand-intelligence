import numpy as np
from pydantic import BaseModel
from numpy.typing import NDArray
from collections.abc import Iterator
from constants import (CHANNELS, PY_AUDIO_FORMAT, SAMPLING_RATE, CHUNK_SIZE,
                       HWD_MODEL_PATH, FEAT_EXT_MODEL_PATH, FRAME_SIZE, FRAME_SHIFT, SAMPLING_RATE_INDEX,
                       THRESH_1, THRESH_2, FRAMES_1, FRAMES_2, GAP)

ArrayF32 = NDArray[np.float32]


class StreamConfig(BaseModel):
    channels: int = CHANNELS
    pyaudio_format: int = PY_AUDIO_FORMAT
    s_rate: int = SAMPLING_RATE
    chunk_size: int = CHUNK_SIZE


class PostProcessConfig(BaseModel):
    thresh_1: float = THRESH_1
    frames_1: int = FRAMES_1
    thresh_2: float = THRESH_2
    frames_2: int = FRAMES_2
    gap: int = GAP


class InferenceConfig(BaseModel):
    sampling_rate_index: int = SAMPLING_RATE_INDEX
    frame_shift: int = FRAME_SHIFT
    frame_size: int = FRAME_SIZE
    feat_ext_model_path: str = FEAT_EXT_MODEL_PATH
    hwd_model_path: str = HWD_MODEL_PATH
    post_processing_config: PostProcessConfig = PostProcessConfig()


class Framer:
    # The constructor.
    def __init__(self, frame_size: int, frame_shift: int) -> None:
        self.frame_size = frame_size
        self.frame_shift = frame_shift
        self.prev_samples = np.zeros(0, dtype=np.float32)

    # Implementation for a sliding window over the collected audio frames.
    # Below method acts like an iterator yielding individual window frames.
    def get_frames(self, samples: ArrayF32) -> Iterator[ArrayF32]:
        combined = np.hstack((self.prev_samples, samples))  # (800)
        start = 0
        end = start + self.frame_size   # 1024
        while end <= combined.shape[0]:  # 1024 <= 800
            frame = combined[start:end]
            yield frame
            start += self.frame_shift
            end = start + self.frame_size
        self.prev_samples = combined[start:]

    def clear(self) -> None:
        self.prev_samples = np.zeros(0, dtype=np.float32)

    # Below function gives all the window frames at once.
    def get_frames_stacked(self, samples: ArrayF32) -> ArrayF32:
        frames = list(self.get_frames(samples))
        return np.vstack(frames) if frames else []


def get_framer(frame_size: int = FRAME_SIZE, frame_shift: int = FRAME_SHIFT):
    return Framer(frame_size=frame_size, frame_shift=frame_shift)

