import matplotlib.pyplot as plt
import numpy as np
from scipy.signal import savgol_filter, medfilt, butter, filtfilt
import math
import io
import base64
import os

# ==========================================
# 2. ALGORITMA: BASELINE WANDER REMOVAL
# ==========================================
def remove_baseline_wander(data, fs):
    """
    Menggunakan Two-Stage Median Filter untuk menstabilkan garis isoelektrik
    tanpa merusak kemiringan segmen ST (Aman untuk deteksi Iskemia).
    """
    # Tahap 1: Hilangkan kompleks QRS (Window ~200ms)
    window1 = int(0.2 * fs) | 1 
    baseline_temp = medfilt(data, kernel_size=window1)
    
    # Tahap 2: Haluskan sisa baseline (Window ~600ms)
    window2 = int(0.6 * fs) | 1
    baseline_wander = medfilt(baseline_temp, kernel_size=window2)
    
    # Kurangkan baseline wander dari sinyal asli
    corrected_data = data - baseline_wander
    
    return corrected_data

def smooth_high_freq_noise(data, fs):
    """
    Membersihkan 'gerigi' menggunakan LowPass + Savitzky-Golay.
    DILENGKAPI SAFETY CHECK AGAR TIDAK ERROR JIKA FS RENDAH.
    """
    nyquist = 0.5 * fs
    cutoff = 45.0 # Target Cutoff Hz
    
    # --- SAFETY FIX: Hindari ValueError ---
    # Jika sampling rate drop (misal karena auto-correct ke 88Hz),
    # Nyquist jadi 44Hz. Cutoff 45Hz akan bikin crash.
    # Kita set cutoff maksimal 90% dari Nyquist.
    if cutoff >= nyquist:
        cutoff = nyquist * 0.9 
    
    # 1. Butterworth Low Pass
    b, a = butter(2, cutoff / nyquist, btype='low')
    lp_data = filtfilt(b, a, data)
    
    # 2. Savitzky-Golay (Smoothing estetika)
    window_len = 7 if fs < 200 else 15
    # Pastikan window tidak melebihi panjang data
    if window_len > len(lp_data):
        window_len = len(lp_data) - 1 | 1
        
    if window_len < 3: window_len = 3 # Minimal window
        
    smoothed = savgol_filter(lp_data, window_length=window_len, polyorder=3)
    
    return smoothed

# ==========================================
# 3. VISUALISASI EKG KLINIS (CHUNKING)
# ==========================================
def generate_ecg_images(ecg_data_json, output_dir, file_prefix):
    if not ecg_data_json.get('samples'):
        raise ValueError("Data 'samples' kosong.")

    raw_samples = np.array(ecg_data_json['samples'])
    fs_meta = ecg_data_json['sample_rate_hz']

    # --- A. CEK SAMPLE RATE ---
    threshold = np.percentile(raw_samples, 95)
    peaks = np.where(raw_samples > threshold)[0]
    
    real_fs = fs_meta
    if len(peaks) > 5:
        # Filter peaks yang terlalu dekat
        clean_peaks = [peaks[0]]
        for p in peaks[1:]:
            if p - clean_peaks[-1] > 20: clean_peaks.append(p)
        
        if len(clean_peaks) > 1:
            avg_dist = np.median(np.diff(clean_peaks))
            bpm_calc = 60 / (avg_dist / fs_meta)
            
            # Jika BPM > 180 (biasanya karena noise 50Hz terdeteksi sebagai beat),
            # kita koreksi FS agar grafik tidak terlalu rapat
            if bpm_calc > 180:
                real_fs = int(avg_dist / (60 / 100)) # Asumsi visualisasi 100 BPM
    
    # --- B. SIGNAL PROCESSING ---
    baseline_corrected = remove_baseline_wander(raw_samples, real_fs)
    final_signal = smooth_high_freq_noise(baseline_corrected, real_fs)
    
    # --- C. AUTO GAIN ---
    signal_min = np.percentile(final_signal, 1)
    signal_max = np.percentile(final_signal, 99)
    ptp = signal_max - signal_min
    
    # Target visual: QRS mengisi 3-4 kotak besar (~1.5mV)
    gain_correct = 2.0 / ptp if ptp > 0 else 1.0
    
    # Konversi ke mV
    ecg_mv = final_signal * gain_correct
    
    # --- D. PLOTTING PER 10 DETIK ---
    chunk_sec = 10.0
    samples_per_chunk = int(chunk_sec * real_fs)
    total_chunks = math.ceil(len(ecg_mv) / samples_per_chunk)
    
    filenames = []

    for i in range(total_chunks):
        start = i * samples_per_chunk
        end = min((i + 1) * samples_per_chunk, len(ecg_mv))
        segment = ecg_mv[start:end]
        
        if len(segment) < 10: continue

        # Time vector
        t_vec = np.linspace(0, len(segment)/real_fs, len(segment))
        duration = t_vec[-1]
        
        # Setup Figure
        paper_speed = 25.0 # mm/s
        w_mm = duration * paper_speed
        h_mm = 60 # mm
        
        fig, ax = plt.subplots(figsize=(w_mm/25.4, h_mm/25.4), dpi=300)
        
        # Grid settings
        ax.set_xlim(0, duration)
        ax.set_ylim(-2.5, 2.5) 
        
        # --- GRID SYSTEM (Kertas EKG) ---
        # 1. Minor Grid (Kotak Kecil 1mm)
        ax.xaxis.set_minor_locator(plt.MultipleLocator(0.04)) # 0.04s
        ax.yaxis.set_minor_locator(plt.MultipleLocator(0.1))  # 0.1mV
        ax.grid(which='minor', color='#ffb3b3', linestyle='-', linewidth=0.3, alpha=0.8)
        
        # 2. Major Grid (Kotak Besar 5mm)
        ax.xaxis.set_major_locator(plt.MultipleLocator(0.2)) # 0.2s
        ax.yaxis.set_major_locator(plt.MultipleLocator(0.5))  # 0.5mV
        ax.grid(which='major', color='#ff4d4d', linestyle='-', linewidth=0.8, alpha=0.8)
        
        # GARIS ISOELEKTRIK (Hijau tipis di 0)
        ax.axhline(0, color='green', linewidth=0.5, alpha=0.3, linestyle='--')
        
        # Plot Sinyal
        ax.plot(t_vec, segment, color='black', linewidth=0.7, antialiased=True)
        
        # Info Box
        info = (f"SEGMENT {i+1} | Time: {i*10}s - {i*10+duration:.1f}s")
        ax.text(0.05, 2.1, info, fontsize=6, color='blue', 
                bbox=dict(facecolor='white', alpha=0.8, edgecolor='none'))
        
        # Clean Axis (Hilangkan Angka, Sisakan Grid)
        ax.set_xticklabels([])
        ax.set_yticklabels([])
        ax.tick_params(length=0) # Hilangkan tick mark yang menonjol keluar
        
        # Simpan Gambar ke Disk
        filename = f"{file_prefix}_{i}.png"
        filepath = os.path.join(output_dir, filename)
        
        plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
        plt.savefig(filepath, format='png', dpi=300, bbox_inches='tight', pad_inches=0)
        plt.close(fig)
        
        filenames.append(filename)
        
    return filenames
