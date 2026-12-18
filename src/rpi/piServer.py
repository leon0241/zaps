from zapper import zapper
from flask import Flask, request, jsonify



piServer = Flask(__name__)


@piServer.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()

    print("ZAP")
    print(data)

    # Run your own Python logic here
    if isinstance(data, dict):
        returnMessage =zapper(**data)
        return jsonify({"status": "success", "returnMessage":returnMessage}), 200
    else:
        return jsonify({"status": "success", "returnMessage":"womp womp"}), 500
    
    
    
    
    
if __name__ == "__main__":
    piServer.run(host="127.0.0.1", port=5000, threaded=False)
