# Secure-Steganography-System-with-Encryption
A cutting-edge PyQt5 desktop application that merges AES-EAX cryptography, LZMA compression, and LSB Steganography with advanced Red Team Forensic Steganalysis tools.


## 📖 Project Description

**Secure Steganography System with Encryption** is a comprehensive, dual-purpose cyber security toolkit built in Python. Designed with a sleek, premium dark-themed PyQt5 GUI, this application bridges the gap between secure data hiding (Defense) and forensic investigation (Offense/Red Teaming).

Unlike traditional steganography tools that merely hide plain text, this system ensures maximum data confidentiality by combining multi-layered cryptography with advanced pixel-level and audio-wave manipulation. Furthermore, it empowers forensic analysts to detect hidden payloads using industry-standard steganalysis techniques.

---

## 🚀 Key Modules & Architecture

### 1. 🔒 Secure Encoding (Data Hiding - Defense)
* **High-Grade Cryptography:** Payload files are first hashed using **SHA-256** and encrypted using **AES-256 in EAX mode** (Authenticated Encryption), ensuring tamper-proof security and integrity verification.
* **Super Compression:** Utilizes **LZMA** compression algorithms to significantly shrink the encrypted file size before injection, preserving maximum carrier capacity.
* **Spatial Domain Steganography (Image):** Embeds the binary payload into the **Least Significant Bits (LSB)** of PNG image pixels seamlessly, leaving no visible traces to the naked eye.
* **Temporal Domain Steganography (Audio):** Modifies the LSB of 16-bit PCM samples in WAV audio tracks, hiding data within natural audio frequencies without introducing audible distortion.

### 2. 🕵️ Forensic Steganalysis (Detection - Offense)
* **LSB Bit-Plane Extractor:** A powerful forensic tool that isolates and amplifies the lowest bit-plane of a suspect image (`(img & 1) * 255`). If encrypted data is hidden, it immediately visualizes the pattern as high-density cryptographic **TV Static/Noise**, distinguishing it from clean images.
* **RGB Histogram Forensic Analysis:** Computes and plots the frequency distribution of Red, Green, and Blue pixel channels. It allows analysts to pinpoint artificial spikes, sudden frequency drops, or anomalies caused by data embedding.

---

## 🛠️ Tech Stack & Libraries
- **GUI Framework:** PyQt5 (Premium Fusion Dark Theme)
- **Core Processing:** OpenCV (`cv2`), NumPy
- **Cryptography:** PyCryptodome (`Crypto.Cipher.AES`, `hashlib`)
- **Audio Processing:** Pydub, Imageio-FFmpeg
- **Data Visualizations:** Matplotlib
- **Compression:** LZMA
