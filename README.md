# 🎯 English Pronunciation Analyzer

A comprehensive English pronunciation analysis tool that provides detailed phonetic analysis, silent letter detection, and multi-engine text-to-speech synthesis.

![UI Demo](img/ui-demo.png)

## ✨ Features

### 📊 Pronunciation Analysis
- **Multi-tool Analysis**: Combines multiple pronunciation libraries for accurate results
- **ARPAbet Phonemes**: Detailed phonetic transcription using ARPAbet notation
- **IPA Conversion**: International Phonetic Alphabet representation
- **Syllable Counting**: Automatic syllable detection and counting
- **Silent Letter Detection**: Advanced algorithm to identify silent letters in words

### 🎵 Text-to-Speech Engines
- **Windows TTS** (pyttsx3): Local, fast, offline synthesis
- **Google TTS** (gTTS): High-quality online synthesis
- **NVIDIA Riva** (optional): AI-powered synthesis with GPU acceleration

### 🔧 Pronunciation Tools Integration
- **Pronouncing Library**: CMU pronunciation dictionary
- **G2P-EN**: Neural grapheme-to-phoneme conversion
- **eng-to-ipa**: English to IPA conversion
- **Phonecodes**: ARPAbet to IPA mapping

## 🚀 Quick Start

### Prerequisites
- Python 3.7+
- Virtual environment (recommended)
- Internet connection (for initial setup and Google TTS)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd pronunciation_proj
   ```

2. **Install dependencies**
   ```bash
   pip install flask pronouncing g2p-en pyttsx3 gtts phonecodes eng-to-ipa
   ```

3. **Download NLTK data** (with proxy support)
   ```bash
   python download_nltk.py
   ```

4. **Optional: Install NVIDIA Riva** (for GPU-accelerated TTS)
   ```bash
   pip install nvidia-riva-client
   ```

### Running the Application

#### Basic Version
```bash
python main.py
```
- Server runs on `http://localhost:5000`
- Basic pronunciation analysis and TTS

#### Advanced Version
```bash
python main_advanced.py
```
- Server runs on `http://localhost:5001`
- Multi-tool comparison and advanced features
- Phoneme-to-speech synthesis
- Three TTS engine options

## 📖 Usage

### Web Interface

1. **Start the server** using one of the methods above
2. **Open your browser** and navigate to the appropriate localhost URL
3. **Enter an English word** in the input field
4. **Click "Analyze"** to get comprehensive pronunciation data

### API Endpoints

#### Word Analysis
```http
GET /pronounce/<word>
```

**Example Response:**
```json
{
  "word": "hello",
  "pronunciations": {
    "pronouncing": ["HH", "AH0", "L", "OW1"],
    "g2p_en": ["HH", "EH", "L", "OW"],
    "eng_to_ipa": "həˈloʊ"
  },
  "syllables": 2,
  "silent_letters": [],
  "ipa": "həˈloʊ",
  "audio": "base64_encoded_audio_data"
}
```

#### Phoneme Synthesis (Advanced)
```http
POST /phonemes/speak
Content-Type: application/json

{
  "phonemes": "HH EH L OW",
  "tts_engine": "pyttsx3"
}
```

### Testing

#### Python API Test
```bash
python test_api.py
```

#### PowerShell API Test
```powershell
.\test_api_detailed.ps1
```

## 🎯 Advanced Features

### Silent Letter Detection
The advanced algorithm detects silent letters based on English pronunciation rules:
- Silent 'b' in words like "lamb", "tomb"
- Silent 'k' in words like "knife", "knight" 
- Silent 'l' in words like "half", "walk"
- Silent 'h' in words like "honest", "hour"
- And many more patterns...

### Phoneme-to-Speech
Convert ARPAbet phonemes directly to speech:
- Input: `HH EH L OW` 
- Output: Synthesized pronunciation of "hello"
- Supports all three TTS engines

### Multi-Tool Comparison
Compare results from different pronunciation libraries:
- **Pronouncing**: CMU dictionary-based
- **G2P-EN**: Neural network-based
- **eng-to-ipa**: Rule-based IPA conversion

## 🔧 Configuration

### Proxy Settings
If you're behind a proxy, update the proxy settings in the Python files:
```python
os.environ['http_proxy'] = 'http://127.0.0.1:1080'
os.environ['https_proxy'] = 'http://127.0.0.1:1080'
```

### NVIDIA Riva Setup
To use NVIDIA Riva TTS (requires NVIDIA GPU):
```bash
docker run --gpus all -p 50051:50051 nvcr.io/nvidia/riva/riva-speech
```

## 📁 Project Structure

```
pronunciation_proj/
├── main.py                          # Basic Flask application
├── main_advanced.py                 # Advanced Flask application with multi-engine support
├── download_nltk.py                 # NLTK data downloader with proxy support
├── pronunciation_test.html          # Basic web interface
├── pronunciation_test_advanced.html # Advanced web interface
├── test_api.py                      # Python API testing script
├── test_api_detailed.ps1           # PowerShell API testing script
├── img/
│   └── ui-demo.png                 # UI demonstration screenshot
└── README.md                       # This file
```

## 🎨 Screenshots

### Main Interface
![Main Interface](img/ui-demo.png)

The interface provides:
- Word input with example suggestions
- Multi-tool pronunciation analysis
- Interactive audio playback
- Silent letter highlighting
- Phoneme-to-speech synthesis

## 🐛 Troubleshooting

### Common Issues

1. **NLTK Data Missing**
   ```bash
   python download_nltk.py
   ```

2. **Audio Playback Issues**
   - Ensure your browser supports HTML5 audio
   - Check system audio settings
   - Try different TTS engines

3. **Proxy Connection Issues**
   - Update proxy settings in the Python files
   - Check your network configuration

4. **NVIDIA Riva Connection Failed**
   - Ensure Docker is running
   - Start Riva server: `docker run --gpus all -p 50051:50051 nvcr.io/nvidia/riva/riva-speech`
   - Use alternative TTS engines if GPU unavailable

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📜 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **CMU Pronouncing Dictionary** - Pronunciation data
- **NLTK** - Natural language processing toolkit
- **G2P-EN** - Neural grapheme-to-phoneme conversion
- **pyttsx3** - Cross-platform text-to-speech
- **Google TTS** - High-quality speech synthesis
- **NVIDIA Riva** - AI-powered speech services

## 📞 Support

If you encounter any issues or have questions:
1. Check the troubleshooting section above
2. Review the test scripts for usage examples
3. Open an issue in the repository

---

**Made with ❤️ for English language learners and pronunciation enthusiasts**