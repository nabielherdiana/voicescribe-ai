"""
Interview Recorder - STEALTH MODE
Berjalan tersembunyi tanpa window yang terlihat.
Semua output disimpan ke file log.
"""
import os
import sys
import json
import time
import threading
import signal
from datetime import datetime
from pathlib import Path

# Redirect all output to log file
LOG_DIR = Path(__file__).parent / "recordings"
LOG_DIR.mkdir(exist_ok=True)
STEALTH_LOG = LOG_DIR / "stealth_log.txt"

class StealthLogger:
    def __init__(self, filepath):
        self.filepath = filepath
        self.file = open(filepath, 'a', encoding='utf-8')
    
    def write(self, msg):
        if msg.strip():
            timestamp = datetime.now().strftime("%H:%M:%S")
            self.file.write(f"[{timestamp}] {msg}\n")
            self.file.flush()
    
    def flush(self):
        self.file.flush()

# Redirect stdout/stderr to log
sys.stdout = StealthLogger(STEALTH_LOG)
sys.stderr = sys.stdout

# Load API key - check local .env first, then fallback
try:
    from dotenv import load_dotenv
    local_env = Path(__file__).parent / ".env"
    if local_env.exists():
        load_dotenv(local_env)
    else:
        fallback_env = Path(__file__).parent.parent / "interview-copilot" / ".env"
        if fallback_env.exists():
            load_dotenv(fallback_env)
except:
    pass

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

if not DEEPGRAM_API_KEY:
    print("ERROR: DEEPGRAM_API_KEY tidak ditemukan!")
    sys.exit(1)

# Recording state
IS_RECORDING = False
TRANSCRIPT_LOG = []
START_TIME = None
OUTPUT_FILE = None

def get_output_filename():
    now = datetime.now()
    return now.strftime("interview_%Y%m%d_%H%M%S.txt")

def save_transcript():
    global OUTPUT_FILE
    
    if not TRANSCRIPT_LOG:
        print("Tidak ada transkrip untuk disimpan")
        return
    
    output_path = LOG_DIR / OUTPUT_FILE
    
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
    
    print(f"Transkrip disimpan: {output_path}")

def start_recording():
    global IS_RECORDING, TRANSCRIPT_LOG, START_TIME, OUTPUT_FILE
    
    import pyaudio
    import numpy as np
    import websockets.sync.client as ws_client
    
    TRANSCRIPT_LOG = []
    START_TIME = time.time()
    OUTPUT_FILE = get_output_filename()
    
    print("=== STEALTH INTERVIEW RECORDER STARTED ===")
    print(f"Output file: {OUTPUT_FILE}")
    
    def build_deepgram_url():
        base = "wss://api.deepgram.com/v1/listen"
        params = [
            "model=nova-3",
            "language=id",
            "smart_format=true",
            "punctuate=true",
            "diarize=true",
            "encoding=linear16",
            "sample_rate=16000",
            "channels=1",
        ]
        return f"{base}?{'&'.join(params)}"
    
    RATE = 16000
    CHUNK = 4096
    CHANNELS = 1
    GAIN = 3.0
    
    IS_RECORDING = True
    
    try:
        p = pyaudio.PyAudio()
        
        device_index = None
        for i in range(p.get_device_count()):
            info = p.get_device_info_by_index(i)
            name = info.get("name", "")
            if info.get("maxInputChannels", 0) > 0:
                if "Microphone Array" in name or "Microphone" in name:
                    device_index = i
                    print(f"Microphone: {name}")
                    break
        
        if device_index is None:
            device_index = p.get_default_input_device_info()['index']
            print("Using default input device")
        
        stream = p.open(
            format=pyaudio.paInt16,
            channels=CHANNELS,
            rate=RATE,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=CHUNK
        )
        
        print("Connecting to Deepgram...")
        url = build_deepgram_url()
        headers = {"Authorization": f"Token {DEEPGRAM_API_KEY}"}
        
        ws = ws_client.connect(url, additional_headers=headers)
        print("Connected! Recording...")
        
        def receive_transcripts():
            global TRANSCRIPT_LOG
            
            while IS_RECORDING:
                try:
                    message = ws.recv(timeout=1.0)
                    data = json.loads(message)
                    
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
                    
                    words = alt.get("words", [])
                    speaker = words[0].get("speaker", None) if words else None
                    
                    if transcript.strip() and is_final:
                        elapsed = time.time() - START_TIME
                        mins = int(elapsed // 60)
                        secs = int(elapsed % 60)
                        time_str = f"{mins:02d}:{secs:02d}"
                        
                        if speaker == 0:
                            speaker_label = "Kandidat"
                        elif speaker == 1:
                            speaker_label = "Pewawancara"
                        elif speaker is not None:
                            speaker_label = f"Speaker {speaker}"
                        else:
                            speaker_label = "?"
                        
                        print(f"[{time_str}] [{speaker_label}] {transcript}")
                        
                        TRANSCRIPT_LOG.append({
                            'time': time_str,
                            'elapsed': f"{mins}m {secs}s",
                            'speaker': speaker_label,
                            'text': f"[{speaker_label}] {transcript}"
                        })
                        
                except Exception as e:
                    if "timed out" not in str(e).lower():
                        pass
        
        recv_thread = threading.Thread(target=receive_transcripts, daemon=True)
        recv_thread.start()
        
        while IS_RECORDING:
            try:
                audio_data = stream.read(CHUNK, exception_on_overflow=False)
                
                audio_array = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32)
                audio_array = audio_array * GAIN
                audio_array = np.clip(audio_array, -32768, 32767)
                amplified = audio_array.astype(np.int16).tobytes()
                
                ws.send(amplified)
                
            except Exception as e:
                print(f"Error: {e}")
                break
        
        ws.close()
        stream.stop_stream()
        stream.close()
        p.terminate()
        
    except Exception as e:
        print(f"Fatal Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        IS_RECORDING = False
        save_transcript()
        print("=== STEALTH RECORDER STOPPED ===")

def signal_handler(sig, frame):
    global IS_RECORDING
    print("Stopping...")
    IS_RECORDING = False
    time.sleep(1)
    sys.exit(0)

if __name__ == "__main__":
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    start_recording()
