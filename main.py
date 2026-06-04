import sys, os, traceback
import cv2
import numpy as np
import lzma
import matplotlib.pyplot as plt # <-- NEW: For Steganalysis Histograms

# --- SILENT FFMPEG BYPASS ---
import imageio_ffmpeg
import pydub
from pydub import AudioSegment
pydub.AudioSegment.converter = imageio_ffmpeg.get_ffmpeg_exe()
# ----------------------------

from Crypto.Cipher import AES
from hashlib import sha256
from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt

# ==========================================
# 1. SUPER COMPRESSION & ENCRYPTION
# ==========================================
def generate_key(password): 
    return sha256(password.encode()).digest()

def encrypt_and_compress(file_path, password):
    name = os.path.basename(file_path).encode('utf-8')
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    
    combined_bytes = name + b"|||" + file_bytes
    compressed = lzma.compress(combined_bytes, preset=3)
    
    key = generate_key(password)
    cipher = AES.new(key, AES.MODE_EAX)
    ciphertext, tag = cipher.encrypt_and_digest(compressed)
    
    return cipher.nonce + tag + ciphertext

def decrypt_and_decompress(enc_bytes, password):
    key = generate_key(password)
    nonce, tag, ciphertext = enc_bytes[:16], enc_bytes[16:32], enc_bytes[32:]
    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)
    compressed = cipher.decrypt_and_verify(ciphertext, tag)
    
    combined_bytes = lzma.decompress(compressed)
    name, file_bytes = combined_bytes.split(b"|||", 1)
    
    return name.decode('utf-8'), file_bytes

# ==========================================
# 2. IMAGE STEGANOGRAPHY
# ==========================================
def get_image_capacity(path):
    img = cv2.imread(path)
    return img.size // 8

def encode_image(path, enc_bytes, out):
    img = cv2.imread(path)
    data_to_hide = enc_bytes + b"####"
    binary_data = np.unpackbits(np.frombuffer(data_to_hide, dtype=np.uint8))
    flat_img = img.flatten()
    
    if len(binary_data) > len(flat_img):
        raise ValueError("File is too large for this image!")
        
    flat_img[:len(binary_data)] = (flat_img[:len(binary_data)] & 254) | binary_data
    img = flat_img.reshape(img.shape)
    cv2.imwrite(out, img, [cv2.IMWRITE_PNG_COMPRESSION, 3])

def decode_image(path):
    img = cv2.imread(path)
    flat_img = img.flatten()
    lsbs = flat_img & 1
    bytes_data = np.packbits(lsbs)
    
    byte_str = bytes_data.tobytes()
    end_idx = byte_str.find(b"####")
    if end_idx != -1:
        return byte_str[:end_idx]
    raise ValueError("No hidden data found or image is corrupted!")

# ==========================================
# 3. AUDIO STEGANOGRAPHY
# ==========================================
def encode_audio(path, enc_bytes, out):
    audio = AudioSegment.from_file(path)
    audio = audio.set_sample_width(2) 
    samples = np.array(audio.get_array_of_samples())
    
    data_to_hide = enc_bytes + b"####"
    binary_data = np.unpackbits(np.frombuffer(data_to_hide, dtype=np.uint8))
    
    if len(binary_data) > len(samples):
        raise ValueError("File is too large for this audio track!")
        
    samples[:len(binary_data)] = (samples[:len(binary_data)] & ~1) | binary_data
    encoded_audio = audio._spawn(samples.tobytes())
    encoded_audio.export(out, format="wav")

def decode_audio(path):
    audio = AudioSegment.from_file(path)
    samples = np.array(audio.get_array_of_samples())
    lsbs = samples & 1
    bytes_data = np.packbits(lsbs.astype(np.uint8))
    
    byte_str = bytes_data.tobytes()
    end_idx = byte_str.find(b"####")
    if end_idx != -1:
        return byte_str[:end_idx]
    raise ValueError("No hidden data found or audio is corrupted!")

