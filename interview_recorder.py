"""
Interview Recorder - Perekam Wawancara Sederhana
Merekam audio dari microphone, mengubah ke teks, dan menyimpan ke file log.
Berguna untuk belajar dari wawancara yang sudah dilakukan.
"""
import os
import sys
import json
import time
import threading
import signal
from datetime import datetime
from pathlib import Path

# Load API key - check local .env first, then fallback to interview-copilot
try:
    from dotenv import load_dotenv
    # Try local .env first
    local_env = Path(__file__).parent / ".env"
    if local_env.exists():
        load_dotenv(local_env)
    else:
        # Fallback to interview-copilot .env
        fallback_env = Path(__file__).parent.parent / "interview-copilot" / ".env"
        if fallback_env.exists():
            load_dotenv(fallback_env)
except:
    pass

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

if not DEEPGRAM_API_KEY:
    print("❌ ERROR: DEEPGRAM_API_KEY tidak ditemukan!")
    print("Pastikan file .env ada di folder interview-copilot")
    sys.exit(1)

# Recording state
IS_RECORDING = False
TRANSCRIPT_LOG = []
START_TIME = None
OUTPUT_FILE = None

def get_output_filename():
    """Generate filename based on current datetime"""
    now = datetime.now()
    return now.strftime("interview_%Y%m%d_%H%M%S.txt")

def save_transcript():
    """Save current transcript to file"""
    global OUTPUT_FILE
    
    if not TRANSCRIPT_LOG:
        print("\n⚠️  Tidak ada transkrip untuk disimpan")
        return
    
    output_dir = Path(__file__).parent / "recordings"
    output_dir.mkdir(exist_ok=True)
    
    output_path = output_dir / OUTPUT_FILE
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("=" * 60 + "\n")
        f.write("TRANSKRIP WAWANCARA\n")
        f.write(f"Tanggal: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")
        
        for entry in TRANSCRIPT_LOG:
            f.write(f"[{entry['time']}] {entry['text']}\n")
        
        f.write("\n" + "=" * 60 + "\n")
        f.write(f"Total waktu: {entry.get('elapsed', 'N/A')}\n")
        f.write("=" * 60 + "\n")
    
    print(f"\n✅ Transkrip disimpan: {output_path}")

