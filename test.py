import serial
import time

PORT = "/dev/tty.usbserial-210"
BAUD = 9600

ser = serial.Serial(PORT, BAUD, timeout=1)

time.sleep(1)

def send_at(cmd):
    print(f">>> {cmd}")
    ser.write((cmd + "\r\n").encode())
    time.sleep(0.5)
    resp = ser.read_all().decode(errors="ignore")
    print(f"<<< {resp}")
    return resp

send_at("AT")
send_at("AT+CPIN?")
send_at("AT+CSQ")
send_at("AT+CREG?")
send_at("AT+CMGF?")

ser.close()
