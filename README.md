# YouTube動画自動生成ツール

音声ファイルから字幕付きスライドショー動画を自動生成するPythonツールです。

## 特徴

- 🎙️ **音声クリーニング**: 無音や相槌を自動除去
- 📝 **自動字幕生成**: OpenAI Whisper APIで音声認識
- 🎨 **AI画像生成**: 音声内容に基づいてDALL-Eで画像を自動生成
- 🎬 **スライドショー動画**: 画像・字幕・音声を組み合わせた動画を生成

## 必要要件

### システム要件

- Python 3.10以上
- FFmpeg（システムにインストール必要）

```bash
# Ubuntu/Debian
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg
```

### APIキー

- **OpenAI API Key**: Whisper（音声認識）とDALL-E（画像生成）用
  - [OpenAI API Keys](https://platform.openai.com/api-keys)で取得

## セットアップ

### 1. 依存パッケージのインストール

```bash
cd youtube-video-generator
pip install -r requirements.txt
```

### 2. 環境変数の設定

`.env`ファイルを作成し、APIキーを設定します。

```bash
cp .env.example .env
```

`.env`を編集してAPIキーを設定：

```env
OPENAI_API_KEY=sk-xxx...
```

## 使い方

### 基本的な使い方

```bash
python generate_video.py audio/sample.mp3
```

### オプション

```bash
python generate_video.py audio/sample.mp3 \
  --output output/my_video.mp4 \
  --num-images 5
```

#### コマンドラインオプション

- `audio_file`: 入力音声ファイルのパス（必須）
- `-o, --output`: 出力動画ファイルのパス（省略時は自動生成）
- `-n, --num-images`: 生成する画像の枚数（デフォルト: 3）

### 実行例

```bash
# 音声ファイルを配置
cp /path/to/your/audio.mp3 audio/

# 動画を生成（画像3枚）
python generate_video.py audio/audio.mp3

# 動画を生成（画像5枚、出力先指定）
python generate_video.py audio/audio.mp3 -o output/video.mp4 -n 5
```

## 処理フロー

1. **音声クリーニング**
   - 無音部分を検出・除去
   - 設定可能な閾値で処理

2. **音声文字起こし**
   - OpenAI Whisper APIで音声認識
   - タイムスタンプ付きの文字起こし

3. **フィラーワード除去**
   - 「あー」「えー」「うーん」などを検出
   - 字幕から自動除去

4. **AI画像生成**
   - 音声内容に基づいてプロンプトを生成
   - DALL-E 3で高品質な画像を生成

5. **動画生成**
   - スライドショー形式で画像を切り替え
   - 字幕を下部に表示
   - 音声と同期

## 設定のカスタマイズ

### .envファイルで設定

```env
# 動画設定
VIDEO_WIDTH=1920
VIDEO_HEIGHT=1080
VIDEO_FPS=30
SLIDE_DURATION=5

# 無音除去設定
REMOVE_SILENCE=true
SILENCE_THRESH=-40      # dB（小さいほど厳しい）
MIN_SILENCE_LEN=500     # ms

# フィラーワード除去
REMOVE_FILLERS=true
FILLER_WORDS=あー,えー,うーん,ええと,まあ,なんか,その
```

### config.pyで詳細設定

より細かい設定は`config.py`を直接編集してください。

- 字幕のフォント・サイズ・色
- DALL-Eのモデル・品質
- Whisperの言語設定

## ディレクトリ構造

```
youtube-video-generator/
├── generate_video.py      # メインスクリプト
├── config.py              # 設定管理
├── requirements.txt       # 依存パッケージ
├── .env                   # 環境変数（要作成）
├── .env.example           # 環境変数のサンプル
├── README.md              # このファイル
├── audio/                 # 入力音声ファイル
├── output/                # 出力動画ファイル
└── temp/                  # 一時ファイル（自動生成）
```

## トラブルシューティング

### FFmpegがインストールされていない

```
エラー: ffmpeg が見つかりません
```

解決策: FFmpegをインストールしてください。

```bash
# Ubuntu/Debian
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg
```

### OpenAI APIキーが無効

```
エラー: OPENAI_API_KEYが設定されていません
```

解決策: `.env`ファイルにAPIキーを設定してください。

### メモリ不足

長時間の音声や高解像度動画を処理する場合、メモリ不足になる可能性があります。

解決策:
- 音声ファイルを短く分割
- `VIDEO_WIDTH`と`VIDEO_HEIGHT`を下げる
- 画像枚数を減らす

## コスト目安

OpenAI APIの利用料金（2024年時点）：

- **Whisper API**: $0.006 / 分
- **DALL-E 3**: $0.040 / 画像（標準品質）

例: 10分の音声、画像3枚の場合
- Whisper: $0.06
- DALL-E: $0.12
- **合計: 約$0.18**

## 今後の拡張予定

- [ ] 動画背景のバリエーション追加
- [ ] ローカルStable Diffusion対応
- [ ] より高度な字幕タイミング制御
- [ ] YouTube自動アップロード機能
- [ ] バッチ処理対応

## ライセンス

MIT License

## 貢献

プルリクエストを歓迎します！

## サポート

問題が発生した場合は、Issueを作成してください。
