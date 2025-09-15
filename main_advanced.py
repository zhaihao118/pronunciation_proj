from flask import Flask, jsonify, request
import pronouncing
import subprocess
import base64
import os
import tempfile
from phonecodes import phonecodes  # For ARPAbet to IPA
from g2p_en import G2p  # For G2P alignment and silent letters
import pyttsx3  # For Windows TTS
from gtts import gTTS  # For Google TTS
import re
try:
    import eng_to_ipa as ipa
    HAS_ENG_TO_IPA = True
except ImportError:
    HAS_ENG_TO_IPA = False

try:
    import riva.client as riva_client
    from riva.client.proto import riva_tts_pb2 as rtts
    from riva.client.proto import riva_audio_pb2 as raudio
    HAS_RIVA = True
except ImportError:
    try:
        # 备用导入方式
        import riva.client as riva_client
        import riva.client.proto.riva_tts_pb2 as rtts
        import riva.client.proto.riva_audio_pb2 as raudio
        HAS_RIVA = True
    except ImportError:
        HAS_RIVA = False
        rtts = None
        raudio = None

try:
    import epitran
    epi = epitran.Epitran('eng-Latn')
    HAS_EPITRAN = True
except ImportError:
    HAS_EPITRAN = False

# 设置代理
os.environ['http_proxy'] = 'http://127.0.0.1:1080'
os.environ['https_proxy'] = 'http://127.0.0.1:1080'

app = Flask(__name__)

# 初始化各种工具
g2p_transducer = G2p()

