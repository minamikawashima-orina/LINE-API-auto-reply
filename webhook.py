# webhook.py
#
# LINE Messaging APIのWebhookを受信し、
# メッセージを送ってきたユーザーのUser IDをターミナルに表示するプログラムです。
# さらに、受信したメッセージの内容に応じて自動で返信します。
#
# 事前準備:
#   1. 同じフォルダの .env に、LINE Developersコンソールで確認できる
#      チャネルシークレットとチャネルアクセストークンを追記してください。
#        LINE_CHANNEL_SECRET=あなたのチャネルシークレット（署名検証に使う）
#        LINE_CHANNEL_ACCESS_TOKEN=あなたのチャネルアクセストークン（返信に使う）
#   2. 必要なライブラリをインストールしてください。
#        pip install flask python-dotenv requests
#   3. このサーバーはローカル（PCの中）でしか動いていないため、
#      LINEのサーバーから届くようにするには ngrok などで外部公開し、
#      発行されたURL + "/callback" をLINE Developersの
#      「Webhook URL」に設定してください。
#        例: https://xxxx.ngrok-free.app/callback

import hashlib
import hmac
import base64
import os

import requests
from flask import Flask, request
from dotenv import load_dotenv

# --- 1. .env ファイルを読み込む ---
load_dotenv()

# --- 2. チャネルシークレットとアクセストークンを環境変数から取得する ---
# コードに直接書かず、.envから読み込むことで秘密情報の漏えいを防ぎます。
CHANNEL_SECRET = os.getenv("LINE_CHANNEL_SECRET")
CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")

# --- 3. Flaskアプリを作成する ---
app = Flask(__name__)

# --- 4. 自動返信のルールを定義する ---
# キー：ユーザーが送ってきたメッセージに含まれていたら反応する言葉（部分一致）
# 値　：それに対して返す返信メッセージ
# ※ 上から順にチェックするので、複数の言葉に一致する場合は先に書いた方が優先されます。
AUTO_REPLIES = {
    "営業時間": "営業時間は10:00〜18:00です。",
    "問い合わせ": "お問い合わせは example@example.com までお願いします。",
    "アクセス": "最寄り駅は〇〇駅です。駅から徒歩5分です。",
}

# 登録されていない言葉が送られてきたときのデフォルト返信
DEFAULT_REPLY = "「営業時間」「問い合わせ」「アクセス」のいずれかを入力してください。"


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


def build_reply_text(user_text):
    """受け取ったメッセージの内容から、返信するテキストを決める関数

    完全一致ではなく「in」演算子を使い、AUTO_REPLIESに登録されている言葉が
    メッセージの中に含まれているかどうかをチェックします。
    例：「こんにちは、元気？」→「こんにちは」を含むのでヒットします。
    どの言葉にも一致しなかった場合はDEFAULT_REPLYを返します。
    """
    for keyword, reply in AUTO_REPLIES.items():
        if keyword in user_text:
            return reply
    return DEFAULT_REPLY


def reply_message(reply_token, text):
    """LINE Messaging APIのReply Message APIで返信を送信する関数

    Push Message API（send_line_message.py）とは違い、
    Reply APIは「送られてきたメッセージへの返信」専用で、
    Webhookが渡してくる reply_token を使います（無料で使える点もメリットです）。
    """
    if not CHANNEL_ACCESS_TOKEN:
        print("エラー: .envにLINE_CHANNEL_ACCESS_TOKENが設定されていないため返信できません。")
        return

    url = "https://api.line.me/v2/bot/message/reply"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}",
    }
    data = {
        "replyToken": reply_token,
        "messages": [{"type": "text", "text": text}],
    }

    response = requests.post(url, headers=headers, json=data)

    if response.status_code == 200:
        print(f"返信を送信しました: {text}")
    else:
        print(f"返信に失敗しました。ステータスコード: {response.status_code}")
        print(f"エラー内容: {response.text}")


# --- 5. Webhookを受け取るエンドポイントを定義する ---
# LINEはメッセージが送られるたびに、このURLにPOSTリクエストを送ってきます。
@app.route("/callback", methods=["POST"])
def callback():
    try:
        # --- 6. リクエストの署名を確認する ---
        signature = request.headers.get("X-Line-Signature")
        body = request.get_data()

        if not is_valid_signature(body, signature):
            print("署名が一致しませんでした。リクエストを拒否します。")
            return "Invalid signature", 400

        # --- 7. LINEから送られてきたJSONデータを取得する ---
        data = request.get_json(silent=True)

        if data is None:
            print("エラー: JSON形式のデータが取得できませんでした。")
            return "Bad Request", 400

        # --- 8. イベントの内容を確認できるように表示する ---
        print("=== Webhookイベントを受信しました ===")
        print(data)

        # --- 9. イベントごとに送信者のUser IDを取り出して表示し、自動返信する ---
        events = data.get("events", [])
        for event in events:
            source = event.get("source", {})
            user_id = source.get("userId")

            if user_id:
                print(f"送信者のUser ID: {user_id}")
            else:
                print("このイベントにはUser IDが含まれていませんでした。")

            # テキストメッセージが送られてきた場合だけ自動返信する
            # （画像やスタンプなど、テキスト以外のメッセージには反応しません）
            if event.get("type") == "message" and event.get("message", {}).get("type") == "text":
                user_text = event["message"]["text"]
                reply_token = event.get("replyToken")

                print(f"受信したメッセージ: {user_text}")

                reply_text = build_reply_text(user_text)
                if reply_token:
                    reply_message(reply_token, reply_text)

        # --- 10. 正常に受信できたことをLINEに伝えるためHTTP 200を返す ---
        return "OK", 200

    except Exception as e:
        # 想定外のエラーが起きた場合、内容を表示してから500エラーを返す
        print(f"エラーが発生しました: {e}")
        return "Internal Server Error", 500


# --- 11. このファイルを直接実行したときだけサーバーを起動する ---
if __name__ == "__main__":
    app.run(port=5001)
