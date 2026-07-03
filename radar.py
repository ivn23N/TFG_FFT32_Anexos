# Radar

import numpy as np
import matplotlib.pyplot as plt


# PARÁMETROS
c = 3e8

B  = 20e6          # 20 MHz
T  = 1e-3          # 1 ms
S  = B / T         # slope

fs = 256e3           # 256 kHz
N  = int(T * fs)
t  = np.arange(N) / fs

f0 = 0             # frecuencia inicial del chirp (en banda base)

# Targets: (distancia [m], amplitud)
targets = [
    (30.0, 1.6), 
]

# Definir dBs
snr_db = 5

# FUNCIONES

# Funcion ruido SNR:
def signal_power(signal):
    return np.mean(np.abs(signal)**2)

def noise_std_from_snr(signal, snr_db):
    snr_linear = 10**(snr_db / 10)
    P_signal = signal_power(signal)
    P_noise = P_signal / snr_linear
    noise_std = np.sqrt(P_noise / 2)   # Ruido complejo
    return noise_std

def generate_chirp(t, f0, S):
    phase = 2 * np.pi * (f0 * t + 0.5 * S * t**2)
    return np.exp(1j * phase)

def generate_rx_from_targets(t, f0, S, targets, c):
    rx = np.zeros_like(t, dtype=complex)

    for R, A in targets:
        tau = 2 * R / c   # monostático
        t_delayed = t - tau

        valid = t_delayed >= 0

        phase = 2 * np.pi * (f0 * t_delayed[valid] + 0.5 * S * t_delayed[valid]**2)
        echo = np.exp(1j * phase)

        rx[valid] += A * echo

    return rx

def add_noise(signal, noise_std):
    noise = noise_std * (np.random.randn(len(signal)) + 1j * np.random.randn(len(signal)))
    return signal + noise

def lowpass_filter_freq_domain(signal, fs, cutoff_hz):
    SIGNAL = np.fft.fft(signal)
    freqs = np.fft.fftfreq(len(signal), d=1/fs)

    mask = np.abs(freqs) <= cutoff_hz
    SIGNAL_filtered = SIGNAL * mask

    return np.fft.ifft(SIGNAL_filtered)

def compute_fft(signal, fs, zero_padding_factor=8):
    # quitar DC
    signal = signal - np.mean(signal)

    # ventana
    window = np.hanning(len(signal))
    signal_win = signal * window

    # zero padding (FTT mas larga que la original)
    N_fft = zero_padding_factor * len(signal)
    #N_fft = 32

    FFT = np.fft.fft(signal_win, n=N_fft)
    mag = np.abs(FFT)
    freqs = np.fft.fftfreq(N_fft, d=1/fs)

    pos = freqs >= 0
    return freqs[pos], mag[pos]

# 1) GENERAR TX
tx = generate_chirp(t, f0, S)

# 2) GENERAR RX
rx = generate_rx_from_targets(t, f0, S, targets, c)

# 3) AÑADIR RUIDO
noise_std = noise_std_from_snr(rx, snr_db)
rx_noisy = add_noise(rx, noise_std)

# 4) MEZCLA -> BEAT
beat = tx * np.conj(rx_noisy)
# beat[n] = A1*exp(j2πf1n/fs) + A2*exp(j2πf2n/fs) + ruido

# 5) FILTRO PASO BAJO
R_max = 100.0
tau_max = 2 * R_max / c
f_beat_max = S * tau_max

cutoff = 1.5 * f_beat_max
beat_filt = lowpass_filter_freq_domain(beat, fs, cutoff)

# 6) FFT
freqs_pos, mag_pos = compute_fft(beat_filt, fs, zero_padding_factor=8)
ranges = (c * freqs_pos) / (2 * S)


# 7) DETECCIÓN DE PICOS

# limitar la búsqueda al rango útil
valid_range = (ranges >= 0) & (ranges <= R_max)
mag_det = mag_pos[valid_range]
ranges_det = ranges[valid_range]

# mitad inferior del espectro para evitar que los picos lo inflen
sorted_mag = np.sort(mag_det)
noise_floor = np.mean(sorted_mag[:len(sorted_mag)//2])
# umbral de detección

threshold = 4 * noise_floor

# resolución en distancia por bin FFT
range_bin = ranges_det[1] - ranges_det[0]

# separación mínima entre picos [m]
min_separation_m = 5.0
min_separation_bins = max(1, int(min_separation_m / range_bin))

# búsqueda de máximos locales por encima del umbral
candidate_indices = []
for i in range(1, len(mag_det)-1):
    if mag_det[i] > mag_det[i-1] and mag_det[i] > mag_det[i+1] and mag_det[i] > threshold:
        candidate_indices.append(i)

# ordenar por magnitud descendente
candidate_indices = sorted(candidate_indices, key=lambda i: mag_det[i], reverse=True)

# quedarse con picos suficientemente separados
peak_indices_det = []
for idx in candidate_indices:
    if all(abs(idx - p) > min_separation_bins for p in peak_indices_det):
        peak_indices_det.append(idx)

# ordenar por distancia
peak_indices_det = sorted(peak_indices_det)

print("Umbral usado:", threshold)
print("Suelo de ruido estimado:", noise_floor)

print("Targets teóricos:")
for R, A in targets:
    tau = 2 * R / c
    f_b = S * tau
    print(f"  R = {R:.2f} m, A = {A:.2f} -> f_beat = {f_b:.1f} Hz")

print("\nPicos detectados:")
for idx in peak_indices_det:
    print(f"  f = {freqs_pos[valid_range][idx]:.1f} Hz  ->  R = {ranges_det[idx]:.2f} m")


# PLOTS

#Chirp
plt.figure()
plt.plot(np.real(tx[:500]))
plt.title("Chirp Tx (parte real) - primeras 500 muestras")
plt.xlabel("Muestra")
plt.ylabel("Amplitud")
plt.grid(True)

#RX
plt.figure()
plt.plot(np.real(rx_noisy[:500]))
plt.title("Rx con ruido (parte real) - primeras 500 muestras")
plt.xlabel("Muestra")
plt.ylabel("Amplitud")
plt.grid(True)

#Beat
plt.figure()
plt.plot(np.real(beat[:500]), label="Beat sin filtrar")
plt.plot(np.real(beat_filt[:500]), label="Beat filtrado")
plt.title("Beat temporal (parte real)")
plt.xlabel("Muestra")
plt.ylabel("Amplitud")
plt.legend()
plt.grid(True)

#FTT
plt.figure()
plt.plot(ranges, mag_pos)
plt.title("FFT vs distancia")
plt.xlabel("Distancia [m]")
plt.ylabel("Magnitud")
plt.xlim(0, 100)
plt.grid(True)

for idx in peak_indices_det:
    plt.axvline(ranges[idx], linestyle='--')

plt.show()

#eje niveles de ruido / probabilidad de detectar blanco