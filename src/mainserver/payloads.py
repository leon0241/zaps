import requests

class Payload:
    def __init__(self, player: str, duration: int, intensity: bool) -> None:
        self.player: str = player
        self.duration: int = duration
        self.intensity: bool = intensity

    def as_json(self) -> dict[str, str]:
        json: dict[str, str] = {
                "player": self.player,
                "zap duration": str(self.duration),
                "high intensity": str(self.intensity)
                }
        
        return json


def send_payload(ip: str, payload: Payload) -> None:
    url: str = ip + "/webhook"
    json: dict[str, str] = payload.as_json()

    request: requests.Response = requests.post(url, json = json)

    # error handling
    if not request.ok:
        print("Error " + str(request.status_code) + ": " + request.text)
    else:
        print(str(request.status_code) + ": " + request.text)