def start_recording():
    """Start recording audio and transcribing"""
    global IS_RECORDING, TRANSCRIPT_LOG, START_TIME, OUTPUT_FILE
    
    import pyaudio
    import numpy as np
    import websockets.sync.client as ws_client
    
    # Reset state
    TRANSCRIPT_LOG = []
    START_TIME = time.time()
    OUTPUT_FILE = get_output_filename()
    
    print("\n" + "=" * 60)
    print("🎙️  INTERVIEW RECORDER")
    print("=" * 60)
    print("\n📝 Merekam wawancara... Tekan Ctrl+C untuk berhenti\n")
    
    # Deepgram URL - using config proven to work in hybrid_app.py
    def build_deepgram_url():
        base = "wss://api.deepgram.com/v1/listen"
        params = [
            "model=nova-3",
            "language=id",                 # Primary language Indonesian
            "smart_format=true",
            "punctuate=true",
            "diarize=true",                # Speaker detection
            "encoding=linear16",
            "sample_rate=16000",
            "channels=1",
        ]
        return f"{base}?{'&'.join(params)}"
    
    # Audio settings
    RATE = 16000
    CHUNK = 4096
    CHANNELS = 1
    GAIN = 3.0
    
    IS_RECORDING = True
    
    try:
        p = pyaudio.PyAudio()
        
        # Find best microphone
        device_index = None
        print("🔍 Mencari microphone...")
        
        for i in range(p.get_device_count()):
            info = p.get_device_info_by_index(i)
            name = info.get("name", "")
            if info.get("maxInputChannels", 0) > 0:
                if "Microphone Array" in name or "Microphone" in name:
                    device_index = i
                    print(f"   ✅ Ditemukan: {name}")
                    break
        
        if device_index is None:
            device_index = p.get_default_input_device_info()['index']
            print(f"   ⚠️  Menggunakan default input device")
        
        # Open audio stream
        stream = p.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=CHUNK
        )
        
        print("\n🔗 Menghubungkan ke Deepgram...")
        url = build_deepgram_url()
        headers = {"Authorization": f"Token {DEEPGRAM_API_KEY}"}
        
        ws = ws_client.connect(url, additional_headers=headers)
        print("✅ Terhubung!\n")
        print("-" * 60)
        
        # Current transcript accumulator
        current_sentence = ""
        last_speaker = None
        
        # Receive thread
        def receive_transcripts():
            global TRANSCRIPT_LOG
            nonlocal current_sentence, last_speaker
            
            while IS_RECORDING:
                try:
                    message = ws.recv(timeout=1.0)
                    data = json.loads(message)
                    
                    # Skip non-transcript messages
                    if data.get("type") in ["Metadata", "SpeechStarted", "UtteranceEnd"]:
                        continue
                    
                    channel = data.get("channel", {})
                    if isinstance(channel, list) and len(channel) > 0:
                        channel = channel[0]
                    
                    alternatives = channel.get("alternatives", []) if isinstance(channel, dict) else []
                    if not alternatives:
                        continue
                    
                    alt = alternatives[0]
                    transcript = alt.get("transcript", "")
                    is_final = data.get("is_final", False) or data.get("speech_final", False)
                    
                    # Get speaker from words
                    words = alt.get("words", [])
                    speaker = None
                    if words:
                        speaker = words[0].get("speaker", None)
                    
                    if transcript.strip() and is_final:
                        elapsed = time.time() - START_TIME
                        mins = int(elapsed // 60)
                        secs = int(elapsed % 60)
                        time_str = f"{mins:02d}:{secs:02d}"
                        
                        # Determine speaker label (Speaker 0 = first voice = Kandidat)
                        if speaker == 0:
                            speaker_label = "Kandidat"
                        elif speaker == 1:
                            speaker_label = "Pewawancara"
                        elif speaker is not None:
                            speaker_label = f"Speaker {speaker}"
                        else:
                            speaker_label = "?"
                        
                        # Print with timestamp and speaker
                        print(f"[{time_str}] [{speaker_label}] {transcript}")
                        
                        # Save to log
                        TRANSCRIPT_LOG.append({
                            'time': time_str,
                            'elapsed': f"{mins}m {secs}s",
                            'speaker': speaker_label,
                            'text': f"[{speaker_label}] {transcript}"
                        })
                        
                except Exception as e:
                    if "timed out" not in str(e).lower():
                        pass  # Ignore errors silently
        
        recv_thread = threading.Thread(target=receive_transcripts, daemon=True)
        recv_thread.start()
        
        # Send audio loop
        while IS_RECORDING:
            try:
                audio_data = stream.read(CHUNK, exception_on_overflow=False)
                
                # Amplify
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32)
                audio_array = audio_array * GAIN
                audio_array = np.clip(audio_array, -32768, 32767)
                amplified = audio_array.astype(np.int16).tobytes()
                
                ws.send(amplified)
                
            except Exception as e:
                print(f"❌ Error: {e}")
                break
        
        ws.close()
        stream.stop_stream()
        stream.close()
        p.terminate()
        
    except Exception as e:
        print(f"❌ Fatal Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        IS_RECORDING = False
        print("\n" + "-" * 60)
        save_transcript()

def signal_handler(sig, frame):
    """Handle Ctrl+C"""
    global IS_RECORDING
    print("\n\n⏹️  Menghentikan rekaman...")
    IS_RECORDING = False
    time.sleep(1)
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    
    print("\n" + "=" * 60)
    print("       INTERVIEW RECORDER")
    print("       Perekam Wawancara dengan Transkrip Otomatis")
    print("=" * 60)
    print("\nFitur:")
    print("  - Menangkap suara dari microphone")
    print("  - Speech-to-Text (Bahasa Indonesia)")
    print("  - Deteksi speaker otomatis")
    print("  - Menyimpan transkrip ke file log")
    print("\nCatatan Speaker:")
    print("  - Kandidat = suara yang terdeteksi pertama (Anda)")
    print("  - Pewawancara = suara yang terdeteksi kedua")
    print("  - Jika mic menangkap speaker laptop, edit manual saja")
    print("\nPetunjuk:")
    print("  1. Pastikan microphone aktif")
    print("  2. Tekan ENTER untuk mulai")
    print("  3. Tekan Ctrl+C untuk berhenti dan simpan")
    print("=" * 60)
    
    input("\nTekan ENTER untuk mulai merekam...")
    
    start_recording()
