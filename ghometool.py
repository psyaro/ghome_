import pychromecast
import config

class GoogleHome():
    def __init__(self):
        self.cast = None
        self.browser = None

    def find_device(self, friendly_name=config.GOOGLE_HOME_NAME):
        """指定された名前のGoogle Homeデバイスを探して接続します。"""
        print(f"デバイス '{friendly_name}' を検索中...")
        chromecasts, self.browser = pychromecast.get_listed_chromecasts(friendly_names=[friendly_name])
        if not chromecasts:
            print(f"'{friendly_name}' が見つかりません")
            return False

        self.cast = chromecasts[0]
        self.cast.wait()
        print(f"'{self.cast.name}' に接続しました。")
        return True

    def speak_to_google_home(self, text_to_speak="接続の試行を簡素化しました。これでお話しできるはずです。", volume=0.5):
        if not self.cast:
            print("エラー: デバイスに接続されていません。find_device()を先に呼び出してください。")
            return

        # 音量が0から1の範囲内であることを確認
        safe_volume = max(0.0, min(1.0, volume))
        self.cast.set_volume(safe_volume)

        # Text-to-Speechで喋らせる
        self.cast.media_controller.play_media(
            'http://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl=ja&q=' + text_to_speak,
            'audio/mp3'
        )
        self.cast.media_controller.block_until_active()
        print(f"「{text_to_speak}」と発話しました。")

    def stop_discovery(self):
        """デバイス検索を停止します。アプリケーション終了時に呼び出します。"""
        pychromecast.discovery.stop_discovery(self.browser)

def main():
    google_home = GoogleHome()
    if google_home.find_device():
        google_home.speak_to_google_home()
        google_home.stop_discovery()

if __name__ == '__main__':
    main()