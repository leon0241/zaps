from payloads import send_payload, ZapPayload

def server() -> None:
    """
    Send a payload
    """

    payload: ZapPayload = ZapPayload("L", 1, True)

    send_payload("http://127.0.0.1:5000", payload)

server()