@app.route('/')
def index():
    """提供测试页面"""
    try:
        with open('pronunciation_test_advanced.html', 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return """
        <html>
            <body>
                <h1>改进版发音分析器API</h1>
                <p>使用 /pronounce/&lt;word&gt; 来分析单词发音</p>
                <p>现在使用多个工具进行更准确的分析！</p>
            </body>
        </html>
        """

@app.route('/pronounce/<word>', methods=['GET'])
def pronounce(word):
    word = word.lower()
    
    # 方法1: pronouncing库
    phones_list = pronouncing.phones_for_word(word)
    pronouncing_arpabet = phones_list[0] if phones_list else None
    pronouncing_ipa = phonecodes.arpabet2ipa(pronouncing_arpabet, "eng") if pronouncing_arpabet else None
    pronouncing_syllables = pronouncing.syllable_count(pronouncing_arpabet) if pronouncing_arpabet else None
    
    # 方法2: eng-to-ipa库
    if HAS_ENG_TO_IPA:
        try:
            eng_to_ipa_result = ipa.convert(word)
        except:
            eng_to_ipa_result = None
    else:
        eng_to_ipa_result = "模块未安装"
    
    # 方法3: epitran库
    if HAS_EPITRAN:
        try:
            epitran_ipa = epi.transliterate(word)
        except:
            epitran_ipa = None
    else:
        epitran_ipa = "模块未安装"
    
    # 方法4: g2p-en库
    try:
        g2p_result = g2p_transducer(word)
        g2p_phonemes = ' '.join(g2p_result)
    except:
        g2p_result = []
        g2p_phonemes = None
    
    # 检测静音字母 (改进版)
    silent_letters = detect_silent_letters(word, g2p_result)
    
    # 获取音素到字母的映射
    phoneme_mapping_pronouncing = []
    phoneme_mapping_g2p = []
    
    if pronouncing_arpabet:
        pronouncing_phonemes = pronouncing_arpabet.split()
        phoneme_mapping_pronouncing = map_phonemes_to_letters(word, pronouncing_phonemes)
    
    if g2p_result:
        phoneme_mapping_g2p = map_phonemes_to_letters(word, g2p_result)
    
    # 生成音频
    audio_base64 = generate_audio(word, is_phoneme=False)
    
    # 返回多种方法的结果进行比较
    return jsonify({
        "word": word,
        "methods": {
            "pronouncing": {
                "arpabet": pronouncing_arpabet,
                "ipa": pronouncing_ipa,
                "syllable_count": pronouncing_syllables,
                "phoneme_mapping": phoneme_mapping_pronouncing
            },
            "eng_to_ipa": {
                "ipa": eng_to_ipa_result
            },
            "epitran": {
                "ipa": epitran_ipa
            },
            "g2p_en": {
                "phonemes": g2p_phonemes,
                "phoneme_list": g2p_result,
                "phoneme_mapping": phoneme_mapping_g2p
            }
        },
        "recommended": {
            "arpabet": pronouncing_arpabet or g2p_phonemes or "无数据",
            "ipa": eng_to_ipa_result or epitran_ipa or pronouncing_ipa or "无数据",
            "syllable_count": pronouncing_syllables or count_syllables_manual(word),
            "best_phoneme_mapping": phoneme_mapping_pronouncing or phoneme_mapping_g2p
        },
        "silent_letters": silent_letters,
        "audio": audio_base64
    })

def map_phonemes_to_letters(word, phonemes):
    """将音素映射到对应的字母位置"""
    word_lower = word.lower()
    phoneme_mapping = []
    
    # 音素到字母的常见映射规则
    phoneme_patterns = {
        # 元音
        'AA': ['a', 'ar', 'ah'],  # father, car
        'AE': ['a', 'at'],        # cat, at
        'AH': ['u', 'o', 'a'],    # but, come, about
        'AO': ['aw', 'au', 'o'],  # law, caught, dog
        'AW': ['ow', 'ou'],       # cow, out
        'AY': ['ai', 'ay', 'a'],  # bike, say, make
        'EH': ['e', 'ea'],        # bed, bread
        'ER': ['er', 'ur', 'ir'], # her, fur, bird
        'EY': ['ay', 'ei', 'a'],  # bay, eight, late
        'IH': ['i', 'y'],         # bit, gym
        'IY': ['ee', 'ea', 'e'],  # beat, meat, me
        'OW': ['o', 'oa', 'ow'],  # boat, coat, slow
        'OY': ['oy', 'oi'],       # boy, coin
        'UH': ['oo', 'u'],        # book, put
        'UW': ['oo', 'u', 'ue'],  # boot, blue, sue
        
        # 辅音
        'B': ['b'],               # bat
        'CH': ['ch', 'tch'],      # chat, watch
        'D': ['d'],               # dog
        'DH': ['th'],             # the
        'F': ['f', 'ph'],         # fat, phone
        'G': ['g'],               # go
        'HH': ['h'],              # hat
        'JH': ['j', 'ge', 'dge'], # jump, edge, bridge
        'K': ['k', 'c', 'ck'],    # cat, back
        'L': ['l'],               # let
        'M': ['m'],               # man
        'N': ['n'],               # no
        'NG': ['ng', 'n'],        # sing, bank
        'P': ['p'],               # pat
        'R': ['r'],               # rat
        'S': ['s', 'c'],          # sat, city
        'SH': ['sh', 'ti', 'ci'], # ship, nation, special
        'T': ['t'],               # top
        'TH': ['th'],             # think
        'V': ['v'],               # very
        'W': ['w'],               # wet
        'Y': ['y'],               # yes
        'Z': ['z', 's'],          # zoo, is
        'ZH': ['s', 'ge'],        # measure, garage
    }
    
    # 简化的映射：尝试按顺序匹配
    word_pos = 0
    for i, phoneme in enumerate(phonemes):
        phoneme_clean = phoneme.rstrip('012')  # 移除重音标记
        
        if phoneme_clean in phoneme_patterns:
            patterns = phoneme_patterns[phoneme_clean]
            matched = False
            
            # 查找最佳匹配
            for pattern in patterns:
                if word_pos < len(word_lower) and word_pos + len(pattern) <= len(word_lower):
                    if word_lower[word_pos:word_pos + len(pattern)] == pattern:
                        phoneme_mapping.append({
                            'phoneme': phoneme,
                            'letters': word[word_pos:word_pos + len(pattern)],
                            'positions': list(range(word_pos, word_pos + len(pattern)))
                        })
                        word_pos += len(pattern)
                        matched = True
                        break
            
            # 如果没有匹配到，尝试单个字母
            if not matched and word_pos < len(word_lower):
                phoneme_mapping.append({
                    'phoneme': phoneme,
                    'letters': word[word_pos],
                    'positions': [word_pos]
                })
                word_pos += 1
        else:
            # 未知音素，尝试匹配下一个字母
            if word_pos < len(word_lower):
                phoneme_mapping.append({
                    'phoneme': phoneme,
                    'letters': word[word_pos],
                    'positions': [word_pos]
                })
                word_pos += 1
    
    return phoneme_mapping

def detect_silent_letters(word, phonemes):
    """改进的静音字母检测 - 基于实际发音规则"""
    silent_letters = []
    word_lower = word.lower()
    
    # 精确的静音字母检测规则
    silent_rules = [
        # B: silent in 'mb' at end, 'bt'
        {'letter': 'b', 'positions': lambda w: [i for i, c in enumerate(w) if 
            (i > 0 and w[i-1:i+1] == 'mb' and i == len(w)-1) or  # lamb, tomb
            (i < len(w)-1 and w[i:i+2] == 'bt')]},  # debt, doubt
        
        # C: silent in 'sc' at start, often in 'ck'
        {'letter': 'c', 'positions': lambda w: [i for i, c in enumerate(w) if 
            (i > 0 and w[i-1:i+1] == 'sc' and i < 3) or  # scene, science
            (i < len(w)-1 and w[i:i+2] == 'ck' and i == len(w)-2)]},  # back, neck
        
        # D: silent in 'dge'
        {'letter': 'd', 'positions': lambda w: [i for i, c in enumerate(w) if 
            i < len(w)-2 and w[i:i+3] == 'dge']},  # bridge, edge
        
        # G: silent in 'gh', 'gn'
        {'letter': 'g', 'positions': lambda w: [i for i, c in enumerate(w) if 
            (i < len(w)-1 and w[i:i+2] == 'gh') or  # light, night
            (i < len(w)-1 and w[i:i+2] == 'gn') or  # sign, design
            (i == 0 and w[i:i+2] == 'gn')]},  # gnome
        
        # H: silent in many contexts
        {'letter': 'h', 'positions': lambda w: [i for i, c in enumerate(w) if 
            (i == 0 and w.startswith(('honest', 'hour', 'heir', 'honor'))) or  # honest, hour
            (i > 0 and w[i-1:i+1] == 'rh') or  # rhythm, rhyme
            (i > 0 and w[i-1:i+1] == 'gh') or  # light, night
            (i > 0 and w[i-1:i+1] == 'wh' and w.startswith('wh')) or  # what, when
            (i > 0 and w[i-1:i+1] == 'th' and i == len(w)-1)]},  # path (sometimes)
        
        # K: silent before 'n'
        {'letter': 'k', 'positions': lambda w: [i for i, c in enumerate(w) if 
            i == 0 and i < len(w)-1 and w[i:i+2] == 'kn']},  # knife, knight
        
        # L: silent in specific patterns
        {'letter': 'l', 'positions': lambda w: [i for i, c in enumerate(w) if 
            (i > 1 and w[i-2:i+1] in ['alf', 'alm', 'alk']) or  # half, calm, walk
            (w in ['would', 'should', 'could'] and c == 'l')]},  # modal verbs
        
        # N: silent after 'm'
        {'letter': 'n', 'positions': lambda w: [i for i, c in enumerate(w) if 
            i > 0 and w[i-1] == 'm' and i == len(w)-1]},  # autumn, column
        
        # P: silent at start before 's', 't'
        {'letter': 'p', 'positions': lambda w: [i for i, c in enumerate(w) if 
            i == 0 and i < len(w)-1 and w[i+1] in ['s', 't']]},  # psychology, pterodactyl
        
        # S: silent in 'island', 'aisle'
        {'letter': 's', 'positions': lambda w: [i for i, c in enumerate(w) if 
            w in ['island', 'aisle', 'isle'] and c == 's' and 
            (w == 'island' and i == 1) or (w in ['aisle', 'isle'] and i == 0)]},
        
        # T: silent in specific patterns
        {'letter': 't', 'positions': lambda w: [i for i, c in enumerate(w) if 
            (i > 1 and w[i-2:i+2] == 'ttle') or  # castle, little
            (i < len(w)-2 and w[i:i+3] == 'tch') or  # watch, catch
            (w in ['often', 'soften', 'listen', 'castle', 'whistle'] and c == 't')]},
        
        # W: silent before 'r', in 'wr'
        {'letter': 'w', 'positions': lambda w: [i for i, c in enumerate(w) if 
            i == 0 and i < len(w)-1 and w[i:i+2] == 'wr']},  # write, wrong
    ]
    
    # 应用检测规则
    for rule in silent_rules:
        positions = rule['positions'](word_lower)
        for pos in positions:
            if 0 <= pos < len(word) and word_lower[pos] == rule['letter']:
                silent_letters.append({
                    "position": pos, 
                    "letter": word[pos],
                    "rule": f"silent {rule['letter']}"
                })
    
    # 移除重复项
    seen = set()
    unique_silent = []
    for item in silent_letters:
        key = (item['position'], item['letter'])
        if key not in seen:
            seen.add(key)
            unique_silent.append(item)
    
    return unique_silent

def count_syllables_manual(word):
    """手动音节计数作为备选方案"""
    word = word.lower()
    vowels = 'aeiouy'
    syllable_count = 0
    prev_was_vowel = False
    
    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_was_vowel:
            syllable_count += 1
        prev_was_vowel = is_vowel
    
    # 处理特殊情况
    if word.endswith('e'):
        syllable_count -= 1
    if syllable_count == 0:
        syllable_count = 1
        
    return syllable_count

def phonemes_to_pronounceable_text(phonemes):
    """将音素转换为可发音的文本"""
    # ARPAbet到英文近似发音的映射
    phoneme_map = {
        # 元音
        'AH0': 'uh', 'AH1': 'uh', 'AH2': 'uh',
        'AA0': 'ah', 'AA1': 'ah', 'AA2': 'ah',
        'AE0': 'a', 'AE1': 'a', 'AE2': 'a',
        'AO0': 'aw', 'AO1': 'aw', 'AO2': 'aw',
        'AW0': 'ow', 'AW1': 'ow', 'AW2': 'ow',
        'AY0': 'ai', 'AY1': 'ai', 'AY2': 'ai',
        'EH0': 'eh', 'EH1': 'eh', 'EH2': 'eh',
        'ER0': 'er', 'ER1': 'er', 'ER2': 'er',
        'EY0': 'ay', 'EY1': 'ay', 'EY2': 'ay',
        'IH0': 'ih', 'IH1': 'ih', 'IH2': 'ih',
        'IY0': 'ee', 'IY1': 'ee', 'IY2': 'ee',
        'OW0': 'oh', 'OW1': 'oh', 'OW2': 'oh',
        'OY0': 'oy', 'OY1': 'oy', 'OY2': 'oy',
        'UH0': 'oo', 'UH1': 'oo', 'UH2': 'oo',
        'UW0': 'ooo', 'UW1': 'ooo', 'UW2': 'ooo',
        
        # 辅音
        'B': 'buh', 'CH': 'chuh', 'D': 'duh', 'DH': 'thuh',
        'F': 'fuh', 'G': 'guh', 'HH': 'huh', 'JH': 'juh',
        'K': 'kuh', 'L': 'luh', 'M': 'muh', 'N': 'nuh',
        'NG': 'ng', 'P': 'puh', 'R': 'ruh', 'S': 'suh',
        'SH': 'shuh', 'T': 'tuh', 'TH': 'thuh', 'V': 'vuh',
        'W': 'wuh', 'Y': 'yuh', 'Z': 'zuh', 'ZH': 'zhuh'
    }
    
    if isinstance(phonemes, str):
        phonemes = phonemes.split()
    
    pronounceable_parts = []
    for phoneme in phonemes:
        if phoneme in phoneme_map:
            pronounceable_parts.append(phoneme_map[phoneme])
        else:
            # 尝试去掉重音标记
            base_phoneme = re.sub(r'[0-2]', '', phoneme)
            if base_phoneme in phoneme_map:
                pronounceable_parts.append(phoneme_map[base_phoneme])
            else:
                pronounceable_parts.append(phoneme.lower())
    
    return ' '.join(pronounceable_parts)

def generate_riva_audio(text):
    """使用NVIDIA Riva生成音频"""
    # 先检查是否有必要的模块
    if not HAS_RIVA:
        print("NVIDIA Riva客户端未正确安装")
        return None
    
    # 临时禁用Riva，因为需要本地服务器
    print("NVIDIA Riva TTS暂时不可用 - 需要本地Riva服务器运行")
    print("替代方案: 使用Windows TTS或Google TTS")
    print("如需使用Riva，请启动Riva服务器: docker run --gpus all -p 50051:50051 nvcr.io/nvidia/riva/riva-speech")
    return None
    
    # 以下代码在有Riva服务器时可以启用
    """  
    try:
        # NVIDIA Riva服务器配置
        riva_server = "localhost:50051"
        
        # 创建Riva客户端
        auth = riva_client.Auth(uri=riva_server, use_ssl=False)
        tts_service = riva_client.SpeechSynthesisService(auth)
        
        # 创建请求
        req = rtts.SynthesizeSpeechRequest()
        req.text = text
        req.language_code = "en-US"
        req.sample_rate_hz = 22050
        req.voice_name = "English-US.Female-1"
        req.encoding = 1  # LINEAR_PCM
        
        # 执行TTS合成
        resp = tts_service.synthesize(req)
        
        # 转换为base64
        audio_base64 = base64.b64encode(resp.audio).decode('utf-8')
        return audio_base64
        
    except Exception as e:
        print(f"NVIDIA Riva TTS错误: {e}")
        if "failed to connect" in str(e).lower():
            print("无法连接到Riva服务器 (localhost:50051)")
        return None
    """

def generate_audio(text, is_phoneme=False, tts_engine='pyttsx3'):
    """
    生成音频，支持普通文本和音素输入
    tts_engine: 'pyttsx3', 'gtts', 'riva'
    """
    try:
        # 如果是音素，先转换为可发音的文本
        if is_phoneme:
            text = phonemes_to_pronounceable_text(text)
        
        if tts_engine == 'gtts':
            # 使用Google TTS
            tts = gTTS(text=text, lang='en', slow=False)
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as mp3_file:
                mp3_filename = mp3_file.name
            tts.save(mp3_filename)
            
            # 读取MP3文件
            with open(mp3_filename, 'rb') as audio_file:
                audio_data = audio_file.read()
                audio_base64 = base64.b64encode(audio_data).decode('utf-8')
            
            os.unlink(mp3_filename)
            return audio_base64
        
        elif tts_engine == 'riva' and HAS_RIVA:
            # 使用NVIDIA Riva TTS
            return generate_riva_audio(text)
        else:
            # 使用pyttsx3生成音频
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
                filename = tmp_file.name
            
            engine = pyttsx3.init()
            
            # 设置语音属性
            voices = engine.getProperty('voices')
            for voice in voices:
                if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                    engine.setProperty('voice', voice.id)
                    break
            
            # 对于音素，使用更慢的语速
            rate = 120 if is_phoneme else 150
            engine.setProperty('rate', rate)
            engine.setProperty('volume', 0.9)
            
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

@app.route('/phonemes/speak', methods=['POST'])
def speak_phonemes():
    """直接发音输入的音素"""
    try:
        data = request.get_json()
        phonemes = data.get('phonemes', '')
        tts_engine = data.get('tts_engine', 'pyttsx3')  # 默认使用pyttsx3
        
        print(f"收到音素发声请求: {phonemes}, 使用TTS引擎: {tts_engine}")
        
        if not phonemes:
            return jsonify({'error': '请提供音素'}), 400
        
        # 检查TTS引擎可用性
        if tts_engine == 'riva':
            if not HAS_RIVA:
                return jsonify({'error': 'NVIDIA Riva客户端未安装'}), 400
            else:
                return jsonify({
                    'error': '🚀 NVIDIA Riva需要本地服务器\n\n启动命令:\ndocker run --gpus all -p 50051:50051 nvcr.io/nvidia/riva/riva-speech\n\n或使用其他TTS引擎进行测试'
                }), 400
        
        # 先转换音素为可发音文本
        pronounceable_text = phonemes_to_pronounceable_text(phonemes)
        print(f"转换后的发音文本: {pronounceable_text}")
        
        # 生成音频
        audio_base64 = generate_audio(phonemes, is_phoneme=True, tts_engine=tts_engine)
        
        if audio_base64:
            print("音频生成成功")
            return jsonify({
                'original_phonemes': phonemes,
                'pronounceable_text': pronounceable_text,
                'audio': audio_base64,
                'tts_engine': tts_engine,
                'success': True
            })
        else:
            print("音频生成失败")
            return jsonify({'error': '音频生成失败，请检查TTS服务是否可用'}), 500
            
    except Exception as e:
        print(f"音素发声错误: {str(e)}")
        return jsonify({'error': f'处理错误: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)  # 使用不同端口避免冲突