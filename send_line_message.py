# send_line_message.py
#
# LINE Messaging API の Push Message API を使って、
# 指定した1人のユーザーにテキストメッセージを1件送信するプログラムです。
#
# 事前準備:
#   1. 同じフォルダに .env ファイルを作成し、以下を記入してください。
#        LINE_CHANNEL_ACCESS_TOKEN=あなたのチャネルアクセストークン
#        LINE_USER_ID=送信先のUser ID
#   2. 必要なライブラリをインストールしてください。
#        pip install requests python-dotenv

import os
import requests
from dotenv import load_dotenv

# --- 1. .env ファイルを読み込む ---
# load_dotenv() を呼ぶと、同じフォルダにある .env の中身が
# 環境変数として読み込まれます。
load_dotenv()

# --- 2. 環境変数からトークンとUser IDを取得する ---
# os.getenv() で環境変数を取得します。
# コードの中に直接トークンやIDを書かないことで、秘密情報が漏れるのを防ぎます。
CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
USER_ID = os.getenv("LINE_USER_ID")

# トークンやUser IDが取得できなかった場合は、ここで処理を止める
if not CHANNEL_ACCESS_TOKEN or not USER_ID:
    print("エラー: .envファイルにLINE_CHANNEL_ACCESS_TOKENまたはLINE_USER_IDが設定されていません。")
    exit(1)


def send_line_message():
    """LINE Messaging APIのPush Message APIでテキストメッセージを送信する関数"""

    # --- 3. Push Message APIのURL ---
    # LINEが用意しているメッセージ送信専用のエンドポイント（宛先）です。
    url = "https://api.line.me/v2/bot/message/push"

    # --- 4. リクエストヘッダー ---
    # Authorization: トークンを使って「LINE公式アカウントの正当な利用者」であることを証明します。
    # Content-Type: 送るデータの形式がJSONであることを伝えます。
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}",
    }

    # --- 5. リクエストボディ ---
    # to: 送信先のUser ID
    # messages: 送るメッセージの内容（配列で複数指定できるが、今回は1件のみ）
    data = {
        "to": USER_ID,
        "messages": [
            {
                "type": "text",
                "text": "こんにちは！LINE Messaging APIからのメッセージです。",
            }
        ],
    }

    # --- 6. requests.post()でAPIにリクエストを送信 ---
    # headersとdataをJSON形式でLINEのサーバーに送ります。
    response = requests.post(url, headers=headers, json=data)

    # --- 7. HTTPステータスコードで成功・失敗を判定 ---
    # ステータスコードが200なら送信成功です。
    if response.status_code == 200:
        print("メッセージを送信しました")
    else:
        # 200以外はエラー。ステータスコードとエラー内容（レスポンスの中身）を表示する。
        print(f"送信に失敗しました。ステータスコード: {response.status_code}")
        print(f"エラー内容: {response.text}")


# --- 8. このファイルを直接実行したときだけ関数を呼び出す ---
if __name__ == "__main__":
    send_line_message()
