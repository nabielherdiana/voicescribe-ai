# 🎙️ VoiceScribe AI

**Real-time Interview Transcription with Speaker Detection**

VoiceScribe AI is a lightweight Python tool that captures audio from your microphone, transcribes it in real-time using AI-powered speech recognition, and automatically identifies different speakers. Perfect for recording and reviewing job interviews, meetings, or any conversation.

---

## ✨ Features

- **🎤 Real-time Transcription** - Converts speech to text instantly using Deepgram's Nova-3 model
- **👥 Speaker Diarization** - Automatically identifies and labels different speakers (Interviewer/Candidate)
- **🕵️ Stealth Mode** - Run completely hidden during screen sharing sessions
- **📝 Auto-save Transcripts** - All conversations saved to timestamped text files
- **🌐 Indonesian & English** - Optimized for Indonesian with English word recognition
- **⚡ Low Latency** - Fast transcription with minimal delay

---

## 🎯 Use Cases

- **Job Interview Practice** - Record mock interviews to review your answers
- **Interview Review** - Transcribe real interviews for self-improvement
- **Meeting Notes** - Automatic transcription of any conversation
- **Language Learning** - Review your spoken language with text

---

## 📋 Prerequisites

- **Python 3.10+** installed on your system
- **Deepgram API Key** (free tier available at [deepgram.com](https://deepgram.com))
- **Working microphone** on your computer

---

## 🚀 Installation

### Step 1: Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/voicescribe-ai.git
cd voicescribe-ai
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure API Key

Create a `.env` file in the project directory:

```bash
# Create .env file
echo DEEPGRAM_API_KEY=your_api_key_here > .env
```

Or manually create `.env` with this content:

```env
DEEPGRAM_API_KEY=your_deepgram_api_key_here
```

> 💡 **Get your free API key**: Sign up at [console.deepgram.com](https://console.deepgram.com) and create a new API key.

---

## 📖 Usage

### Option 1: Normal Mode (with visible console)

```bash
python interview_recorder.py
```

This will:
1. Show a console window with real-time transcription
2. Display speaker labels and timestamps
3. Save transcript when you press `Ctrl+C`

**Example output:**
```
[00:05] [Kandidat] Hello, thank you for having me today.
[00:12] [Pewawancara] Welcome! Can you tell me about yourself?
[00:25] [Kandidat] Sure, my name is Alex and I'm a software developer...
```

### Option 2: Stealth Mode (completely hidden)

Perfect for recording during screen sharing without showing any window.

**To start:**
- Double-click `start_stealth.vbs`
- No window appears - recording runs in background

**To stop:**
- Double-click `stop_stealth.bat`
- Transcript is automatically saved

---

## 📁 Output Files

All transcripts are saved in the `recordings/` folder:

```
recordings/
├── interview_20260108_120000.txt    # Transcript file
├── interview_20260108_143022.txt    # Another transcript
└── stealth_log.txt                  # Activity log (stealth mode)
```

**Transcript format:**
```
============================================================
TRANSKRIP WAWANCARA
Tanggal: 2026-01-08 12:00:00
============================================================

[00:05] [Kandidat] My answer to the first question...
[00:20] [Pewawancara] That's interesting, can you elaborate?
[00:35] [Kandidat] Sure, let me explain further...

============================================================
Total waktu: 15m 30s
============================================================
```

---

## 🔧 Configuration

### Speaker Labels

By default:
- **Speaker 0** → `Kandidat` (Candidate) - first detected voice
- **Speaker 1** → `Pewawancara` (Interviewer) - second detected voice

To swap labels, edit `interview_recorder.py` lines 161-168.

### Audio Settings

In `interview_recorder.py`:
- `GAIN = 3.0` - Audio amplification (increase if voice is quiet)
- `CHUNK = 4096` - Audio buffer size

---

## 🛠️ Troubleshooting

### "DEEPGRAM_API_KEY not found"

Make sure your `.env` file exists and contains a valid API key:
```bash
cat .env  # Should show: DEEPGRAM_API_KEY=your_key_here
```

### "HTTP 400 Error"

This usually means invalid API parameters. Make sure you're using the latest version of the code.

### No audio detected

1. Check if your microphone is working in Windows settings
2. Try increasing `GAIN` value in the code
3. Make sure no other app is using the microphone

### Speaker detection not accurate

Speaker diarization works best when:
- Speakers have distinct voice characteristics
- There's a brief pause between speakers
- Audio quality is good

---

## 📜 License

MIT License - Feel free to use, modify, and distribute.

---

## 🙏 Acknowledgments

- [Deepgram](https://deepgram.com) - AI Speech Recognition API
- Built with Python, PyAudio, and WebSockets

---

## 🤝 Contributing

Contributions are welcome! Feel free to submit issues and pull requests.

---

**Made with ❤️ for better interview preparation**
