import io
import wave

import numpy as np
import pytest

from app import mms

onnx = pytest.importorskip("onnx")


def test_tokenize_intersperses_blanks_and_drops_unknown():
    ids = mms.tokenize("আমি, ভাত!")
    assert ids[0] == mms.PAD and ids[-1] == mms.PAD
    assert ids[1::2] == [mms.VOCAB[c] for c in "আমি ভাত"]
    assert all(i == mms.PAD for i in ids[0::2])
    # Nukta letters come out as base + nukta, which is how the vocab stores them.
    assert mms.VOCAB["়"] in mms.tokenize("সময়")


def _dummy_model(path):
    from onnx import TensorProto, helper

    # waveform = Cast(input_ids) * 0.001, shaped [1, N]: enough to test plumbing.
    nodes = [
        helper.make_node("Cast", ["input_ids"], ["f"], to=TensorProto.FLOAT),
        helper.make_node("Mul", ["f", "k"], ["waveform"]),
    ]
    graph = helper.make_graph(
        nodes, "g",
        [helper.make_tensor_value_info("input_ids", TensorProto.INT64, [1, None]),
         helper.make_tensor_value_info("attention_mask", TensorProto.INT64, [1, None])],
        [helper.make_tensor_value_info("waveform", TensorProto.FLOAT, [1, None])],
        [helper.make_tensor("k", TensorProto.FLOAT, [], [0.001])],
    )
    m = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)])
    m.ir_version = 8
    onnx.save(m, path)


def test_synthesize_runs_onnx_and_returns_wav(tmp_path, monkeypatch):
    _dummy_model(tmp_path / "model.onnx")
    monkeypatch.setattr(mms, "CACHE", tmp_path)
    monkeypatch.setattr(mms, "_session", None)
    data = mms.synthesize("আমি ভাত খাই।")
    with wave.open(io.BytesIO(data)) as w:
        assert w.getframerate() == 16000
        frames = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2")
    assert len(frames) == len(mms.tokenize("আমি ভাত খাই।"))
    assert frames.max() > 0
