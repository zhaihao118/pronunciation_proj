from flask import Flask, jsonify, request
import pronouncing
import subprocess
import base64
import os
import tempfile
from phonecodes import phonecodes  # For ARPAbet to IPA
from g2p_en import G2p  # For G2P alignment and silent letters
import pyttsx3  # For Windows TTS

# 设置代理
os.environ['http_proxy'] = 'http://127.0.0.1:1080'
os.environ['https_proxy'] = 'http://127.0.0.1:1080'

app = Flask(__name__)

# 初始化 G2P transducer（英语到 ARPAbet）
g2p_transducer = G2p()

@app.route('/')
def index():
    """提供测试页面"""
    try:
        with open('pronunciation_test.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return """
        <html>
            <body>
                <h1>发音分析器API</h1>
                <p>使用 /pronounce/&lt;word&gt; 来分析单词发音</p>
                <p>例如: <a href="/pronounce/hello">/pronounce/hello</a></p>
            </body>
        </html>
        """

@app.route('/pronounce/<word>', methods=['GET'])
def pronounce(word):
    word = word.lower()
    # 获取音标（phones），优先取第一个发音变体
    phones_list = pronouncing.phones_for_word(word)
    if not phones_list:
        return jsonify({"error": "Word not found in dictionary"}), 404
    
    phones = phones_list[0]  # 示例: 'AE1 P AH0 L' for "apple"
    
    # 转换为 IPA
    ipa = phonecodes.arpabet2ipa(phones, "eng")  # e.g., 'ˈæ p ə l'
    
    # 音节数
    syllables = pronouncing.syllable_count(phones)
    
    # 重音模式 (e.g., '102')
    stresses = pronouncing.stresses(phones)
    
    # 生成完整单词音频
    full_audio_base64 = generate_audio(word, is_phoneme=False)
    
    # 拆分音素并生成子音频
    phonemes = phones.split()  # e.g., ['AE1', 'P', 'AH0', 'L']
    phoneme_audios = []
    for phoneme in phonemes:
        clean_phoneme = phoneme.replace('0', '').replace('1', '').replace('2', '')
        phoneme_audio_base64 = generate_audio(clean_phoneme, is_phoneme=True)
        phoneme_audios.append({
            "phoneme": phoneme,
            "audio_base64": phoneme_audio_base64
        })
    
    # 检测 silent letters 使用 G2P alignment
    g2p_result = g2p_transducer(word)
    # g2p_result 是音素列表，简单比较长度检测 silent letters
    silent_letters = []
    
    # Fallback: 简单比较长度（不精确，但可用）
    if len(word) > len([p for p in g2p_result if p != ' ']):
        silent_letters = [{"position": -1, "letter": "Detected potential silent letters (basic detection)"}]
    
    return jsonify({
        "word": word,
        "arpabet": phones,  # ARPAbet (修复字段名)
        "ipa": ipa,
        "syllable_count": syllables,  # 修复字段名
        "stresses": stresses,
        "phonemes": phonemes,
        "audio": full_audio_base64,  # 修复字段名
        "phoneme_audio": full_audio_base64,  # 添加音素音频字段
        "phoneme_audios": phoneme_audios,
        "silent_letters": silent_letters
    })

def generate_audio(text, is_phoneme=False):
    """
    使用Windows内置TTS生成音频，返回 Base64 编码
    """
    try:
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            filename = tmp_file.name
        
        # 初始化TTS引擎
        engine = pyttsx3.init()
        
        # 设置语音属性
        voices = engine.getProperty('voices')
        # 尝试选择英语语音
        for voice in voices:
            if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                engine.setProperty('voice', voice.id)
                break
        
        # 设置语速和音量
        engine.setProperty('rate', 150)  # 语速
        engine.setProperty('volume', 0.9)  # 音量
        
        # 如果是音素，需要特殊处理
        if is_phoneme:
            # 对于ARPAbet音素，尝试转换为更容易发音的形式
            text = text.replace('AH', 'uh').replace('IH', 'ih').replace('EH', 'eh')
            text = text.replace('0', '').replace('1', '').replace('2', '')  # 移除重音标记
        
        # 保存音频到文件
        engine.save_to_file(text, filename)
        engine.runAndWait()
        
        # 读取生成的音频文件
        if os.path.exists(filename) and os.path.getsize(filename) > 0:
            with open(filename, 'rb') as f:
                audio_data = f.read()
            audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        else:
            print(f"Warning: 音频文件生成失败或为空: {filename}")
            audio_base64 = None
            
    except Exception as e:
        print(f"Warning: TTS生成音频失败: {e}")
        audio_base64 = None
    finally:
        # 清理临时文件
        if 'filename' in locals() and os.path.exists(filename):
            try:
                os.remove(filename)
            except:
                pass
    
    return audio_base64

if __name__ == '__main__':
    app.run(debug=True)