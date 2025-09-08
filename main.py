import socket
import re
import time

def read_fastag_epc(ip: str, port: int):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5)  # Connection timeout in 5 seconds
            s.connect((ip, port))
            print(f"📡 Connected to reader at {ip}:{port}, listening for EPCs...\n")

            while True:
                try:
                    data = s.recv(1024)
                    if not data:
                        continue

                    decoded = data.decode(errors='ignore').strip()
                    match = re.search(r'(E2[A-Fa-f0-9]{22})', decoded)
                    if match:
                        epc = match.group(1).upper()
                        print(f" [{ip}] EPC Read: {epc}")
                    else:
                        print(f"️ [{ip}] No EPC found in: {decoded}")

                except socket.timeout:
                    print(f"[{ip}] Socket read timeout, continuing...")
                    continue
                except Exception as e:
                    print(f"[{ip}] Error during reading: {e}")
                    break

    except (ConnectionRefusedError, socket.timeout) as ce:
        print(f"Could not connect to reader at {ip}:{port} — {ce}")
    except Exception as e:
        print(f"Unexpected error connecting to {ip}:{port}: {e}")

read_fastag_epc("192.168.1.200",100)