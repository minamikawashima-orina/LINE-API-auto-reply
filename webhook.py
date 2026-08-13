# webhook.py
#
# LINE Messaging APIのWebhookを受信し、
# メッセージを送ってきたユーザーのUser IDをターミナルに表示するプログラムです。
#
# 事前準備:
#   1. 同じフォルダの .env に、LINE Developersコンソールで確認できる
#      チャネルシークレットを追記してください（署名検証に使います）。
#        LINE_CHANNEL_SECRET=あなたのチャネルシークレット
#   2. 必要なライブラリをインストールしてください。
#        pip install flask python-dotenv
#   3. このサーバーはローカル（PCの中）でしか動いていないため、
#      LINEのサーバーから届くようにするには ngrok などで外部公開し、
#      発行されたURL + "/callback" をLINE Developersの
#      「Webhook URL」に設定してください。
#        例: https://xxxx.ngrok-free.app/callback

import hashlib
import hmac
import base64
import os

from flask import Flask, request
from dotenv import load_dotenv

# --- 1. .env ファイルを読み込む ---
load_dotenv()

# --- 2. チャネルシークレットを環境変数から取得する ---
# コードに直接書かず、.envから読み込むことで秘密情報の漏えいを防ぎます。
CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")

# --- 3. Flaskアプリを作成する ---
app = Flask(__name__)


def is_valid_signature(body, signature):
    """LINEから送られたリクエストが本物かどうかを確認する関数

    LINEはリクエストのヘッダーに「X-Line-Signature」という署名を付けて送ってきます。
    チャネルシークレットを使って自分でも同じ計算をし、
    値が一致すれば「本物のLINEサーバーからのリクエスト」と確認できます。
    """
    # チャネルシークレットが設定されていない場合は検証をスキップする
    # （まずは動作確認したいだけの場合はこれでもOKですが、本番運用では設定してください）
    if not CHANNEL_SECRET:
        return True

    hash_value = hmac.new(
        CHANNEL_SECRET.encode("utf-8"), body, hashlib.sha256
    ).digest()
    expected_signature = base64.b64encode(hash_value).decode("utf-8")
    return hmac.compare_digest(expected_signature, signature or "")


# --- 4. Webhookを受け取るエンドポイントを定義する ---
# LINEはメッセージが送られるたびに、このURLにPOSTリクエストを送ってきます。
@app.route("/callback", methods=["POST"])
def callback():
    try:
        # --- 5. リクエストの署名を確認する ---
        signature = request.headers.get("X-Line-Signature")
        body = request.get_data()

        if not is_valid_signature(body, signature):
            print("署名が一致しませんでした。リクエストを拒否します。")
            return "Invalid signature", 400

        # --- 6. LINEから送られてきたJSONデータを取得する ---
        data = request.get_json(silent=True)

        if data is None:
            print("エラー: JSON形式のデータが取得できませんでした。")
            return "Bad Request", 400

        # --- 7. イベントの内容を確認できるように表示する ---
        print("=== Webhookイベントを受信しました ===")
        print(data)

        # --- 8. イベントごとに送信者のUser IDを取り出して表示する ---
        events = data.get("events", [])
        for event in events:
            source = event.get("source", {})
            user_id = source.get("userId")

            if user_id:
                print(f"送信者のUser ID: {user_id}")
            else:
                print("このイベントにはUser IDが含まれていませんでした。")

        # --- 9. 正常に受信できたことをLINEに伝えるためHTTP 200を返す ---
        return "OK", 200

    except Exception as e:
        # 想定外のエラーが起きた場合、内容を表示してから500エラーを返す
        print(f"エラーが発生しました: {e}")
        return "Internal Server Error", 500


# --- 10. このファイルを直接実行したときだけサーバーを起動する ---
if __name__ == "__main__":
    app.run(port=5001)