# ==========================================
# 4. PROFESSIONAL GUI INTERFACE
# ==========================================
PREMIUM_STYLE = """
QWidget {
    background-color: #121212;
    color: #E0E0E0;
    font-family: 'Segoe UI', Helvetica, sans-serif;
    font-size: 14px;
}
QTabWidget::pane {
    border: 1px solid #2D2D2D;
    border-radius: 8px;
    background: #1A1A1A;
    margin-top: -1px;
}
QTabBar::tab {
    background: #252525;
    color: #888888;
    padding: 12px 20px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
    font-weight: bold;
}
QTabBar::tab:selected {
    background: #1A1A1A;
    color: #00D2FF;
    border-bottom: 2px solid #00D2FF;
}
QTabBar::tab:hover:!selected { background: #2A2A2A; color: #FFFFFF; }

QGroupBox {
    border: 1px solid #333333;
    border-radius: 8px;
    margin-top: 20px;
    padding-top: 15px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 10px;
    color: #00D2FF;
    font-weight: bold;
}
QPushButton {
    background-color: #2D2D2D;
    border: 1px solid #444444;
    border-radius: 6px;
    padding: 10px 15px;
    color: #FFFFFF;
}
QPushButton:hover { background-color: #3D3D3D; border: 1px solid #666666; }
QPushButton:pressed { background-color: #555555; }

/* Custom Action Buttons */
QPushButton#primaryAction { background-color: #005A9E; border: 1px solid #0078D7; font-weight: bold; }
QPushButton#primaryAction:hover { background-color: #0078D7; }

QPushButton#successAction { background-color: #0D6832; border: 1px solid #107C41; font-weight: bold; }
QPushButton#successAction:hover { background-color: #107C41; }

QPushButton#dangerAction { background-color: #8B0000; border: 1px solid #B22222; font-weight: bold; }
QPushButton#dangerAction:hover { background-color: #B22222; }

QLineEdit {
    background-color: #252525;
    border: 1px solid #444444;
    border-radius: 6px;
    padding: 10px;
    color: #FFFFFF;
}
QLineEdit:focus { border: 1px solid #00D2FF; }
"""

