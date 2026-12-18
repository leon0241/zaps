from time import sleep
from gpiozero import OutputDevice
from gpiozero.boards import CompositeOutputDevice
from gpiozero.pins.mock import MockFactory

from dotenv import load_dotenv
import os

_ = load_dotenv()

player_to_relay_numbers = {
    "L": [0, 1],
    "leon": [2, 3],
    "high":[7,8],
    "low":[9,10]
}

def create_relays():
    

    output = {}
    for player in player_to_relay_numbers.keys():
        # .env disable rpi to stop crashing when no rpi connected
        if os.getenv("DISABLE_RPI") == "1":
            device = MockFactory()
        else:
            device = CompositeOutputDevice(
                    OutputDevice(player_to_relay_numbers[player][0]),
                    OutputDevice(player_to_relay_numbers[player][1])
                    )

            device.on

        output[player] = device

    return output


def zapper(player, duration, bigboy):
    relays = player_to_relay.get(player,[])
    if bigboy == True:
        high_zap(relays, duration)
    else:
        low_zap(relays, duration)
    return(player + " got zapped")



def high_zap(relays, duration):
    relays.on
    
    relays.off
    
    sleep(duration)
    relays.on
    
    print("big zap")
    

def low_zap(relays, duration):
    relays.on
        
    relays.off
        
    sleep(duration)
    relays.on
    print(low_zap)
    
    
player_to_relay = create_relays()
