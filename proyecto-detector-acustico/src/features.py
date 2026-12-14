"""
Extracción de características: espectrograma log-mel implementado solo con NumPy.

Se usa EXACTAMENTE el mismo código para entrenar (en la PC) y para inferir (en el
dispositivo), así se evita la diferencia entre entrenamiento y despliegue. Solo usa
FFT y una multiplicación de matrices, así que también se puede portar a C en un MCU
(por ejemplo con CMSIS-DSP en un ESP32).

Parámetros (ventana de análisis de 1 s):
    frecuencia de muestreo  16 000 Hz
    trama                   25 ms (400 muestras), ventana de Hann, FFT de 512
    salto                   10 ms (160 muestras)
    bandas mel              40 (de 20 Hz a 8 kHz)
    salida                  matriz (40, 98) en dB, normalizada con la media y desviación del entrenamiento
"""
import numpy as np

SR = 16000
WIN_SAMPLES = SR          # 1 s por ventana de clasificación
N_FFT = 512
FRAME = 400
HOP = 160
N_MELS = 40
FMIN, FMAX = 20.0, 8000.0
N_FRAMES = 1 + (WIN_SAMPLES - FRAME) // HOP   # 98


def _hz_to_mel(f):
    return 2595.0 * np.log10(1.0 + f / 700.0)


def _mel_to_hz(m):
    return 700.0 * (10 ** (m / 2595.0) - 1.0)


def mel_filterbank():
    """Banco de 40 filtros triangulares en escala mel, forma (40, 257)."""
    mels = np.linspace(_hz_to_mel(FMIN), _hz_to_mel(FMAX), N_MELS + 2)
    hz = _mel_to_hz(mels)
    bins = np.floor((N_FFT + 1) * hz / SR).astype(int)
    fb = np.zeros((N_MELS, N_FFT // 2 + 1), dtype=np.float32)
    for m in range(1, N_MELS + 1):
        l, c, r = bins[m - 1], bins[m], bins[m + 1]
        for k in range(l, c):
            fb[m - 1, k] = (k - l) / max(c - l, 1)
        for k in range(c, r):
            fb[m - 1, k] = (r - k) / max(r - c, 1)
    return fb


_FB = mel_filterbank()
_WINDOW = np.hanning(FRAME).astype(np.float32)


def logmel(x):
    """x: audio mono float32 de 16 000 muestras en [-1, 1] -> (40, 98) en dB."""
    x = np.asarray(x, dtype=np.float32)
    if len(x) < WIN_SAMPLES:
        x = np.pad(x, (0, WIN_SAMPLES - len(x)))
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(N_FRAMES)[:, None]
    frames = x[idx] * _WINDOW                              # (98, 400)
    spec = np.abs(np.fft.rfft(frames, n=N_FFT)) ** 2       # (98, 257) potencia
    mel = spec @ _FB.T                                     # (98, 40)
    return (10.0 * np.log10(mel + 1e-10)).T.astype(np.float32)   # (40, 98)


def normalize(feat, stats):
    return (feat - stats["mean"]) / stats["std"]


def to_model_input(x, stats):
    """Audio de 1 s -> tensor (1, 1, 40, 98) listo para el modelo."""
    return normalize(logmel(x), stats)[None, None].astype(np.float32)


def load_audio(path):
    """Lee un WAV, lo pasa a mono y lo remuestrea a 16 kHz."""
    import soundfile as sf
    from math import gcd
    from scipy.signal import resample_poly
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    if sr != SR:
        g = gcd(SR, sr)
        x = resample_poly(x, SR // g, sr // g).astype(np.float32)
    return x


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x)) + 1e-12))


FB_FULL_HOP = HOP


def full_logmel(x):
    """Log-mel de una señal larga completa (solo para visualizar), forma (40, T)."""
    n = 1 + (len(x) - FRAME) // HOP
    idx = np.arange(FRAME)[None, :] + HOP * np.arange(n)[:, None]
    spec = np.abs(np.fft.rfft(x[idx] * _WINDOW, n=N_FFT)) ** 2
    return (10.0 * np.log10(spec @ _FB.T + 1e-10)).T
