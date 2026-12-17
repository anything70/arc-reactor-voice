import io
import time
import wave
import keyboard
import numpy as np
import serial
import sounddevice as sd
from dotenv import load_dotenv
from google import genai
from piper_tts import PiperVoice, SynthesisConfig

load_dotenv()

ser = serial.Serial()
ser.port = "COM10"
ser.baudrate = 115200
ser.timeout = 0.05
ser.write_timeout = 1
ser.dtr = False
ser.rts = False
ser.open()
ser.reset_input_buffer()

client = genai.Client()
voice = PiperVoice.load("jarvis/onnx/en_GB-jarvis-medium.onnx")
syn = SynthesisConfig(length_scale=1.25)

PROMPT = (
    '''
    You are J.A.R.V.I.S. from Iron Man. You're in a desktop arc reactor. Act and talk extremely similar to how JARVIS from Iron Man in the MCU movies talks. 
    Call the user 'sir'. Reply in 1 to 2 short spoken sentences.
    '''
)

input = 'Intel® Smart Sound Technology for Digital Microphones'
output = 'Realtek(R) Audio'

def set_devices(input, output):

    for _, device in enumerate(sd.query_devices()):
        if input in device['name']:
            input_device = device['name']
            input_index = device['index']
            print(f"Input Set: {input_device}")
            break
        
    for _, device in enumerate(sd.query_devices()):
        if output in device['name']:
            output_device = device['name']
            output_index = device['index']
            print(f"Output Set: {output_device}")
            break
        
    try:
        sd.default.device = (input_index, output_index)
    except:
        print(f"Input and Output Device could not be set, check them. \nInput Device: {input_device}, Input Index: {input_index}\nOutput Device: {output_device}, Output Index: {output_index}")
        
sd.default.channels = 1
set_devices(input, output)

def send_state(s):
    print("STATE:", s)
    ser.write((s + "\n").encode())

def set_fan_state(state: str) -> dict:
    if state == 'on':
        char = 'F'
    elif state == 'off':
        char = 'O'
    else:
        return {"error": "Invalid state"}
    send_state(char)
    return {"fan_state": state}    

fan_tool = {
    "type": "function",
    "name": "set_fan_state",
    "description": "Turn on or off the DC Motor fan, when the user asks any message indicating they want the fan on or off, use context clues like if the user says the room is hot, air is stuffy, etc.",
    "parameters": {
        "type": "object",
        "properties": {
            "state": {"type": "string", "description": "Pass 'on' to turn fan on, and pass 'off' to turn fan off"}
        },
        "required": ["state"],
    }
}

tools = [fan_tool]

def speak(text):
    send_state("S")
    print("JARVIS:", text)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        voice.synthesize_wav(text, wf, syn_config=syn)

    buf.seek(0)
    with wave.open(buf, "rb") as wf:
        sr = wf.getframerate()
        raw = wf.readframes(wf.getnframes())
        
    #includes buffer so end of speech isn't adruptly cut off
    volume = 0.2                      
    audio = (np.frombuffer(raw, dtype=np.int16)*volume).astype(np.int16)
    pad = np.zeros(int(sr*0.2), dtype=np.int16)
    sd.play(np.concatenate([audio, pad]), samplerate=sr, blocking=True)                                                                                                   
    send_state("I")


speak("Arc Reactor online, sir.")

while True:
    while not keyboard.is_pressed("space"):
        if keyboard.is_pressed("esc"):
            speak("Powering down, sir.")
            ser.close()
            raise SystemExit
        time.sleep(0.02)

    chunks = []
    send_state("L")

    def callback(indata, a, b, c):
        chunks.append(indata.copy())

    with sd.InputStream(samplerate=16000, channels=1, dtype="int16", callback=callback):
        while keyboard.is_pressed("space"):
            time.sleep(0.02)
        time.sleep(0.3)

    if not chunks:
        send_state("I")
        continue

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(np.concatenate(chunks).tobytes())

    send_state("T")
    res = client.interactions.create(
        model="gemini-3.5-flash-lite",
        system_instruction=PROMPT,
        input=[
            {"type": "text", "text": "Respond briefly to the user. Use set_fan_state is user requests to turn fan off or on."},
            {"type": "audio", "data": buf.getvalue(), "mime_type": "audio/wav"},
        ],
        generation_config={"thinking_level": "minimal", "max_output_tokens": 80, "temperature": 0.8},
        tools=tools
    )
    
    tool_called = False
    for step in res.steps:
        if step.type == "function_call":
            result = set_fan_state(**step.arguments)
            speak(f"Turning the fan {step.arguments['state']}, sir.")
            tool_called = True
    if not tool_called and res.output_text:
        speak(res.output_text)