class App(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Secure Steganography System with Encryption")
        self.setMinimumSize(850, 700)
        self.setStyleSheet(PREMIUM_STYLE)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)

        header = QLabel("Secure Steganography System with Encryption")
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("font-size: 24px; font-weight: 900; color: #FFFFFF; letter-spacing: 2px; padding-bottom: 10px;")
        main_layout.addWidget(header)

        tabs = QTabWidget()
        tabs.addTab(self.build_image_tab(), "🖼️ Image (Hide)")
        tabs.addTab(self.build_audio_tab(), "🎧 Audio (Hide)")
        tabs.addTab(self.build_analysis_tab(), "🕵️ Steganalysis (Detect)") # NEW TAB
        main_layout.addWidget(tabs)

        self.setLayout(main_layout)

    def build_image_tab(self):
        tab = QWidget(); layout = QVBoxLayout(); layout.setSpacing(15); layout.setContentsMargins(20, 20, 20, 20)
        self.img = ""; self.file = ""; self.dimg = ""

        # ENCODE
        group_encode = QGroupBox("🔒 ENCODE File")
        v_enc = QVBoxLayout(); v_enc.setSpacing(10)
        
        h1 = QHBoxLayout()
        b1 = QPushButton("1. Select Cover Image"); b1.clicked.connect(self.sel_img)
        self.lbl_img = QLabel("No image selected"); self.lbl_img.setStyleSheet("color: #888888;")
        h1.addWidget(b1); h1.addWidget(self.lbl_img); h1.addStretch(); v_enc.addLayout(h1)

        h2 = QHBoxLayout()
        b2 = QPushButton("2. Select File to Hide"); b2.clicked.connect(self.sel_file)
        self.lbl_file = QLabel("No file selected"); self.lbl_file.setStyleSheet("color: #888888;")
        h2.addWidget(b2); h2.addWidget(self.lbl_file); h2.addStretch(); v_enc.addLayout(h2)

        self.p1 = QLineEdit(); self.p1.setPlaceholderText("Enter a strong encryption password..."); self.p1.setEchoMode(QLineEdit.Password); v_enc.addWidget(self.p1)
        b3 = QPushButton("ENCRYPT File"); b3.setObjectName("primaryAction"); b3.clicked.connect(self.img_encode); v_enc.addWidget(b3)
        group_encode.setLayout(v_enc); layout.addWidget(group_encode)

        # DECODE
        group_decode = QGroupBox("🔓 DECODE")
        v_dec = QVBoxLayout(); v_dec.setSpacing(10)

        h3 = QHBoxLayout()
        b4 = QPushButton("1. Select Infected Image"); b4.clicked.connect(self.sel_dimg)
        self.lbl_dimg = QLabel("No image selected"); self.lbl_dimg.setStyleSheet("color: #888888;")
        h3.addWidget(b4); h3.addWidget(self.lbl_dimg); h3.addStretch(); v_dec.addLayout(h3)

        self.p2 = QLineEdit(); self.p2.setPlaceholderText("Enter decryption password..."); self.p2.setEchoMode(QLineEdit.Password); v_dec.addWidget(self.p2)
        b5 = QPushButton("DECRYPT FILE"); b5.setObjectName("successAction"); b5.clicked.connect(self.img_decode); v_dec.addWidget(b5)
        group_decode.setLayout(v_dec); layout.addWidget(group_decode)

        layout.addStretch(); tab.setLayout(layout)
        return tab

    def build_audio_tab(self):
        tab = QWidget(); layout = QVBoxLayout(); layout.setSpacing(15); layout.setContentsMargins(20, 20, 20, 20)
        self.audio = ""; self.afile = ""; self.da = ""

        # ENCODE
        group_encode = QGroupBox("🔒 ENCODE File")
        v_enc = QVBoxLayout(); v_enc.setSpacing(10)
        
        h1 = QHBoxLayout()
        b1 = QPushButton("1. Select Cover Audio"); b1.clicked.connect(self.sel_audio)
        self.lbl_audio = QLabel("No audio selected"); self.lbl_audio.setStyleSheet("color: #888888;")
        h1.addWidget(b1); h1.addWidget(self.lbl_audio); h1.addStretch(); v_enc.addLayout(h1)

        h2 = QHBoxLayout()
        b2 = QPushButton("2. Select File to Hide"); b2.clicked.connect(self.sel_afile)
        self.lbl_afile = QLabel("No file selected"); self.lbl_afile.setStyleSheet("color: #888888;")
        h2.addWidget(b2); h2.addWidget(self.lbl_afile); h2.addStretch(); v_enc.addLayout(h2)

        self.pa = QLineEdit(); self.pa.setPlaceholderText("Enter a strong encryption password..."); self.pa.setEchoMode(QLineEdit.Password); v_enc.addWidget(self.pa)
        b3 = QPushButton("ENCRYPT FILE"); b3.setObjectName("primaryAction"); b3.clicked.connect(self.audio_encode); v_enc.addWidget(b3)
        group_encode.setLayout(v_enc); layout.addWidget(group_encode)

        # DECODE
        group_decode = QGroupBox("🔓 DECODE")
        v_dec = QVBoxLayout(); v_dec.setSpacing(10)

        h3 = QHBoxLayout()
        b4 = QPushButton("1. Select Infected Audio"); b4.clicked.connect(self.sel_da)
        self.lbl_da = QLabel("No audio selected"); self.lbl_da.setStyleSheet("color: #888888;")
        h3.addWidget(b4); h3.addWidget(self.lbl_da); h3.addStretch(); v_dec.addLayout(h3)

        self.pb = QLineEdit(); self.pb.setPlaceholderText("Enter decryption password..."); self.pb.setEchoMode(QLineEdit.Password); v_dec.addWidget(self.pb)
        b5 = QPushButton("DECRYPT FILE"); b5.setObjectName("successAction"); b5.clicked.connect(self.audio_decode); v_dec.addWidget(b5)
        group_decode.setLayout(v_dec); layout.addWidget(group_decode)

        layout.addStretch(); tab.setLayout(layout)
        return tab

    # ==========================================
    # NEW FEATURE: STEGANALYSIS TAB
    # ==========================================
    def build_analysis_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        self.target_img = ""

        group_analysis = QGroupBox("FORENSIC STEGANALYSIS (Red Team - Offense)")
        group_analysis.setStyleSheet("QGroupBox::title { color: #FF4444; }")
        v_ana = QVBoxLayout()
        v_ana.setSpacing(15)
        
        # Explain to the user how this works
        info_lbl = QLabel(
            "Detect hidden data inside an image. If data is hidden using LSB Steganography, "
            "the LSB Extractor will reveal a layer of bright, random 'TV Static'. "
            "A clean image will usually show smooth colors or solid black."
        )
        info_lbl.setWordWrap(True)
        info_lbl.setStyleSheet("color: #CCCCCC; font-style: italic;")
        v_ana.addWidget(info_lbl)

        h1 = QHBoxLayout()
        b1 = QPushButton("1. Select Suspect Image")
        b1.clicked.connect(self.sel_target_img)
        self.lbl_target = QLabel("No image selected")
        self.lbl_target.setStyleSheet("color: #888888;")
        h1.addWidget(b1); h1.addWidget(self.lbl_target); h1.addStretch()
        v_ana.addLayout(h1)

        b2 = QPushButton("🔍 EXTRACT LSB PLANE (Detect Hidden Data)")
        b2.setObjectName("dangerAction")
        b2.clicked.connect(self.run_lsb_analysis)
        v_ana.addWidget(b2)
        
        b3 = QPushButton("📊 GENERATE RGB HISTOGRAM (Detect Anomalies)")
        b3.setObjectName("dangerAction")
        b3.clicked.connect(self.run_histogram_analysis)
        v_ana.addWidget(b3)

        group_analysis.setLayout(v_ana)
        layout.addWidget(group_analysis)
        layout.addStretch()
        tab.setLayout(layout)
        return tab

    # --- UI FILE SELECTION ---
    def sel_img(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Cover Image", "", "Images (*.png *.jpg *.jpeg)")
        if f: self.img = f; self.lbl_img.setText(os.path.basename(f)); self.lbl_img.setStyleSheet("color: #00D2FF;")

    def sel_file(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select File to Hide", "")
        if f: self.file = f; self.lbl_file.setText(os.path.basename(f)); self.lbl_file.setStyleSheet("color: #00D2FF;")

    def sel_dimg(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Stego Image", "", "Images (*.png)")
        if f: self.dimg = f; self.lbl_dimg.setText(os.path.basename(f)); self.lbl_dimg.setStyleSheet("color: #107C41;")

    def sel_audio(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Cover Audio", "", "Audio Files (*.mp3 *.wav *.ogg *.flac)")
        if f: self.audio = f; self.lbl_audio.setText(os.path.basename(f)); self.lbl_audio.setStyleSheet("color: #00D2FF;")

    def sel_afile(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select File to Hide", "")
        if f: self.afile = f; self.lbl_afile.setText(os.path.basename(f)); self.lbl_afile.setStyleSheet("color: #00D2FF;")

    def sel_da(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Stego Audio", "", "WAV (*.wav)")
        if f: self.da = f; self.lbl_da.setText(os.path.basename(f)); self.lbl_da.setStyleSheet("color: #107C41;")

    def sel_target_img(self):
        f, _ = QFileDialog.getOpenFileName(self, "Select Suspect Image", "", "Images (*.png *.jpg *.jpeg)")
        if f: self.target_img = f; self.lbl_target.setText(os.path.basename(f)); self.lbl_target.setStyleSheet("color: #FF4444;")

    # --- ENCODE / DECODE LOGIC ---
    def img_encode(self):
        if not self.img or not self.file: return
        try:
            base_name = os.path.splitext(self.img)[0]
            out_path = base_name + "_encoded.png"
            enc_bytes = encrypt_and_compress(self.file, self.p1.text())
            encode_image(self.img, enc_bytes, out_path)
            QMessageBox.information(self, "Success", f"Image encoded successfully!\n\nSaved as:\n{os.path.basename(out_path)}")
        except Exception as e: QMessageBox.critical(self, "Error", str(e))

    def img_decode(self):
        if not self.dimg: return
        try:
            enc_bytes = decode_image(self.dimg)
            name, file_bytes = decrypt_and_decompress(enc_bytes, self.p2.text())
            save, _ = QFileDialog.getSaveFileName(self, "Save Extracted File", name)
            if save: 
                with open(save, "wb") as f: f.write(file_bytes)
                QMessageBox.information(self, "Success", "File extracted successfully!")
        except Exception as e: QMessageBox.critical(self, "Error", "Wrong password or corrupted image!")

    def audio_encode(self):
        if not self.audio or not self.afile: return
        try:
            base_name = os.path.splitext(self.audio)[0]
            out_path = base_name + "_encoded.wav"
            enc_bytes = encrypt_and_compress(self.afile, self.pa.text())
            encode_audio(self.audio, enc_bytes, out_path)
            QMessageBox.information(self, "Success", f"Audio encoded successfully!\n\nSaved as:\n{os.path.basename(out_path)}")
        except Exception as e: QMessageBox.critical(self, "Error", str(e))

    def audio_decode(self):
        if not self.da: return
        try:
            enc_bytes = decode_audio(self.da)
            name, file_bytes = decrypt_and_decompress(enc_bytes, self.pb.text())
            save, _ = QFileDialog.getSaveFileName(self, "Save Extracted File", name)
            if save: 
                with open(save, "wb") as f: f.write(file_bytes)
                QMessageBox.information(self, "Success", "File extracted successfully!")
        except Exception as e: QMessageBox.critical(self, "Error", "Wrong password or corrupted audio!")

    # --- STEGANALYSIS LOGIC ---
    def run_lsb_analysis(self):
        if not self.target_img:
            QMessageBox.warning(self, "Missing Image", "Please select a suspect image first.")
            return
        try:
            img = cv2.imread(self.target_img)
            # Math Magic: Isolate the last bit of every pixel, and multiply by 255.
            # This turns all 0s to Pitch Black, and all 1s to Pure White.
            # If there is encrypted data, it will look like pure random white TV static.
            lsb_img = (img & 1) * 255 
            
            base_name = os.path.splitext(self.target_img)[0]
            out_path = base_name + "_LSB_Analysis.png"
            cv2.imwrite(out_path, lsb_img)
            
            QMessageBox.information(self, "Forensic Scan Complete", 
                f"LSB Plane Extracted!\nSaved as: {os.path.basename(out_path)}\n\n"
                "Look at the new image: If you see random white static/noise, "
                "the image contains hidden data!")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def run_histogram_analysis(self):
        if not self.target_img:
            QMessageBox.warning(self, "Missing Image", "Please select a suspect image first.")
            return
        try:
            img = cv2.imread(self.target_img)
            colors = ('b', 'g', 'r')
            
            plt.figure(figsize=(8, 5))
            plt.title("RGB Histogram Forensic Analysis")
            plt.xlabel("Pixel Intensity (0 - 255)")
            plt.ylabel("Amount of Pixels")
            
            for i, col in enumerate(colors):
                histr = cv2.calcHist([img], [i], None, [256], [0, 256])
                plt.plot(histr, color=col)
                plt.xlim([0, 256])
                
            base_name = os.path.splitext(self.target_img)[0]
            out_path = base_name + "_Histogram.png"
            plt.savefig(out_path)
            plt.close() # Close plot in background so it doesn't freeze the app
            
            QMessageBox.information(self, "Forensic Scan Complete", 
                f"Histogram Generated!\nSaved as: {os.path.basename(out_path)}\n\n"
                "Look for sharp spikes or anomalies in the graph that do not belong in a normal photo.")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        app.setStyle("Fusion") 
        w = App()
        w.show()
        sys.exit(app.exec_())
    except Exception as e:
        print("\n" + "="*50)
        print("🚨 CRITICAL ERROR 🚨")
        print("="*50)
        traceback.print_exc()
        input("\nPress Enter to exit...")