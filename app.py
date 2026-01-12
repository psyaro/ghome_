import atexit
from flask import Flask, render_template, request, flash, jsonify
from flask_cors import CORS
import sys
import threading
import time
from datetime import datetime
from ghometool import GoogleHome
import requests

# --- 設定 ---
# config.pyから個人情報を読み込み
try:
    from config import SECRET_KEY, GOOGLE_HOME_NAME, LOCATION_API_HOST, LOCATION_API_PORT
except ImportError:
    print("エラー: config.pyが見つかりません。")
    print("config.example.pyをconfig.pyにコピーして、設定を行ってください。")
    sys.exit(1)

app = Flask(__name__)
app.secret_key = SECRET_KEY
CORS(app)  # CORS設定を追加

# グローバルにGoogleHomeインスタンスを保持
google_home = GoogleHome()

# バックグラウンドタスクが実行中かどうかのフラグ
is_task_running = False
# バックグラウンドタスクを停止するためのイベント
schedule_stop_event = threading.Event()

def schedule_task(interval_minutes, count, volume, stop_event):
    """指定された間隔と回数で現在時刻を喋るバックグラウンドタスク"""
    global is_task_running
    is_task_running = True
    stop_event.clear() # イベントをリセット
    print(f"スケジュール開始: {interval_minutes}分おきに{count}回、音量{volume * 100}%で実行します。")

    for i in range(count):
        # 最初の実行は待機しない
        if i > 0:
            # sleepの代わりにevent.waitを使うことで、待機中に停止命令を受け取れる
            if stop_event.wait(timeout=interval_minutes * 60):
                print("スケジュールがキャンセルされました。")
                break # ループを抜ける
        
        now = datetime.now()
        time_str = f"現在時刻は、{now.hour}時{now.minute}分です。"
        youbi_str = ['月', '火', '水', '木', '金', '土', '日']
        time_str = time_str + time_str + f'今日は{now.month}月{now.day}日、{youbi_str[now.weekday()]}曜日です。' + time_str 
        print(f"({i+1}/{count}) 時刻を再生: {time_str}")
        google_home.speak_to_google_home(time_str, volume=volume)

    print("スケジュールが完了しました。")
    is_task_running = False

@app.route('/', methods=['GET', 'POST'])
def index():
    global is_task_running
    if request.method == 'POST':
        action = request.form.get('action')
        volume = int(request.form.get('volume', 50)) / 100.0

        if action == 'speak_now':
            text_to_speak = request.form.get('text')
            if text_to_speak:
                google_home.speak_to_google_home(text_to_speak, volume=volume)
                flash(f'Google Homeが「{text_to_speak}」と話しました。', 'success')
            else:
                flash('テキストを入力してください。', 'warning')

        elif action == 'schedule':
            if is_task_running:
                flash('現在、別の定時実行タスクが動作中です。完了するまでお待ちください。', 'warning')
            else:
                interval = int(request.form.get('interval'))
                count = int(request.form.get('count'))
                # バックグラウンドでタスクを開始
                thread = threading.Thread(target=schedule_task, args=(interval, count, volume, schedule_stop_event))
                thread.start()
                flash(f'{interval}分おきに{count}回、現在時刻を喋るタスクを開始しました。', 'info')
        
        elif action == 'cancel_schedule':
            if is_task_running:
                schedule_stop_event.set()
                flash('定時実行タスクのキャンセルをリクエストしました。まもなく停止します。', 'warning')
            else:
                flash('実行中のタスクはありません。', 'info')

    return render_template('index.html', is_task_running=is_task_running)

@app.route('/api/location-check', methods=['GET'])
def location_check():
    """位置データを取得して移動距離をチェックするAPI"""
    try:
        # APIから位置データを取得
        from datetime import datetime, timedelta
        
        now = datetime.now()
        four_hours_ago = now - timedelta(hours=4)
        two_minutes_later = now + timedelta(minutes=2)
        
        # ISO形式でAPIのパラメータを作成
        start_time = four_hours_ago.strftime('%Y-%m-%dT%H:%M')
        end_time = two_minutes_later.strftime('%Y-%m-%dT%H:%M')
        
        api_url = f"http://{LOCATION_API_HOST}:{LOCATION_API_PORT}/api/locations?start_datetime={start_time}&end_datetime={end_time}"
        response = requests.get(api_url)
        
        if response.status_code == 200:
            data = response.json()
            return jsonify({
                'success': True,
                'data': data,
                'timestamp': now.isoformat()
            })
        else:
            return jsonify({
                'success': False,
                'error': f'API request failed with status {response.status_code}'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/movement-alert', methods=['POST'])
def movement_alert():
    """移動検知時にGoogleHomeで音声通知するAPI"""
    try:
        data = request.get_json()
        distance = data.get('distance', 0)
        
        # GoogleHomeで音声通知
        message = f"移動を検出しました。移動距離は{distance:.1f}メートルです。監視を終了します。"
        google_home.speak_to_google_home(message, volume=0.7)
        
        return jsonify({
            'success': True,
            'message': 'GoogleHomeで通知しました'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@atexit.register
def cleanup():
    """アプリケーション終了時にデバイス検索を停止します。"""
    print("アプリケーション終了: クリーンアップ処理を実行します。")
    google_home.stop_discovery()

# --- アプリケーションの初期化 ---
# アプリケーション起動時にGoogle Homeを探して接続します。
print("アプリケーション起動: Google Homeへの接続を試みます...")
for _ in range(10):
    if not google_home.find_device(friendly_name=GOOGLE_HOME_NAME):
        # 起動時に見つからない場合、アプリケーションを終了します。
        print(f"致命的エラー: Google Home '{GOOGLE_HOME_NAME}' がネットワーク上に見つかりませんでした。")
        time.sleep(5)
    else:
        break
else:
    print(f"致命的エラー: Google Home '{GOOGLE_HOME_NAME}' が5分間接続できませんでした。")
    sys.exit(1)
if not google_home.cast:
    print(f"致命的エラー: Google Home '{GOOGLE_HOME_NAME}' に接続できませんでした。")
    sys.exit(1)

print("Google Homeの準備が完了しました。")

if __name__ == '__main__':
    # 開発用サーバーの起動
    app.run(host='0.0.0.0', port=5000, debug=True)
