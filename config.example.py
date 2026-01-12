# Google Home設定ファイル（サンプル）
# このファイルをconfig.pyにコピーして、実際の値を設定してください

# Flaskのシークレットキー（ランダムな文字列を設定してください）
# 例: import secrets; secrets.token_hex(32) で生成できます
SECRET_KEY = 'your-secret-key-here'

# Google Homeのデバイス名
# Google Homeアプリで設定した名前を入力してください
GOOGLE_HOME_NAME = "your-google-home-name"

# 位置情報APIのエンドポイント
# 使用している位置情報APIのホストとポートを設定してください
LOCATION_API_HOST = "192.168.1.100"
LOCATION_API_PORT = 5143
