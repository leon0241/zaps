from payloads import send_payload, Payload

def server() -> None:
    payload: Payload = Payload("L", 1, True)

    send_payload("http://127.0.0.1:5000", payload)

server()
