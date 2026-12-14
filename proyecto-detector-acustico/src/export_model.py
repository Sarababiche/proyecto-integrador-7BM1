"""
Exporta la CNN entrenada a ONNX FP32 y la cuantiza a INT8 (cuantización estática).

Uso:  python src/export_model.py
Salida: models/audio_cnn_fp32.onnx, models/audio_cnn_int8.onnx

La calibración usa 300 ventanas del conjunto de ENTRENAMIENTO (nunca de prueba),
balanceadas por clase, para estimar los rangos de las activaciones.
"""
import json
import os

import numpy as np
import torch
from onnxruntime.quantization import (CalibrationDataReader, QuantFormat,
                                      QuantType, quantize_static)
from onnxruntime.quantization.shape_inference import quant_pre_process

from features import logmel
from model import TinyAudioCNN


class Reader(CalibrationDataReader):
    def __init__(self, feats):
        self.it = iter([{"logmel": f[None, None]} for f in feats])

    def get_next(self):
        return next(self.it, None)


def main():
    stats = json.load(open("models/feature_stats.json"))
    model = TinyAudioCNN()
    model.load_state_dict(torch.load("models/audio_cnn.pt", map_location="cpu"))
    model.eval()

    fp32, int8 = "models/audio_cnn_fp32.onnx", "models/audio_cnn_int8.onnx"
    dummy = torch.zeros(1, 1, 40, 98)
    torch.onnx.export(model, dummy, fp32, input_names=["logmel"], output_names=["logits"],
                      opset_version=17, dynamo=False)
    print("ONNX FP32:", fp32)

    tr = np.load("data/train.npz")
    X_tr, y_tr = tr["X"], tr["y"]          # se cargan una sola vez
    rng = np.random.default_rng(0)
    idx = np.concatenate([rng.choice(np.where(y_tr == c)[0], 75) for c in range(4)])
    feats = [((logmel(X_tr[i]) - stats["mean"]) / stats["std"]).astype(np.float32)
             for i in idx]

    prep = fp32.replace(".onnx", "_prep.onnx")
    quant_pre_process(fp32, prep)
    quantize_static(prep, int8, Reader(feats), quant_format=QuantFormat.QDQ,
                    activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8,
                    per_channel=True)
    os.remove(prep)
    for p in (fp32, int8):
        print(f"  {p}: {os.path.getsize(p) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
