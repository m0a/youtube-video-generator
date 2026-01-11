"""
YouTube動画自動生成ツールの設定ファイル
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# .envファイルを読み込み
load_dotenv()

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent

# ディレクトリ設定
AUDIO_DIR = PROJECT_ROOT / "audio"
OUTPUT_DIR = PROJECT_ROOT / "output"
TEMP_DIR = PROJECT_ROOT / "temp"

# 必要なディレクトリを作成
for directory in [AUDIO_DIR, OUTPUT_DIR, TEMP_DIR]:
    directory.mkdir(exist_ok=True)

# API設定
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY")

# 動画設定
VIDEO_CONFIG = {
    "width": int(os.getenv("VIDEO_WIDTH", 1920)),
    "height": int(os.getenv("VIDEO_HEIGHT", 1080)),
    "fps": int(os.getenv("VIDEO_FPS", 30)),
    "slide_duration": int(os.getenv("SLIDE_DURATION", 5)),  # 秒
}

# 音声クリーニング設定
AUDIO_CLEANING = {
    "remove_silence": os.getenv("REMOVE_SILENCE", "true").lower() == "true",
    "silence_thresh": int(os.getenv("SILENCE_THRESH", -40)),  # dB
    "min_silence_len": int(os.getenv("MIN_SILENCE_LEN", 500)),  # ms
    "remove_fillers": os.getenv("REMOVE_FILLERS", "true").lower() == "true",
    "filler_words": [
        word.strip()
        for word in os.getenv("FILLER_WORDS", "あー,えー,うーん,ええと,まあ,なんか,その").split(",")
    ],
}

# Whisper設定
WHISPER_CONFIG = {
    "model": "whisper-1",  # OpenAI API
    "language": "ja",
    "response_format": "verbose_json",  # タイムスタンプ付き
}

# 画像生成設定
IMAGE_GENERATION = {
    "provider": "dalle",  # "dalle" or "stability"
    "dalle_model": "dall-e-3",
    "dalle_size": "1792x1024",  # 16:9に近い比率
    "dalle_quality": "standard",  # "standard" or "hd"
    "stability_model": "stable-diffusion-xl-1024-v1-0",
    "num_images_per_segment": 1,
}

# 字幕設定
SUBTITLE_CONFIG = {
    "font": "Arial",
    "font_size": 48,
    "color": "white",
    "bg_color": "black",
    "bg_opacity": 0.7,
    "position": ("center", "bottom"),
    "margin": 50,  # 画面下端からのマージン（px）
}

# ログ設定
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
