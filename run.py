from waitress import serve
from app import app

if __name__ == '__main__':
    print("="*40)
    print("本番用サーバー (Waitress) を起動します。")
    print("URL: http://<PCのIPアドレス>:9011")
    print("サーバーを停止するには Ctrl+C を押してください。")
    print("="*40)
    serve(app, host='0.0.0.0', port=9011)
