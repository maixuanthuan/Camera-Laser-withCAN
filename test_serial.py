import serial.tools.list_ports

def list_serial_ports():
    ports = serial.tools.list_ports.comports()
    results = []

    for port in ports:
        info = {
            "device": port.device,        # e.g. /dev/ttyUSB0
            "name": port.description,     # human-readable name
            "vid": port.vid,              # vendor ID (int or None)
            "pid": port.pid               # product ID (int or None)
        }
        results.append(info)

    return results

if __name__ == "__main__":
    for p in list_serial_ports():
        print(f"Device: {p['device']}, Name: {p['name']}, VID: {p['vid']}, PID: {p['pid']}")
